"""The closed loop's parts (``pipeline.Sense`` and ``pipeline.Readout``), one class each.

Senses: smell (vinegar receptor neurons, optional resting firing), the hand-set
walking-state drive on the steering neurons, sight, mouth taste, foot taste (stand-in),
wind on the antennae, and dust on the antennae. Readouts: steering from DNa01/DNa02,
grooming from aDN1, and a record of the feeding neurons' spikes.

Parts are built from the configuration alone; ``attach(brain, body)`` finishes those that
need the brain or the body. Each part keeps the exact arithmetic it had inside
foraging.py before 2026-11-28, so runs are unchanged (scripts/loop_parity.py checks this).
"""

import math
from dataclasses import dataclass, field
from pathlib import Path

from .pipeline import Provenance, ReadoutContext, StepContext
from .senses import ExtraSenses, WindSense, ommatidium_bands

MEASURED_ORN_REST_HZ = 8.0  # mean spontaneous ORN rate, Wilson 2013 review (runs/al-depression)


@dataclass(frozen=True)
class RestingFiring:
    """Measured resting rate applied as a separate input to every cell of a type."""

    cell_type: str
    hz: float
    source: str
    ids: tuple
    name = "resting_firing"

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "measured",
            f"{self.cell_type} resting firing target {self.hz:g} Hz per cell; independent Poisson drive",
            self.source,
        )

    @classmethod
    def from_config(cls, entries, table):
        if not isinstance(entries, list):
            raise TypeError("resting_firing must be a list")
        if entries and table is None:
            raise ValueError("resting_firing requires the fast MaleCNS model")
        parts, seen = [], set()
        for entry in entries:
            if not isinstance(entry, dict) or set(entry) != {"type", "hz", "source"}:
                raise ValueError("resting_firing entries require type, hz and source")
            cell_type, hz, source = entry["type"], entry["hz"], entry["source"]
            if not isinstance(cell_type, str) or not cell_type.strip() or cell_type in seen:
                raise ValueError("resting_firing types must be nonempty and unique")
            if type(hz) not in (int, float) or not math.isfinite(hz) or hz < 0:
                raise ValueError("resting_firing hz must be finite and nonnegative")
            if not isinstance(source, str) or not source.strip():
                raise ValueError("resting_firing requires a source for each rate")
            ids = tuple(table.index[table.cell_type.eq(cell_type)])
            if not ids:
                raise ValueError(f"resting_firing type {cell_type!r} has no MaleCNS cells")
            seen.add(cell_type)
            if hz:
                parts.append(cls(cell_type, float(hz), source, ids))
        return parts

    def attach(self, brain, body) -> None:
        table = getattr(brain, "mirrored_orn_annotations", None)
        ids = self.ids
        if table is not None and self.cell_type.startswith("ORN_"):
            ids = tuple(table.index[table.cell_type.eq(self.cell_type)])
        brain.add_resting_firing(ids, self.hz)

    def stimulus(self, ctx: StepContext) -> dict:
        # The brain applies this stream separately from the merged sensory rates.
        return {}

    def row(self) -> dict:
        return {}

    def reset(self) -> None:
        pass


def turn_to_drive(turn: float, forward: float, max_reverse: float) -> tuple[float, float]:
    """Hand-made legs rule: the inner side slows and steps backward for sharp turns
    (FlyGym's controller reverses a side for a negative drive). ``turn`` > 0 turns left."""
    inner = forward * (1 - (1 + max_reverse) * abs(turn))
    if turn > 0:
        return (inner, forward)
    return (forward, inner)


def orn_resting_rates(dataset: Path, brain, hz: float) -> dict:
    """Every olfactory receptor neuron (ORN_* types) in the simulated brain at ``hz``."""
    if not math.isfinite(hz) or hz < 0:
        raise ValueError("orn_spontaneous_hz must be finite and nonnegative")
    if hz == 0:
        return {}
    from .brain import antennal_lobe

    table = getattr(brain, "mirrored_orn_annotations", None)
    if table is None:
        table = antennal_lobe.load_annotations(dataset)
    ids = table.index[table.cell_type.fillna("").str.startswith("ORN_")]
    simulated = set(brain.neuron_ids)
    return {i: hz for i in ids if i in simulated}


@dataclass
class SmellSense:
    """Odor intensity at each antenna -> that antenna's vinegar receptor neurons.

    Encoder (hand-made): ``rate_max_hz * clip(1 + log10(I) / 3, 0, 1)`` (log), or a Hill
    function ``rate_max_hz * I^n / (I^n + ec50^n)``. ``spontaneous``: resting rate of every
    olfactory receptor neuron by ID (filled on attach from ``spontaneous_hz``); the odor
    rate of the smelled neurons is added on top.
    """

    input_ids: dict
    rate_max_hz: float = 150.0
    encoder: str = "log"
    ec50: float = 0.05
    hill: float = 1.0
    spontaneous: dict = field(default_factory=dict)
    stimulus_hz: list = field(default_factory=lambda: [0.0, 0.0])
    spontaneous_hz: float = 0.0
    dataset: Path | None = None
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

    def attach(self, brain, body) -> None:
        if self.spontaneous_hz and not self.spontaneous:
            self.spontaneous = orn_resting_rates(self.dataset, brain, self.spontaneous_hz)

    @property
    def provenance(self) -> Provenance:
        what = "odor -> receptor rate: " + (
            "Hill function" if self.encoder == "hill" else "log compression"
        )
        source = ""
        if self.spontaneous:
            hz = next(iter(self.spontaneous.values()))
            if hz == MEASURED_ORN_REST_HZ:
                what += f"; every receptor neuron also fires {hz:g} Hz at rest (measured mean)"
                source = "Wilson 2013 review (runs/al-depression/PLAN.md)"
            else:
                what += f"; every receptor neuron also fires {hz:g} Hz at rest (hand-set)"
        return Provenance("hand-made", what, source)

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
    input weight onto these neurons is set once on attach."""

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

    def attach(self, brain, body) -> None:
        brain.set_drive_weight(self.ids, self.weight_mv, label="DN background drive")

    def stimulus(self, ctx: StepContext) -> dict:
        return dict.fromkeys(self.ids, self.rate_hz)

    def row(self) -> dict:
        return {}

    def reset(self) -> None:
        pass


@dataclass
class VisionSense:
    """Compound-eye brightness -> photoreceptors or lamina cells (senses.ExtraSenses).
    The encoder is built on attach, from the body's ommatidia layout."""

    manifest: dict
    vision_rate_max_hz: float = 50.0
    eye_map: dict | None = None
    lamina: dict | None = None
    lamina_rest_hz: float = 30.0
    lamina_gain: float = 1.0
    lamina_contrast_only: bool = False
    encoder: ExtraSenses | None = None
    name: str = "vision"
    needs_eyes = True
    lamina_temporal_types: tuple[str, ...] = ()

    def attach(self, brain, body) -> None:
        bands = ommatidium_bands(body.sim.retina.ommatidia_id_map, self.manifest["vision"]["bands"])
        self.encoder = ExtraSenses(
            self.manifest,
            ("smell", "vision"),
            bands,
            self.vision_rate_max_hz,
            eye_map=self.eye_map,
            lamina=self.lamina,
            lamina_rest_hz=self.lamina_rest_hz,
            lamina_gain=self.lamina_gain,
            lamina_contrast_only=self.lamina_contrast_only,
            lamina_temporal_types=self.lamina_temporal_types,
        )

    @property
    def provenance(self) -> Provenance:
        if self.lamina_temporal_types:
            return Provenance(
                "hand-made",
                "Mapped L1/L2 cells receive rectified local contrast filtered by measured flash "
                "responses, and L3 receives sustained contrast with a modeled 80 ms time constant",
                "Pang et al., Dryad 10.5061/dryad.ngf1vhj4c; Tuthill et al., Cell 2013, Figure 7F",
            )
        if self.lamina_contrast_only:
            return Provenance(
                "hand-made", "Mapped lamina cells respond to local dark contrast with no tonic drive",
                "https://doi.org/10.1038/s41586-025-08746-0",
            )
        what = (
            "sign-corrected: photoreceptors silent, L1-L3 rise as their lenses darken"
            if self.lamina is not None
            else "each photoreceptor at its own lens's brightness"
            if self.eye_map is not None
            else "eye band brightness to photoreceptors"
        )
        return Provenance("hand-made", what)

    def stimulus(self, ctx: StepContext) -> dict:
        return self.encoder.encode(ctx.body.ommatidia(), ctx.eating, dt_s=ctx.dt)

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
            "(eating itself is started by the behaviour chooser)",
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
        return Provenance("stand-in", "foot on food -> LgAG1-9 of that side")

    def stimulus(self, ctx: StepContext) -> dict:
        feet = ctx.extra.get("feet_on_food", [])
        sides = {"left" if f.startswith("l") else "right" for f in feet}
        return {i: self.rate_hz for side in sides for i in self.ids[side]}

    def row(self) -> dict:
        return {}

    def reset(self) -> None:
        pass


@dataclass
class LegSweetReceptors:
    """Local sugar contact stimulates that leg's MaleCNS LgLG4 and LgAG2 receptors."""

    ids: dict
    rate_hz: float
    name: str = "leg_sugar_receptors"
    rate_source: str | None = None

    def __post_init__(self):
        if not math.isfinite(self.rate_hz) or self.rate_hz < 0:
            raise ValueError("leg sugar receptor rate must be finite and nonnegative")

    @property
    def provenance(self) -> Provenance:
        source = "Tastekin et al. Cell 2026, doi:10.1016/j.cell.2026.08.016"
        what = f"sugar at each tarsus -> its LgLG4 and LgAG2 receptor groups at {self.rate_hz:g} Hz"
        if self.rate_source:
            source += " and " + self.rate_source
            what += ", based on one representative foreleg sensillum"
        else:
            what += ", using a modeled rate"
        return Provenance("measured", what, source)

    def stimulus(self, ctx: StepContext) -> dict:
        return {
            neuron: self.rate_hz for foot in ctx.extra["sweet_feet"] for neuron in self.ids[foot]
        }

    def row(self) -> dict:
        return {}

    def reset(self) -> None:
        pass


@dataclass
class WindOnAntennae:
    """Wind direction -> Johnston's organ zone C/E neurons (senses.WindSense)."""

    encoder: WindSense
    name: str = "wind"
    head_frame: bool = False

    @property
    def provenance(self) -> Provenance:
        reference = "head plane" if self.head_frame else "thorax heading"
        return Provenance(
            "hand-made",
            f"Wind relative to the {reference} drives zone C/E around a "
            f"{self.encoder.axis_deg:g} degree antennal axis. "
            "The cosine projection and full-scale receptor rate are model assumptions.",
            "Yorozu et al. 2009 (zone directions), Suver et al. 2019 (resting arista angle)",
        )

    def stimulus(self, ctx: StepContext) -> dict:
        if self.head_frame:
            bearing, magnitude = ctx.body.wind_in_head_plane(ctx.wind_from_rad)
            return self.encoder.stimulus_from_bearing(bearing, magnitude)
        return self.encoder.stimulus(ctx.wind_from_rad, ctx.obs.yaw_rad)

    def row(self) -> dict:
        return {"wind_sense_hz": dict(self.encoder.last_hz)}

    def reset(self) -> None:
        pass


@dataclass
class DustSense:
    """Dust on the antennae drives the grooming circuit's Johnston's organ neurons
    (foraging.Dust holds the level; the loop clears it while the fly grooms)."""

    dust: object  # foraging.Dust
    name: str = "dust"

    @property
    def provenance(self) -> Provenance:
        return Provenance("hand-made", f"dust -> JO-CE neurons at {self.dust.rate_hz:g} Hz")

    def stimulus(self, ctx: StepContext) -> dict:
        return self.dust.stimulus(ctx.t, ctx.dt)

    def row(self) -> dict:
        return {"dust": self.dust.level, "groom_strength": self.dust.strength}

    def reset(self) -> None:
        pass


@dataclass
class GroomReadout:
    """aDN1 grooming neurons -> groom strength (control.GroomingDecoder: hand-set
    threshold, scale and smoothing). The foreleg motion itself is hand-made."""

    decoder: object  # control.GroomingDecoder
    name: str = "groom"

    @property
    def readout_ids(self) -> list:
        return list(self.decoder.readout_ids)

    @property
    def provenance(self) -> Provenance:
        return Provenance("hand-made", "aDN1 firing above a hand-set threshold -> groom")

    def read(self, rates, ctx: ReadoutContext) -> dict:
        return {"groom": self.decoder.decode(rates, ctx.dt).groom_strength}

    def row(self) -> dict:
        return {}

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
        if not (math.isfinite(self.scale_hz) and self.scale_hz > 0) or not (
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

    def read(self, rates, ctx: ReadoutContext) -> dict:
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
    """Counts the feeding neurons' spikes (MN9 and partners); records only, does not act."""

    ids: list
    spikes: int = 0
    name: str = "feeding_monitor"

    @property
    def readout_ids(self) -> list:
        return list(self.ids)

    @property
    def provenance(self) -> Provenance:
        return Provenance("hand-made", "records feeding motor neuron spikes; does not act")

    def read(self, rates, ctx: ReadoutContext) -> dict:
        self.spikes = sum(ctx.spike_counts.get(i, 0) for i in self.ids)
        return {}

    def row(self) -> dict:
        return {"feeding_spikes": self.spikes}

    def reset(self) -> None:
        pass
