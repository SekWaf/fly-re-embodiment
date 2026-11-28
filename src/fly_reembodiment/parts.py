"""The closed loop's parts (``pipeline.Sense`` and ``pipeline.Readout``), one class each.

Senses: smell (vinegar receptor neurons, optional measured resting firing), the hand-set
walking-state drive on the steering neurons, sight, mouth taste, foot taste (stand-in),
wind on the antennae, and dust on the antennae. Readouts: steering from DNa01/DNa02,
grooming from aDN1, and a record of the feeding neurons' spikes.

Each part keeps the exact arithmetic it had inside foraging.py before 2026-11-28, so runs
are unchanged (scripts/loop_parity.py checks this).
"""

import math
from dataclasses import dataclass, field

from .pipeline import Provenance, StepContext
from .senses import ExtraSenses, WindSense


def turn_to_drive(turn: float, forward: float, max_reverse: float) -> tuple[float, float]:
    """Hand-made legs rule: the inner side slows and steps backward for sharp turns
    (FlyGym's controller reverses a side for a negative drive). ``turn`` > 0 turns left."""
    inner = forward * (1 - (1 + max_reverse) * abs(turn))
    if turn > 0:
        return (inner, forward)
    return (forward, inner)


@dataclass
class SmellSense:
    """Odor intensity at each antenna -> that antenna's vinegar receptor neurons.

    Encoder (hand-made): ``rate_max_hz * clip(1 + log10(I) / 3, 0, 1)`` (log), or a Hill
    function ``rate_max_hz * I^n / (I^n + ec50^n)``. ``spontaneous``: resting rate of every
    olfactory receptor neuron by ID (measured mean 8 Hz, Wilson 2013 review); the odor rate
    of the smelled neurons is added on top.
    """

    input_ids: dict
    rate_max_hz: float = 150.0
    encoder: str = "log"
    ec50: float = 0.05
    hill: float = 1.0
    spontaneous: dict = field(default_factory=dict)
    stimulus_hz: list = field(default_factory=lambda: [0.0, 0.0])
    name: str = "smell"

    def __post_init__(self):
        if not (math.isfinite(self.rate_max_hz) and self.rate_max_hz > 0):
            raise ValueError("rate_max_hz must be finite and positive")
        for side in ("left", "right"):
            if not self.input_ids.get(side):
                raise ValueError(f"Missing {side} input neuron IDs")
        if self.encoder not in ("log", "hill"):
            raise ValueError("encoder must be log or hill")
        if not all(math.isfinite(v) and v > 0 for v in (self.ec50, self.hill)):
            raise ValueError("ec50 and hill must be finite and positive")

    @property
    def provenance(self) -> Provenance:
        what = "odor -> receptor rate: " + (
            "Hill function" if self.encoder == "hill" else "log compression"
        )
        if self.spontaneous:
            hz = next(iter(self.spontaneous.values()))
            what += f"; every receptor neuron also fires {hz:g} Hz at rest (measured)"
        return Provenance(
            "hand-made", what, "Wilson 2013 (resting rate)" if self.spontaneous else ""
        )

    @property
    def ids(self) -> set:
        return set(self.input_ids["left"]) | set(self.input_ids["right"])

    def encode(self, intensity: float) -> float:
        if not math.isfinite(intensity) or intensity < 0:
            raise ValueError("Odor intensity must be finite and nonnegative")
        if intensity == 0:
            return 0.0
        if self.encoder == "hill":
            x = intensity**self.hill
            return self.rate_max_hz * x / (x + self.ec50**self.hill)
        return self.rate_max_hz * min(1.0, max(0.0, 1 + math.log10(intensity) / 3))

    def stimulus(self, ctx: StepContext) -> dict:
        self.stimulus_hz = [self.encode(ctx.odor[0]), self.encode(ctx.odor[1])]
        rates = dict(self.spontaneous)
        for side, rate in zip(("left", "right"), self.stimulus_hz, strict=True):
            for i in self.input_ids[side]:
                rates[i] = self.spontaneous.get(i, 0.0) + rate
        return rates

    def row(self) -> dict:
        return {"stimulus_rate_hz": self.stimulus_hz}

    def reset(self) -> None:
        pass


@dataclass
class WalkingStateDrive:
    """Hand-set background on the steering neurons while the fly walks: the model has no
    walking-state input, while real DNa02 is active whenever the fly walks. The brain's
    input weight onto these neurons is set once by ``install``."""

    ids: list
    rate_hz: float
    weight_mv: float = 2.0
    name: str = "walking_state_drive"

    def __post_init__(self):
        if not (math.isfinite(self.rate_hz) and self.rate_hz >= 0):
            raise ValueError("dn_drive_hz must be finite and nonnegative")

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "stand-in",
            f"{self.rate_hz:g} Hz x {self.weight_mv:g} mV background on DNa01/DNa02 "
            "(walking-state input missing from the brain data)",
        )

    def install(self, brain) -> None:
        brain.set_drive_weight(self.ids, self.weight_mv, label="DN background drive")

    def stimulus(self, ctx: StepContext) -> dict:
        return dict.fromkeys(self.ids, self.rate_hz)

    def row(self) -> dict:
        return {}

    def reset(self) -> None:
        pass


@dataclass
class VisionSense:
    """Compound-eye brightness -> photoreceptors or lamina cells (senses.ExtraSenses)."""

    encoder: ExtraSenses
    name: str = "vision"

    @property
    def provenance(self) -> Provenance:
        what = (
            "sign-corrected: photoreceptors silent, L1-L3 rise as their lenses darken"
            if self.encoder.lamina is not None
            else "each photoreceptor at its own lens's brightness"
            if self.encoder.eye_map is not None
            else "eye band brightness to photoreceptors"
        )
        return Provenance("hand-made", what)

    def stimulus(self, ctx: StepContext) -> dict:
        return self.encoder.encode(ctx.body.ommatidia(), ctx.eating)

    def row(self) -> dict:
        return {"eye_light": self.encoder.eye_light}

    def reset(self) -> None:
        pass


@dataclass
class MouthTasteSense:
    """While the fly eats, every sugar and water taste neuron fires at ``rate_hz``."""

    ids: list
    rate_hz: float = 100.0
    on: bool = False
    name: str = "mouth_taste"

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "hand-made",
            f"sugar and water taste neurons at {self.rate_hz:g} Hz while eating "
            "(eating itself starts by the reach rule)",
        )

    def stimulus(self, ctx: StepContext) -> dict:
        self.on = bool(ctx.eating)
        return dict.fromkeys(self.ids, self.rate_hz if self.on else 0.0)

    def row(self) -> dict:
        return {"taste_on": self.on}

    def reset(self) -> None:
        pass


@dataclass
class LegTasteSense:
    """A foot standing on food drives that side's leg taste neurons (LgAG1-9). Stand-in:
    real leg sugar neurons act through the nerve cord, absent from the brain data
    (runs/leg-taste-screen: LgAG -> MN9 = 0 Hz)."""

    ids: dict  # side -> neuron IDs
    rate_hz: float = 100.0
    name: str = "leg_taste"

    @property
    def provenance(self) -> Provenance:
        return Provenance("stand-in", "foot on food -> LgAG1-9 of that side; also starts eating")

    def stimulus(self, ctx: StepContext) -> dict:
        feet = ctx.extra.get("feet_on_food", [])
        sides = {"left" if f.startswith("l") else "right" for f in feet}
        return {i: self.rate_hz for side in sides for i in self.ids[side]}

    def row(self) -> dict:
        return {}

    def reset(self) -> None:
        pass


@dataclass
class WindOnAntennae:
    """Wind direction -> Johnston's organ zone C/E neurons (senses.WindSense)."""

    encoder: WindSense
    name: str = "wind"

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "hand-made",
            "wind bearing -> zone C/E rates (cosine shape and rate hand-set)",
            "Yorozu et al. 2009 (four directions)",
        )

    def stimulus(self, ctx: StepContext) -> dict:
        return self.encoder.stimulus(ctx.wind_from_rad, ctx.obs.yaw_rad)

    def row(self) -> dict:
        return {"wind_sense_hz": dict(self.encoder.last_hz)}

    def reset(self) -> None:
        pass


@dataclass
class DustSense:
    """Dust on the antennae drives the grooming circuit's Johnston's organ neurons
    (foraging.Dust holds the level; GroomReadout clears it)."""

    dust: object  # foraging.Dust
    name: str = "dust"

    @property
    def provenance(self) -> Provenance:
        return Provenance("hand-made", f"dust -> JO-CE neurons at {self.dust.rate_hz:g} Hz")

    def stimulus(self, ctx: StepContext) -> dict:
        return self.dust.stimulus(ctx.t, ctx.dt)

    def row(self) -> dict:
        return {}

    def reset(self) -> None:
        pass


@dataclass
class GroomReadout:
    """aDN1 grooming neurons -> groom strength (control.GroomingDecoder); grooming clears
    the dust. The foreleg motion itself is hand-made."""

    dust: object  # foraging.Dust
    name: str = "groom"

    @property
    def readout_ids(self) -> list:
        return list(self.dust.decoder.ids)

    @property
    def provenance(self) -> Provenance:
        return Provenance("brain", "aDN1 firing -> groom; foreleg motion hand-made")

    def read(self, rates, ctx: StepContext) -> dict:
        return {"groom": self.dust.update(rates, ctx.dt)}

    def row(self) -> dict:
        return {"dust": self.dust.level, "groom_strength": self.dust.strength}

    def reset(self) -> None:
        pass


@dataclass
class SteeringReadout:
    """DNa01+DNa02 left-minus-right rate -> turn (hand-made decoder).

    ``lean`` (hand-set, measured with the same smell on both antennae) is subtracted as
    ``lean * (left + right)``, so equal smell gives no turn. The difference is low-pass
    filtered over ``tau_s`` and turned into ``tanh(filtered / scale_hz)``.
    """

    steering_ids: dict
    scale_hz: float = 50.0
    tau_s: float = 0.1
    lean: float = 0.0
    filtered: float = 0.0
    steer_hz: list = field(default_factory=lambda: [0.0, 0.0])
    name: str = "steering"

    def __post_init__(self):
        if not all(math.isfinite(v) and v > 0 for v in (self.scale_hz,)) or not (
            math.isfinite(self.tau_s) and self.tau_s >= 0
        ):
            raise ValueError("Brain steering parameters must be finite and positive")
        for side in ("left", "right"):
            if not self.steering_ids.get(side):
                raise ValueError(f"Missing {side} input or steering neuron IDs")
        if not (math.isfinite(self.lean) and abs(self.lean) < 1):
            raise ValueError("lean must be finite and between -1 and 1")

    @property
    def readout_ids(self) -> list:
        return [*self.steering_ids["left"], *self.steering_ids["right"]]

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "hand-made",
            "turn = tanh(filtered DNa01+DNa02 left-minus-right rate / scale)"
            + (f" minus {self.lean:g} x their sum" if self.lean else ""),
        )

    def read(self, rates, ctx: StepContext) -> dict:
        self.steer_hz = [sum(rates[i] for i in self.steering_ids[s]) for s in ("left", "right")]
        difference = self.steer_hz[0] - self.steer_hz[1] - self.lean * sum(self.steer_hz)
        self.filtered += -math.expm1(-ctx.dt / self.tau_s) * (difference - self.filtered)
        return {"turn": math.tanh(self.filtered / self.scale_hz)}

    def row(self) -> dict:
        return {"steer_hz": self.steer_hz}

    def reset(self) -> None:
        self.filtered = 0.0


@dataclass
class FeedingMonitor:
    """Counts the feeding neurons' spikes (MN9 and partners); it does not act yet."""

    ids: list
    spikes: int = 0
    name: str = "feeding_monitor"

    @property
    def readout_ids(self) -> list:
        return list(self.ids)

    @property
    def provenance(self) -> Provenance:
        return Provenance("brain", "feeding motor neuron spikes recorded, not used")

    def read(self, rates, ctx: StepContext) -> dict:
        counts = ctx.extra.get("spike_counts", {})
        self.spikes = sum(counts.get(i, 0) for i in self.ids)
        return {}

    def row(self) -> dict:
        return {"feeding_spikes": self.spikes}

    def reset(self) -> None:
        pass
