"""Strict JSONL host/MCU contract and deterministic, non-actuating MCU model.

No serial ports, GPIO, network sockets, or actuator SDKs are opened here. This is
an executable protocol specification, not firmware or a certified safety layer.
"""

import json
import math
import time
import tomllib
from collections.abc import Callable
from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path

PROTOCOL_VERSION = 1
MAX_FRAME_BYTES = 4096
MAX_SEQUENCE = (1 << 63) - 1


class CommandError(ValueError):
    """A malformed, out-of-range, stale, or state-incompatible request."""


def _finite(value, name: str) -> float:
    if type(value) not in (int, float):
        raise CommandError(f"{name} must be a finite number")
    try:
        result = float(value)
    except (ValueError, OverflowError) as exc:
        raise CommandError(f"{name} must be finite") from exc
    if not math.isfinite(result):
        raise CommandError(f"{name} must be finite")
    return result


def _integer(value, low: int, high: int, name: str) -> int:
    if type(value) is not int or not low <= value <= high:
        raise CommandError(f"{name} must be an integer in [{low}, {high}]")
    return value


@dataclass(frozen=True)
class JointCalibration:
    name: str
    servo_id: int
    minimum: float
    maximum: float
    neutral: float
    direction: int
    zero_tick: int
    ticks_per_turn: int = 4096

    def validate(self, radians: float) -> float:
        value = _finite(radians, self.name)
        if not self.minimum <= value <= self.maximum:
            raise CommandError(f"{self.name} position outside [{self.minimum}, {self.maximum}] rad")
        return value

    def to_ticks(self, radians: float) -> int:
        """Convert a joint angle to a single-turn count; never clamp or wrap."""
        angle = self.validate(radians)
        result = round(self.zero_tick + self.direction * angle * self.ticks_per_turn / math.tau)
        if not 0 <= result < self.ticks_per_turn:
            raise CommandError(f"{self.name} calibrated count is outside single-turn range")
        return result

    def from_ticks(self, ticks: int) -> float:
        raw = _integer(ticks, 0, self.ticks_per_turn - 1, "encoder ticks")
        # Feedback may be outside command limits and must remain observable.
        return self.direction * (raw - self.zero_tick) * math.tau / self.ticks_per_turn


@dataclass(frozen=True)
class HardwareConfig:
    joints: tuple[JointCalibration, ...]
    watchdog_s: float
    calibration_measured: bool = False

    def __post_init__(self):
        if len(self.joints) != 18:
            raise CommandError("exactly 18 joints are required")
        if not 0 < _finite(self.watchdog_s, "watchdog_s") <= 1.0:
            raise CommandError("watchdog_s must be in (0, 1]")
        if type(self.calibration_measured) is not bool:
            raise CommandError("calibration_measured must be a boolean")
        if len({joint.name for joint in self.joints}) != 18:
            raise CommandError("joint names must be unique")
        if len({joint.servo_id for joint in self.joints}) != 18:
            raise CommandError("servo IDs must be unique")
        for joint in self.joints:
            if not isinstance(joint.name, str) or not joint.name:
                raise CommandError("joint names must be nonempty strings")
            _integer(joint.servo_id, 1, 252, "servo_id")
            _integer(joint.zero_tick, 0, joint.ticks_per_turn - 1, "zero_tick")
            _integer(joint.ticks_per_turn, 2, 65536, "ticks_per_turn")
            if type(joint.direction) is not int or joint.direction not in (-1, 1):
                raise CommandError("joint direction must be -1 or 1")
            if _finite(joint.minimum, "minimum") >= _finite(joint.maximum, "maximum"):
                raise CommandError("joint minimum must be less than maximum")
            for angle in (joint.minimum, joint.maximum, joint.neutral):
                joint.to_ticks(angle)

    @property
    def neutral(self) -> tuple[float, ...]:
        return tuple(joint.neutral for joint in self.joints)

    def validate_positions(self, positions) -> tuple[float, ...]:
        if not isinstance(positions, (list, tuple)) or len(positions) != 18:
            raise CommandError("positions must contain exactly 18 radians")
        return tuple(joint.validate(value) for joint, value in zip(self.joints, positions))


def load_hardware_config(path: str | Path) -> HardwareConfig:
    """Read the checked-in nominal calibration; measured=false is intentional."""
    with Path(path).open("rb") as stream:
        config = tomllib.load(stream)
    try:
        _integer(
            config["protocol"]["version"],
            PROTOCOL_VERSION,
            PROTOCOL_VERSION,
            "configuration protocol version",
        )
        joints = tuple(JointCalibration(**row) for row in config["joints"])
        return HardwareConfig(
            joints, config["protocol"]["watchdog_s"], config["robot"]["calibration_measured"]
        )
    except (KeyError, TypeError) as exc:
        raise CommandError(f"invalid hardware configuration: {exc}") from exc


@dataclass(frozen=True)
class Command:
    sequence: int
    kind: str
    positions: tuple[float, ...] | None = None
    host_time_s: float = 0.0
    reset_confirmed: bool = False
    version: int = PROTOCOL_VERSION


def _validate_command(command: Command, config: HardwareConfig) -> Command:
    _integer(command.version, PROTOCOL_VERSION, PROTOCOL_VERSION, "version")
    _integer(command.sequence, 0, MAX_SEQUENCE, "sequence")
    if type(command.kind) is not str or command.kind not in {
        "arm",
        "position",
        "disarm",
        "reset",
        "estop",
        "shutdown",
    }:
        raise CommandError("unknown command kind")
    if _finite(command.host_time_s, "host_time_s") < 0:
        raise CommandError("host_time_s must be nonnegative")
    if type(command.reset_confirmed) is not bool:
        raise CommandError("reset_confirmed must be a boolean")
    if command.reset_confirmed and command.kind != "reset":
        raise CommandError("reset_confirmed is only valid for reset")
    if command.kind == "position":
        positions = config.validate_positions(command.positions)
    else:
        if command.positions is not None:
            raise CommandError("positions are only valid for position commands")
        positions = None
    return Command(
        command.sequence,
        command.kind,
        positions,
        command.host_time_s,
        command.reset_confirmed,
        command.version,
    )


def _json_line(value: dict) -> bytes:
    return (json.dumps(value, allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8")


def _parse_line(frame: bytes) -> dict:
    if not isinstance(frame, bytes) or not frame.endswith(b"\n"):
        raise CommandError("a complete newline-terminated bytes frame is required")
    if len(frame) > MAX_FRAME_BYTES or frame.count(b"\n") != 1:
        raise CommandError("frame too long or contains multiple lines")

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise CommandError(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    def reject_constant(value):
        raise CommandError(f"nonfinite JSON value: {value}")

    try:
        value = json.loads(
            frame.decode("utf-8"), object_pairs_hook=pairs, parse_constant=reject_constant
        )
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise CommandError(f"invalid JSON frame: {exc}") from exc
    if not isinstance(value, dict):
        raise CommandError("JSON frame must be an object")
    return value


def encode_command(command: Command, config: HardwareConfig) -> bytes:
    return _json_line(asdict(_validate_command(command, config)))


def decode_command(frame: bytes, config: HardwareConfig) -> Command:
    value = _parse_line(frame)
    if set(value) != {"version", "sequence", "kind", "positions", "host_time_s", "reset_confirmed"}:
        raise CommandError("command fields do not match protocol v1")
    return _validate_command(Command(**value), config)


class HardwareState(str, Enum):
    DISARMED = "disarmed"
    ARMED = "armed"
    FAILSAFE = "failsafe"
    ESTOP = "estop"
    SHUTDOWN = "shutdown"


@dataclass(frozen=True)
class HardwareStatus:
    state: HardwareState
    positions: tuple[float, ...]
    outputs_enabled: bool
    last_sequence: int
    local_time_s: float
    estop_input: bool
    fault: str | None
    physical_actuation: bool = False
    version: int = PROTOCOL_VERSION


def encode_status(status: HardwareStatus) -> bytes:
    return _json_line(asdict(status))


def decode_status(frame: bytes, config: HardwareConfig) -> HardwareStatus:
    value = _parse_line(frame)
    if set(value) != {
        "state",
        "positions",
        "outputs_enabled",
        "last_sequence",
        "local_time_s",
        "estop_input",
        "fault",
        "physical_actuation",
        "version",
    }:
        raise CommandError("status fields do not match protocol v1")
    _integer(value["version"], PROTOCOL_VERSION, PROTOCOL_VERSION, "version")
    _integer(value["last_sequence"], -1, MAX_SEQUENCE, "last_sequence")
    for key in ("outputs_enabled", "estop_input", "physical_actuation"):
        if type(value[key]) is not bool:
            raise CommandError(f"{key} must be a boolean")
    if _finite(value["local_time_s"], "local_time_s") < 0:
        raise CommandError("local_time_s must be nonnegative")
    try:
        state = HardwareState(value["state"])
    except (ValueError, TypeError) as exc:
        raise CommandError("unknown hardware state") from exc
    if value["outputs_enabled"] != (state == HardwareState.ARMED):
        raise CommandError("inconsistent output-enable state")
    if value["estop_input"] and state not in (HardwareState.ESTOP, HardwareState.SHUTDOWN):
        raise CommandError("E-stop input is incompatible with reported state")
    if value["fault"] is not None and not isinstance(value["fault"], str):
        raise CommandError("fault must be a string or null")
    value["state"] = state
    value["positions"] = config.validate_positions(value["positions"])
    return HardwareStatus(**value)


class SimulatedHardware:
    """Passive simulator. Call tick() in the control loop to evaluate watchdogs.

    A real MCU must execute its watchdog independently of host traffic. Here
    outputs_enabled is only a simulated logical flag, never a hardware signal.
    """

    def __init__(self, config: HardwareConfig, *, clock: Callable[[], float] = time.monotonic):
        self.config = config
        self._clock = clock
        self._state = HardwareState.DISARMED
        self._positions = config.neutral
        self._last_sequence = -1
        self._last_receive = None
        self._estop_input = False
        self._fault = None
        self._last_clock = self._now()

    def _now(self) -> float:
        now = _finite(self._clock(), "local monotonic time")
        if now < 0:
            raise CommandError("local monotonic time must be nonnegative")
        return now

    def _update(self) -> float:
        try:
            now = self._now()
        except (CommandError, OSError):
            if self._state not in (HardwareState.ESTOP, HardwareState.SHUTDOWN):
                self._state, self._fault = HardwareState.FAILSAFE, "local_clock_invalid"
            raise
        if now < self._last_clock and self._state not in (
            HardwareState.ESTOP,
            HardwareState.SHUTDOWN,
        ):
            self._state, self._fault = HardwareState.FAILSAFE, "local_clock_regressed"
        self._last_clock = now
        if (
            self._state == HardwareState.ARMED
            and self._last_receive is not None
            and now - self._last_receive >= self.config.watchdog_s - 1e-12
        ):
            self._state, self._fault = HardwareState.FAILSAFE, "watchdog_timeout"
        return now

    def _status(self, now: float) -> HardwareStatus:
        return HardwareStatus(
            self._state,
            self._positions,
            self._state == HardwareState.ARMED,
            self._last_sequence,
            now,
            self._estop_input,
            self._fault,
        )

    def snapshot(self) -> HardwareStatus:
        return self._status(self._update())

    def tick(self) -> HardwareStatus:
        return self.snapshot()

    def receive(self, frame: bytes) -> HardwareStatus:
        now = self._update()  # Expiry is evaluated even for malformed traffic.
        command = decode_command(frame, self.config)
        if self._state == HardwareState.SHUTDOWN:
            raise CommandError("device is shut down")
        if command.sequence <= self._last_sequence:
            raise CommandError("duplicate or out-of-order sequence")
        if command.kind == "estop":
            self._state, self._fault = HardwareState.ESTOP, "command_estop"
        elif command.kind == "shutdown":
            self._state, self._fault = HardwareState.SHUTDOWN, "shutdown"
        elif command.kind == "reset":
            if (
                self._state not in (HardwareState.FAILSAFE, HardwareState.ESTOP)
                or self._estop_input
                or not command.reset_confirmed
            ):
                raise CommandError(
                    "reset requires a latched fault, released E-stop, and explicit confirmation"
                )
            self._state, self._fault = HardwareState.DISARMED, None
            self._last_receive = None
        elif command.kind == "arm":
            if self._state != HardwareState.DISARMED or self._estop_input:
                raise CommandError("arm requires disarmed state and released E-stop")
            self._state = HardwareState.ARMED
            self._last_receive = now
        elif command.kind == "disarm":
            if self._state not in (HardwareState.DISARMED, HardwareState.ARMED):
                raise CommandError("disarm cannot clear a latched fault")
            self._state = HardwareState.DISARMED
            self._last_receive = None
        elif command.kind == "position":
            if self._state != HardwareState.ARMED:
                raise CommandError("position command requires armed state")
            self._positions = command.positions
            self._last_receive = now
        self._last_sequence = command.sequence  # Commit only after full acceptance.
        return self._status(now)

    def set_estop(self, pressed: bool) -> HardwareStatus:
        if type(pressed) is not bool:
            raise CommandError("E-stop input must be a boolean")
        self._estop_input = pressed
        if pressed and self._state != HardwareState.SHUTDOWN:
            self._state, self._fault = HardwareState.ESTOP, "physical_estop_input"
        return self._status(self._update())

    def shutdown(self) -> HardwareStatus:
        """Remove simulated enable; do not command a potentially unsafe posture."""
        now = self._update()
        self._state, self._fault = HardwareState.SHUTDOWN, "shutdown"
        return self._status(now)
