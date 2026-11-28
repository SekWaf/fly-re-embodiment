"""Navigation-centre parts for the closed loop (docs/tracks/nav.md).

``HeadingSense``: a stand-in compass. The model's compass cannot hold a heading by itself
(its neurons are silent at rest and have no memory beyond about 50 ms), so the body's yaw
drives the EPG group of that heading each step; a real fly gets this from vision and self-motion.
``GoalSense``: drives a named set of fan-shaped-body neurons while a gate is on (the gate is
the caller's: for example the odor level the brain itself computed; this class never reads the
world). ``CxSteeringReadout``: left-minus-right of chosen descending neurons (default DNa02),
low-pass filtered, as a signed turn. Parts declare their provenance honestly.
"""

import math
from collections.abc import Mapping
from dataclasses import dataclass, field

from .pipeline import Provenance, StepContext


def _wrap(angle: float) -> float:
    return math.atan2(math.sin(angle), math.cos(angle))


@dataclass
class HeadingSense:
    """Drive the EPG bump at the body's heading (stand-in for vision and self-motion).

    ``cmap`` is a ``brain.compass.CompassMap``. ``sign`` (+1 or -1) and ``offset_rad`` map body
    yaw to compass phase: ``phase = sign * yaw + offset_rad``. The wiring fixes neither (the
    ring has no north and no direction), so they are calibrated once and recorded. The default
    ``sign=-1`` follows from the map's convention that DNa02 left-minus-right is positive when
    compass phase minus goal phase is in (0, 180) degrees, taking yaw counter-clockwise positive
    and positive turn = left; UNVERIFIED in the closed loop (a flip test must confirm it).
    """

    cmap: object
    peak_hz: float = 100.0
    sign: int = -1
    offset_rad: float = 0.0
    name: str = "heading"
    provenance: Provenance = field(
        default_factory=lambda: Provenance(
            "stand-in",
            "EPG bump at the body's yaw (real flies: vision and self-motion; the model "
            "compass cannot hold a heading)",
            "docs/tracks/nav.md",
        )
    )
    last_phase_rad: float = 0.0

    def __post_init__(self):
        if self.sign not in (1, -1):
            raise ValueError("sign must be +1 or -1")
        if not (math.isfinite(self.peak_hz) and self.peak_hz > 0):
            raise ValueError("peak_hz must be positive")

    def phase_of(self, yaw_rad: float) -> float:
        return _wrap(self.sign * yaw_rad + self.offset_rad)

    def stimulus(self, ctx: StepContext) -> dict[str, float]:
        self.last_phase_rad = self.phase_of(ctx.obs.yaw_rad)
        return self.cmap.bump(self.last_phase_rad, self.peak_hz)

    def row(self) -> dict:
        return {"compass_phase_deg": round(math.degrees(self.last_phase_rad), 1)}

    def reset(self) -> None:
        self.last_phase_rad = 0.0


@dataclass
class GoalSense:
    """Drive ``ids`` at ``rate_hz`` while ``gate(ctx)`` is true (hand-made encoder).

    ``gate`` is a function of the StepContext; to keep the loop honest it should depend on
    brain-computed values placed in ``ctx.extra`` (for example a readout's signal), not on the
    world. With ``gate=None`` the goal is always on.
    """

    ids: list
    rate_hz: float = 100.0
    gate: object = None
    name: str = "goal"
    provenance: Provenance = field(
        default_factory=lambda: Provenance(
            "hand-made", "fan-shaped-body goal neurons driven at a fixed rate when gated"
        )
    )
    on: bool = False

    def __post_init__(self):
        if not self.ids:
            raise ValueError("goal needs neuron IDs")
        if not (math.isfinite(self.rate_hz) and self.rate_hz >= 0):
            raise ValueError("rate_hz must be finite and nonnegative")

    def stimulus(self, ctx: StepContext) -> dict[str, float]:
        self.on = True if self.gate is None else bool(self.gate(ctx))
        return dict.fromkeys(self.ids, self.rate_hz) if self.on else {}

    def row(self) -> dict:
        return {"goal_on": self.on}

    def reset(self) -> None:
        self.on = False


@dataclass
class UpwindGoalSense:
    """Phased goal at the compass phase of the upwind direction, gated (stand-in).

    The model cannot carry wind direction into the compass (Johnston's organ -> PFN/EPG gave
    0 Hz; docs/tracks/nav.md), so the world's upwind bearing is put into the goal's phase here:
    ``phases`` are goal-neuron phases from ``brain.compass.goal_phases``; they are driven by
    ``compass.phase_bump`` at the phase ``heading.phase_of(ctx.wind_from_rad)``, so the goal
    and the heading bump share one calibration. ``gate`` (a function of the StepContext, for
    example the brain's own smell signal in ``ctx.extra``) switches it on; with no gate it is
    always on. The connectome supplies the comparison with the heading (PFL3 -> DNa02); the
    upwind angle and the gate are given.
    """

    phases: dict
    heading: object  # HeadingSense: shares sign and offset
    rate_hz: float = 100.0
    gate: object = None
    name: str = "upwind_goal"
    provenance: Provenance = field(
        default_factory=lambda: Provenance(
            "stand-in",
            "goal-neuron bump at the upwind direction's compass phase (the model does not carry "
            "wind direction into the compass)",
            "docs/tracks/nav.md",
        )
    )
    on: bool = False

    def __post_init__(self):
        if not self.phases:
            raise ValueError("upwind goal needs phased neurons")
        if not (math.isfinite(self.rate_hz) and self.rate_hz >= 0):
            raise ValueError("rate_hz must be finite and nonnegative")

    def stimulus(self, ctx: StepContext) -> dict[str, float]:
        from .brain.compass import phase_bump

        self.on = ctx.wind_from_rad is not None and (self.gate is None or bool(self.gate(ctx)))
        if not self.on:
            return {}
        return phase_bump(self.phases, self.heading.phase_of(ctx.wind_from_rad), self.rate_hz)

    def row(self) -> dict:
        return {"upwind_goal_on": self.on}

    def reset(self) -> None:
        self.on = False


@dataclass
class CxSteeringReadout:
    """Signed turn from left-minus-right descending-neuron rates (brain readout, hand-made decoder).

    ``turn`` = tanh(filtered (L - R - lean * (L + R)) / scale_hz); positive turns left (same
    convention as foraging.BrainOdorSteering). Rates are summed per side over the IDs.
    """

    ids: dict  # {"left": [...], "right": [...]}
    scale_hz: float = 50.0
    tau_s: float = 0.1
    lean: float = 0.0
    name: str = "cx_steering"
    provenance: Provenance = field(
        default_factory=lambda: Provenance(
            "brain", "DNa02 left-minus-right from the brain; low-pass and tanh are hand-made"
        )
    )
    filtered: float = 0.0
    last_turn: float = 0.0

    def __post_init__(self):
        for side in ("left", "right"):
            if not self.ids.get(side):
                raise ValueError(f"no {side} steering neurons")
        if not (self.scale_hz > 0 and self.tau_s >= 0):
            raise ValueError("scale_hz must be positive and tau_s nonnegative")
        self.readout_ids = [*self.ids["left"], *self.ids["right"]]

    def read(self, rates: Mapping[str, float], ctx: StepContext) -> dict:
        left = sum(rates[i] for i in self.ids["left"])
        right = sum(rates[i] for i in self.ids["right"])
        diff = left - right - self.lean * (left + right)
        alpha = 1.0 if self.tau_s == 0 else -math.expm1(-ctx.dt / self.tau_s)
        self.filtered += alpha * (diff - self.filtered)
        self.last_turn = math.tanh(self.filtered / self.scale_hz)
        return {"turn": self.last_turn, "left_hz": left, "right_hz": right}

    def row(self) -> dict:
        return {"cx_turn": round(self.last_turn, 4)}

    def reset(self) -> None:
        self.filtered = 0.0
        self.last_turn = 0.0
