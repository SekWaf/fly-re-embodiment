"""Small, explicit boundaries. Time is seconds; neural IDs never pass through float."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Observation:
    time_s: float
    position_mm: tuple[float, float, float]
    yaw_rad: float
    upright_cosine: float
    touch_left: float = 0.0
    touch_right: float = 0.0
    antenna_left_mm: tuple[float, float, float] | None = None
    antenna_right_mm: tuple[float, float, float] | None = None


@dataclass(frozen=True)
class MotorCommand:
    left: float = 0.0
    right: float = 0.0
    behavior: str = "hold"
    groom_strength: float = 0.0


class BrainBackend(Protocol):
    metadata: dict

    def step(self, duration_s: float, stimulus_rates_hz: dict[str, float]) -> dict[str, float]: ...
    def reset(self, seed: int = 0) -> None: ...
    def silence(self, ids: Sequence[str]) -> None: ...


class SensoryEncoder(Protocol):
    def encode(self, observation: Observation) -> dict[str, float]: ...


class MotorDecoder(Protocol):
    def decode(self, rates_hz: Mapping[str, float], duration_s: float) -> MotorCommand: ...


class LocomotionController(Protocol):
    def step(self, descending_signal, observation): ...


class RobotBody(Protocol):
    def observe(self) -> Observation: ...
    def advance(self, duration_s: float, drive: tuple[float, float]) -> None: ...
    def advance_command(self, duration_s: float, command: MotorCommand) -> None: ...
    def close(self) -> None: ...


class PhysicsEnvironment(Protocol):
    timestep: float

    def step(self) -> None: ...
    def close(self) -> None: ...


class HardwareInterface(Protocol):
    def receive(self, payload: bytes): ...
    def tick(self): ...
    def set_estop(self, active: bool): ...
    def shutdown(self): ...
