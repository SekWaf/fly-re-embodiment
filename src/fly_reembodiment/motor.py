"""Motor output of the brain, from measured descending-neuron relations (docs/tracks/motor.md).

Steering (``config["motor_mapping"] = "measured"``): ``MeasuredSteeringReadout`` replaces the
hand-made ``SteeringReadout``. The yaw rate it asks for is the measured walking-fly relation
between descending-neuron firing and turning, then converted to leg drives with the body's
own calibration; there is no separate turning rule and no tanh scale.

  yaw rate (deg/s, left turn +) = sum over DNa02, DNa01 of  gain x (left - right firing rate),
  each rate filtered by a causal kernel that peaks about 130-150 ms after the spikes.

Measured numbers (Rayshubskiy et al., eLife 102230 (2024/25), read verbatim from the PDF text and
figures; the slopes below were read off the plotted points by eye, so UNVERIFIED to about +-30 %):
  * Fig. 2D: slope of rotational velocity on firing rate, one cell on the ball: DNa02 about 4
    (deg/s)/(spike/s) (points 2.8 to 4.8), DNa01 about 1 (points 0 to 1.7). Text: DNa02 "operates
    with higher gain"; slopes differ (p = 1e-4, paired t test, 4 flies).
  * Fig. 3C: for two DNa02 together, rotational velocity is "essentially linear through its entire
    dynamic range" of the right-left rate difference (about +-100 spikes/s, up to about 600 deg/s),
    about 7 (deg/s)/(spike/s): twice the one-cell slope, as the two-cell sum predicts.
  * Text: neural activity is compared with behaviour 150 ms later ("average lag").
  * Fig. 1E: DNa02's steering filter is narrow and biphasic (transient), DNa01's wider and
    monophasic (sustained); both peak about 130 ms after a spike. Kernel shapes here are gamma
    functions matched by eye to those peaks and widths (DNa02 half width about 115 ms, DNa01 about
    200 ms) with unit area, so the slopes above are the steady gains. The small negative lobe of
    DNa02's filter is left out.

Legs: Yang et al. 2024 (PMC12778575, Fig. 4): DNa02 shortens the strides of the leg side it sits on
(mainly the return stroke); DNg13 lengthens the strides of the OPPOSITE side (power and return
stroke), forward velocity unchanged. So DNa01/DNa02 slow the ipsilateral side's drive and DNg13
speeds the contralateral side's drive. ``dng13_gain`` has no measured number (text gives only a linear
correlation with rotational velocity, Fig. 2A-B): default 0.0, hand-set if used.

Body calibration (FlyGym on this PC, steady turns 1.2 s after straight walking, from the lead's
table): yaw rate = 199 deg/s x (outer drive - inner drive), least squares through the origin over the
five points (residuals within 17 deg/s). ``YAW_DEG_S_PER_DRIVE`` holds it; inner drive is limited
to ``-max_reverse``, so the largest turn is 199 x (1 + 0.4) = 279 deg/s.

Speed (``config["speed_mapping"] = "measured"``): ``WalkingCommandReadout`` reads walking-command
neurons whose identity and sign come from the literature: Roadrunner neurons RRN (FlyWire type
CB0257, one pair, cholinergic: Dallmann et al. bioRxiv 2026.01.04.697356, graded speed, straight
walking), P9 (DNp09; Bidaye et al. 2020 Neuron 108:469: forward walking with an ipsilateral turn) and
oDN1 (DNg97; Sapkal et al. 2024). Bolt protocerebral neurons are an upstream walking population
spanning several annotation types (Dahlhoff and Liessem et al. 2026, Fig. 4D). Their effects can
reach the existing descending readouts through the graph. The firing-rate-to-speed gain defaults
to a clipped linear conversion with a hand-set floor and ceiling.
"""

import math
from collections import deque
from dataclasses import dataclass, field
from itertools import pairwise

import numpy as np

from .pipeline import Provenance, ReadoutContext, StepContext

# Rayshubskiy et al. Fig. 2D / 3C, read by eye (UNVERIFIED +-30 %). (deg/s) per (spike/s), per neuron.
DNA02_GAIN = 4.0
DNA01_GAIN = 1.0
LAG_S = 0.15  # Rayshubskiy et al.: neural activity compared with behaviour 150 ms later
# Gamma kernels with the peak at about 130-150 ms (Fig. 1E), unit area: shape k, scale theta (s).
DNA02_KERNEL = (9.0, 0.0163)  # peak (k-1) theta = 130 ms, half width about 115 ms
DNA01_KERNEL = (4.0, 0.0433)  # peak 130 ms, half width about 200 ms
KERNEL_S = 0.6

# FlyGym body, steady turn (deg/s) per unit of (outer - inner) leg drive. Fitted to the lead's table.
CALIBRATION = (  # (outer, inner, steady deg/s)
    (0.43, 0.215, 41.0),
    (0.43, 0.0, 71.0),
    (0.8, 0.0, 151.0),
    (0.8, -0.32, 239.0),
    (1.2, 0.0, 234.0),
)
YAW_DEG_S_PER_DRIVE = 199.0

GROUPS = {  # name -> annotation cell_type values (the FlyWire v783 annotation table)
    "DNa01": ("DNa01",),
    "DNa02": ("DNa02",),
    "DNg13": ("DNg13",),
    "P9": ("DNp09", "DNp71"),  # hemibrain type DNp09 (two FlyWire types per side)
    "oDN1": ("DNg97",),
    "RRN": ("CB0257",),
}


def fit_yaw_per_drive(points=CALIBRATION) -> tuple[float, float]:
    """Least-squares slope of yaw rate on (outer - inner), through the origin, and the largest
    absolute residual (deg/s)."""
    d = np.array([o - i for o, i, _ in points])
    w = np.array([v for _, _, v in points])
    slope = float(d @ w / (d @ d))
    return slope, float(np.max(np.abs(w - slope * d)))


def motor_ids(table) -> dict:
    """{group: {"left": [ids], "right": [ids]}} from the annotation table (soma side)."""
    ct = table.cell_type.fillna("")
    found = {}
    for group, types in GROUPS.items():
        # hemibrain-matched types: DNp71 is the hemibrain DNp09 in the annotation table
        hit = (
            ct.isin(types)
            if group != "P9"
            else (ct == "DNp09") | ((ct == "DNp71") & (table.hemibrain_type.fillna("") == "DNp09"))
        )
        found[group] = {s: sorted(table.index[hit & (table.side == s)]) for s in ("left", "right")}
        if not all(found[group].values()):
            raise ValueError(f"motor group {group} is missing a side in the annotation table")
    return found


def type_ids(table, cell_types) -> list:
    """Every neuron (both sides) of the given annotation cell types."""
    ct = table.cell_type.fillna("")
    ids = sorted(table.index[ct.isin(tuple(cell_types))])
    if not ids:
        raise ValueError(f"no neurons of types {list(cell_types)} in the annotation table")
    return ids


def gamma_kernel(shape: float, scale_s: float, dt: float, length_s: float = KERNEL_S) -> np.ndarray:
    """Unit-area causal kernel sampled every ``dt``; element 0 is the newest sample's weight."""
    t = (np.arange(round(length_s / dt)) + 0.5) * dt
    k = t ** (shape - 1) * np.exp(-t / scale_s)
    return k / k.sum()


def drive_difference(yaw_deg_s: float) -> float:
    """Leg-drive difference (outer - inner) that makes the body turn at ``yaw_deg_s``."""
    return yaw_deg_s / YAW_DEG_S_PER_DRIVE


@dataclass
class MeasuredSteeringReadout:
    """DNa02, DNa01 (and DNg13) left-right firing -> measured yaw rate -> leg drive changes.

    Emits ``turn_delta`` (change of left drive, change of right drive, in leg-drive units) and,
    for logging and old code, ``turn`` (-1..1, the yaw rate over the most the legs can give).
    ``filtered`` holds the requested yaw rate (deg/s) for the trace.
    """

    steering_ids: dict  # {"left": [...], "right": [...]} DNa01 + DNa02 (circuit manifest)
    ids: dict  # motor_ids(): groups DNa01, DNa02, DNg13, P9
    max_reverse: float = 0.4
    dna02_gain: float = DNA02_GAIN
    dna01_gain: float = DNA01_GAIN
    dng13_gain: float = 0.0
    p9_turn_gain: float = 0.0
    lean: float = 0.0
    filtered: float = 0.0
    steer_hz: list = field(default_factory=lambda: [0.0, 0.0])
    yaw_parts: dict = field(default_factory=dict)
    name: str = "steering"
    _hist: dict = field(default_factory=dict, repr=False)
    _kernels: dict = field(default_factory=dict, repr=False)

    def __post_init__(self):
        for v in (self.dna02_gain, self.dna01_gain, self.dng13_gain, self.p9_turn_gain):
            if not (math.isfinite(v) and v >= 0):
                raise ValueError("motor gains must be finite and nonnegative")
        if not (math.isfinite(self.lean) and abs(self.lean) < 1):
            raise ValueError("lean must be finite and between -1 and 1")
        if not (math.isfinite(self.max_reverse) and 0 <= self.max_reverse <= 1.5):
            raise ValueError("max_reverse must be in [0, 1.5]")

    def _group_ids(self, group: str, side: str) -> list:
        return self.ids[group][side]

    @property
    def readout_ids(self) -> list:
        used = ["DNa01", "DNa02"]
        if self.dng13_gain:
            used.append("DNg13")
        if self.p9_turn_gain:
            used.append("P9")
        ids = [i for g in used for s in ("left", "right") for i in self._group_ids(g, s)]
        return list(dict.fromkeys([*self.steering_ids["left"], *self.steering_ids["right"], *ids]))

    @property
    def provenance(self) -> Provenance:
        what = (
            f"yaw rate = DNa02 {self.dna02_gain:g} and DNa01 {self.dna01_gain:g} (deg/s per spike/s) "
            "x filtered left-minus-right rate (150 ms lag, gamma kernels), then legs from the body's "
            f"calibration ({YAW_DEG_S_PER_DRIVE:g} deg/s per unit of outer-minus-inner drive); "
            "the DN gains were read by eye from figures, kernel shapes matched by eye"
        )
        if self.dng13_gain:
            what += f"; DNg13 speeds the opposite side, gain {self.dng13_gain:g} (hand-set)"
        if self.lean:
            what += f"; minus {self.lean:g} x left+right sum"
        return Provenance(
            "measured",
            what,
            "Rayshubskiy et al. eLife 102230 Figs 1E, 2D, 3C; Yang et al. 2024 PMC12778575 Fig. 4",
        )

    def _kernel(self, gid: str, dt: float):
        if gid not in self._kernels or self._kernels[gid][0] != dt:
            shape, scale = DNA02_KERNEL if gid == "DNa02" else DNA01_KERNEL
            self._kernels[gid] = (dt, gamma_kernel(shape, scale, dt))
        return self._kernels[gid][1]

    def _filtered_difference(self, key: str, difference: float, dt: float) -> float:
        kernel = self._kernel(key, dt)
        hist = self._hist.setdefault(key, deque(maxlen=len(kernel)))
        hist.appendleft(difference)
        # Missing history is zero rate difference (the fly walked straight before).
        recent = np.zeros(len(kernel))
        recent[: len(hist)] = hist
        return float(recent @ kernel)

    def _side_rate(self, rates, group: str, side: str) -> float:
        return float(sum(rates[i] for i in self._group_ids(group, side)))

    def read(self, rates, ctx: ReadoutContext) -> dict:
        dt = ctx.dt
        r = {
            (g, s): self._side_rate(rates, g, s)
            for g in ("DNa01", "DNa02")
            for s in ("left", "right")
        }
        self.steer_hz = [
            r["DNa01", "left"] + r["DNa02", "left"],
            r["DNa01", "right"] + r["DNa02", "right"],
        ]
        total = self.steer_hz[0] + self.steer_hz[1]
        # Lean (measured with equal input on both sides): removed as a share of the summed rate.
        d02 = (
            r["DNa02", "left"]
            - r["DNa02", "right"]
            - self.lean * (r["DNa02", "left"] + r["DNa02", "right"])
        )
        d01 = (
            r["DNa01", "left"]
            - r["DNa01", "right"]
            - self.lean * (r["DNa01", "left"] + r["DNa01", "right"])
        )
        ipsi = self.dna02_gain * self._filtered_difference("DNa02", d02, dt)
        ipsi += self.dna01_gain * self._filtered_difference("DNa01", d01, dt)
        if self.p9_turn_gain:
            d9 = self._side_rate(rates, "P9", "left") - self._side_rate(rates, "P9", "right")
            ipsi += self.p9_turn_gain * self._filtered_difference("P9", d9, dt)
        contra = 0.0
        if self.dng13_gain:
            d13 = self._side_rate(rates, "DNg13", "left") - self._side_rate(rates, "DNg13", "right")
            contra = self.dng13_gain * self._filtered_difference("DNg13", d13, dt)
        self.yaw_parts = {"ipsilateral_deg_s": ipsi, "contralateral_deg_s": contra, "sum_hz": total}
        self.filtered = ipsi + contra
        a, b = drive_difference(ipsi), drive_difference(contra)
        # Ipsilateral DNs slow the drive of their own side; DNg13 speeds the opposite side.
        dl = -max(a, 0.0) + max(-b, 0.0)
        dr = -max(-a, 0.0) + max(b, 0.0)
        largest = 1.0 + self.max_reverse
        return {
            "turn": max(-1.0, min(1.0, (dr - dl) / largest)),
            "turn_delta": (dl, dr),
        }

    def row(self) -> dict:
        return {"steer_hz": self.steer_hz, "yaw_request_deg_s": round(self.filtered, 2)}

    def reset(self) -> None:
        self.filtered = 0.0
        self._hist.clear()


def apply_turn_delta(
    forward: float, delta: tuple, max_reverse: float, *, forward_only: bool = False
) -> tuple[float, float]:
    """Left and right leg drive: the forward drive plus the DN-requested change, with a side's drive
    never below ``-max_reverse`` x forward (FlyGym reverses a side for a negative drive) or above
    1.5 (the body's limit). Forward-only allocation moves any unachievable inner-leg reduction
    to the other side to preserve the requested difference without reversing the leg oscillators.
    """
    if forward_only:
        left, right = forward + delta[0], forward + delta[1]
        offset = max(0.0, -min(left, right))
        return min(1.5, left + offset), min(1.5, right + offset)
    low = -max_reverse * forward
    return tuple(min(1.5, max(low, forward + d)) for d in delta)


def validate_stationary_yaw_curve(curve: dict) -> None:
    """Accept measured yaw magnitudes paired with increasing bilateral drive differences."""
    keys = ("yaw_deg_s", "drive_difference")
    if not isinstance(curve, dict) or set(curve) != set(keys):
        raise ValueError("Stationary yaw curve needs yaw_deg_s and drive_difference arrays")
    yaw, difference = (curve[key] for key in keys)
    if not (
        isinstance(yaw, (list, tuple)) and isinstance(difference, (list, tuple))
        and len(yaw) == len(difference) >= 2
        and all(
            all(type(value) in (int, float) and math.isfinite(value) for value in samples)
            and samples[0] == 0
            and all(lower < upper for lower, upper in pairwise(samples))
            for samples in (yaw, difference)
        )
        and difference[-1] <= 3.0
    ):
        raise ValueError("Stationary yaw curve must increase from zero within opposed-drive limits")


def reflected_turn_drive(
    forward: float, delta: tuple, *, preserve_forward: bool = False, stationary_yaw_curve: dict | None = None,
) -> tuple[float, float]:
    """Allocate a neural turn to opposed strides and optionally keep the common drive."""
    request = YAW_DEG_S_PER_DRIVE * (delta[1] - delta[0])
    difference = abs(request) / YAW_DEG_S_PER_DRIVE
    if stationary_yaw_curve is not None and forward == 0.0:
        difference = float(np.interp(abs(request), stationary_yaw_curve["yaw_deg_s"],
                                     stationary_yaw_curve["drive_difference"]))
    outer = max(forward, min(1.5, difference / 2))
    inner = max(-1.5, outer - difference)
    if preserve_forward:
        half_difference = (outer - inner) / 2
        common = min(forward, 1.5 - half_difference)
        outer, inner = common + half_difference, common - half_difference
    return (inner, outer) if request >= 0 else (outer, inner)


@dataclass
class WalkingCommandDrive:
    """Hand-set background on the walking-command neurons while the fly walks (stand-in, like
    ``WalkingStateDrive`` for DNa01/DNa02): the model has no walking-state input, so RRN, P9 and
    oDN1 are silent without it. The brain then raises or lowers their rate."""

    ids: list
    rate_hz: float
    weight_mv: float = 2.0
    name: str = "walking_command_drive"

    def __post_init__(self):
        if not (math.isfinite(self.rate_hz) and self.rate_hz >= 0):
            raise ValueError("command_drive_hz must be finite and nonnegative")

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "stand-in",
            f"{self.rate_hz:g} Hz x {self.weight_mv:g} mV background on walking-command neurons "
            "(walking-state input missing from the brain data)",
        )

    def attach(self, brain, body) -> None:
        brain.set_drive_weight(self.ids, self.weight_mv, label="command neuron background drive")

    def stimulus(self, ctx: StepContext) -> dict:
        return dict.fromkeys(self.ids, self.rate_hz)

    def row(self) -> dict:
        return {}

    def reset(self) -> None:
        pass


@dataclass
class WalkingCommandReadout:
    """Forward drive from walking-command neurons: ``base_drive x clip(1 + (rate - rest_hz) /
    span_hz, floor, ceiling)``, ``rate`` being the low-pass filtered mean rate of the command
    neurons. ``rest_hz`` is their rate under the walking-state background with no other input (a
    model calibration); ``span_hz`` is the rate rise that adds one full base drive (hand-set from
    the model's response to Roadrunner stimulation, runs/motor-screen). Floor, ceiling and the
    linear form are hand-set; no published speed-per-spike number exists."""

    ids: list
    rest_hz: float
    span_hz: float = 25.0
    base_drive: float = 1.0
    floor: float = 0.3
    ceiling: float = 1.5
    tau_s: float = 0.2
    what: str = "walking-command neurons"
    filtered: float = 0.0
    forward: float = 1.0
    name: str = "speed"
    actuator_curve: dict | None = None

    def __post_init__(self):
        if not self.ids or not (math.isfinite(self.rest_hz) and self.rest_hz >= 0):
            raise ValueError("speed readout needs IDs and a nonnegative rest rate")
        if not (math.isfinite(self.span_hz) and self.span_hz > 0):
            raise ValueError("span_hz must be finite and positive")
        if not 0 <= self.floor <= self.ceiling <= 1.5:
            raise ValueError("floor must lie between 0 and ceiling, at most 1.5")
        self.filtered = self.rest_hz
        self.forward = self.base_drive

    @classmethod
    def for_native(cls, ids, config, what="walking-command neurons"):
        """Start at rest with no motor floor or non-neural drive."""
        span = float(config.get("speed_span_hz", 25.0))
        readout = cls(
            ids, span, span, config["base_drive"], 0.0,
            float(config.get("speed_ceiling", 1.5)), float(config.get("speed_tau_s", 0.2)), what,
            actuator_curve=config.get("native_forward_curve"),
        )
        readout.filtered = readout.forward = 0.0
        return readout

    @property
    def readout_ids(self) -> list:
        return list(self.ids)

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "brain",
            f"forward drive = base x (1 + (mean rate of {self.what} - {self.rest_hz:g} Hz rest) / "
            f"{self.span_hz:g} Hz), clipped to [{self.floor:g}, {self.ceiling:g}] (span, floor and "
            "ceiling hand-set; which neurons and the sign are from the literature or model screen)",
            "Dallmann et al. bioRxiv 2026.01.04.697356 (RRN); Bidaye et al. 2020 Neuron (P9, BPN); "
            "Sapkal et al. 2024 (oDN1)",
        )

    def read(self, rates, ctx: ReadoutContext) -> dict:
        mean = sum(rates[i] for i in self.ids) / len(self.ids)
        self.filtered += -math.expm1(-ctx.dt / self.tau_s) * (mean - self.filtered)
        gain = 1.0 + (self.filtered - self.rest_hz) / self.span_hz
        self.forward = self.base_drive * min(self.ceiling, max(self.floor, gain))
        request = self.forward
        if self.actuator_curve is not None:
            drives = self.actuator_curve["actuator_drive"]
            speeds = self.actuator_curve["speed_mm_s"]
            if 0.0 < request < drives[-1]:
                request = float(np.interp(speeds[-1] * request / drives[-1], speeds, drives))
        return {"forward": request}

    def row(self) -> dict:
        return {"forward_drive": round(self.forward, 3), "command_hz": round(self.filtered, 2)}

    def reset(self) -> None:
        self.filtered, self.forward = self.rest_hz, self.base_drive


def validate_forward_curve(curve: dict) -> None:
    """Require a finite, invertible body calibration starting at true rest."""
    if not isinstance(curve, dict) or set(curve) != {"actuator_drive", "speed_mm_s"}:
        raise ValueError("A native forward curve needs paired speeds and actuator drives")
    drives, speeds = curve["actuator_drive"], curve["speed_mm_s"]
    if (
        not isinstance(drives, (list, tuple)) or not isinstance(speeds, (list, tuple))
        or len(drives) != len(speeds) or len(drives) < 2
        or any(type(v) not in (float, int) or not math.isfinite(v) for v in (*drives, *speeds))
        or drives[0] != 0 or speeds[0] != 0 or drives[-1] > 1.5
        or any(a >= b for values in (drives, speeds) for a, b in pairwise(values))
    ):
        raise ValueError("Native forward calibration needs strictly increasing pairs starting at zero")


@dataclass
class DirectStimulus:
    """Experiment control: force named neurons to fire at set rates in a time window (a stand-in
    for an optogenetic or current-injection experiment). ``plan``: list of
    {"ids": [...], "rate_hz": x, "start_s": a, "stop_s": b}; ``baseline``: {"ids": [...], "rate_hz": x}
    held the whole run (the neurons' resting rate under the walking-state stand-in)."""

    plan: list
    baseline: dict | None = None
    name: str = "direct_stimulus"

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "stand-in",
            "experimenter-forced spikes on named neurons (test of the motor mapping, not a sense)",
        )

    def stimulus(self, ctx: StepContext) -> dict:
        rates = {}
        if self.baseline:
            rates.update(dict.fromkeys(self.baseline["ids"], self.baseline["rate_hz"]))
        for step in self.plan:
            if step["start_s"] <= ctx.t < step["stop_s"]:
                rates.update(dict.fromkeys(step["ids"], step["rate_hz"]))
        return rates

    def row(self) -> dict:
        return {}

    def reset(self) -> None:
        pass
