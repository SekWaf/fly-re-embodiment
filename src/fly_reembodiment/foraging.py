"""Food search toward static odor sources, steered by a hand-made rule or by the brain.

Each food patch has a static odor field; the two simulated antennae sample it.
``steering = "handmade"`` turns FlyGym's walking controller toward the stronger
side with a written rule and simulates no neurons: the engineering baseline.
``steering = "brain"`` drives identified vinegar-odor receptor neurons of each
antenna, runs the whole FlyWire v783 LIF brain, and steers from the left-minus-right
rate of the DNa01/DNa02 descending neurons. Its odor-to-spike encoder, spike-to-turn
decoder and forward walking drive are hand-designed. Nothing here is odor-plume
physics, measured receptor physiology or a claim about how real flies navigate.

``navigation = "wind"`` replaces the static field with a drifting puff plume carried by
wind from the first food toward the start, and turns with the published walking-fly
model of Alvarez-Salvado et al. 2018 (``plume.py``); ``navigation = "plume"`` uses the
same plume but steers with the usual steering source (hand-made rule or the brain).
In wind mode the brain, if on, still receives
smell, touch and taste and drives grooming and feeding, but does not steer.
"""

import json
import math
import pickle
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from .control import GroomingDecoder
from .interfaces import MotorCommand
from .plume import PuffPlume, WindNavigator
from .recording import RunRecorder, plot_trace, write_json
from .senses import (
    ExtraSenses,
    WindSense,
    jo_wind_ids,
    merge_rates,
    ommatidium_bands,
    validate_senses,
)

DEFAULT_DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
CHECKPOINT_VERSION = 1
FOOT_GROUND_MM = 0.15  # a foot this low stands on the ground (resting feet sit at 0.06-0.09)
# Settings that may differ between a saved run and its continuation.
CONTINUE_FREE = ("max_duration_s", "resume_from", "checkpoint_path", "video")


def _settings(config: dict) -> str:
    kept = {k: v for k, v in config.items() if k not in CONTINUE_FREE}
    return json.dumps(kept, sort_keys=True, default=str)


def save_checkpoint(path: Path, config: dict, state: dict) -> None:
    """Everything the food loop needs to continue exactly where it stopped (pickle;
    our own files only). Written to a temporary name first, then moved into place."""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("wb") as handle:
        pickle.dump(
            {"version": CHECKPOINT_VERSION, "settings": _settings(config), **state},
            handle,
            protocol=pickle.HIGHEST_PROTOCOL,
        )
    tmp.replace(path)


def load_checkpoint(path: Path, config: dict) -> dict:
    with Path(path).open("rb") as handle:
        state = pickle.load(handle)  # our own file, written by save_checkpoint above
    if state.get("version") != CHECKPOINT_VERSION:
        raise ValueError(f"{path}: checkpoint version {state.get('version')} is not supported")
    if state["settings"] != _settings(config):
        raise ValueError(f"{path}: the run's settings differ from the saved run's")
    return state


@dataclass(frozen=True)
class FoodPatch:
    x_mm: float
    y_mm: float
    radius_mm: float = 0.8


def odor_intensity(
    point_mm,
    food: FoodPatch,
    length_mm: float,
    cloud_radius_mm: float | None = None,
    cloud_edge_mm: float | None = None,
) -> float:
    """Static odor model: 1 at the food centre, falling as 1 / (1 + (d / length)^2).

    With ``cloud_radius_mm`` the odor is also confined to a cloud around the food that
    ends over about ``cloud_edge_mm`` (a logistic edge at that radius), like the yellow
    cloud drawn around the food in Eon Systems' demo video. Hand-made, not plume physics.
    """
    distance = math.dist(point_mm[:2], (food.x_mm, food.y_mm))
    value = 1.0 / (1.0 + (distance / length_mm) ** 2)
    if cloud_radius_mm is not None:
        edge = (distance - cloud_radius_mm) / cloud_edge_mm
        value *= 0.0 if edge > 50 else 1.0 / (1.0 + math.exp(edge))
    return value


@dataclass
class BilateralOdorSteering:
    """Turn toward the antenna that smells more. Hand-designed; not a recovered circuit.

    ``contrast`` is (left - right) / mean, so it is positive when the food is to the
    left. It is low-pass filtered over ``tau_s`` so the body's side-to-side sway at
    each step does not flip the steering. The side toward the food slows down, and
    steps backward for sharp turns (FlyGym's controller reverses a side's stepping
    for a negative drive).
    """

    gain: float = 40.0
    base_drive: float = 1.0
    max_reverse: float = 0.4
    tau_s: float = 0.08
    filtered: float = 0.0

    def __post_init__(self):
        values = (self.gain, self.base_drive, self.max_reverse, self.tau_s)
        if not all(math.isfinite(v) for v in values):
            raise ValueError("Steering parameters must be finite")
        if self.gain <= 0 or not 0 < self.base_drive <= 1.5 or not 0 <= self.max_reverse <= 1.5:
            raise ValueError("Steering parameters out of range")
        if self.tau_s <= 0:
            raise ValueError("tau_s must be positive")

    def reset(self):
        self.filtered = 0.0

    def drive(self, left: float, right: float, dt: float) -> tuple[tuple[float, float], float]:
        if not all(math.isfinite(v) and v >= 0 for v in (left, right)):
            raise ValueError("Odor intensities must be finite and nonnegative")
        if not math.isfinite(dt) or dt <= 0:
            raise ValueError("dt must be finite and positive")
        mean = (left + right) / 2
        contrast = (left - right) / mean if mean > 0 else 0.0
        self.filtered += -math.expm1(-dt / self.tau_s) * (contrast - self.filtered)
        turn = math.tanh(self.gain * self.filtered)
        inner = self.base_drive * (1 - (1 + self.max_reverse) * abs(turn))
        if turn > 0:
            return (inner, self.base_drive), contrast
        return (self.base_drive, inner), contrast


@dataclass
class BrainOdorSteering:
    """Whole-brain steering: antenna odor -> receptor-neuron drive -> brain -> DNa01/DNa02.

    Encoder (hand-made): each antenna's odor intensity I drives that antenna's
    receptor neurons at ``rate_max_hz * clip(1 + log10(I) / 3, 0, 1)``, a log
    compression spanning three decades. Decoder (hand-made): the low-pass filtered
    left-minus-right summed rate of the steering neurons sets the turn, with the
    ipsilateral sign reported for DNa02; it sees neural rates only, never the odor.
    ``lean`` (hand-set, measured with the same smell on both antennae) is subtracted as
    ``lean * (left + right)``, so equal smell gives no turn.
    The forward walking drive is the hand-set ``base_drive``. The brain keeps
    running while the fly eats.
    """

    brain: object
    input_ids: dict
    steering_ids: dict
    rate_max_hz: float = 150.0
    scale_hz: float = 50.0
    base_drive: float = 1.0
    max_reverse: float = 0.4
    tau_s: float = 0.1
    filtered: float = 0.0
    stimulus_hz: list = field(default_factory=lambda: [0.0, 0.0])
    steer_hz: list = field(default_factory=lambda: [0.0, 0.0])
    rates: dict = field(default_factory=dict)
    encoder: str = "log"
    ec50: float = 0.05
    hill: float = 1.0
    lean: float = 0.0
    dn_drive_hz: float = 0.0
    dn_drive_mv: float = 2.0
    # Resting firing of olfactory receptor neurons, by ID (measured mean 8 spikes/s, Wilson
    # 2013 review); the odor rate of the smelled ORNs is added on top.
    spontaneous: dict = field(default_factory=dict)
    steps_during_eating = True

    def __post_init__(self):
        values = (self.rate_max_hz, self.scale_hz, self.base_drive, self.max_reverse, self.tau_s)
        if not all(math.isfinite(v) and v > 0 for v in values[:3]) or not all(
            math.isfinite(v) and v >= 0 for v in values[3:]
        ):
            raise ValueError("Brain steering parameters must be finite and positive")
        for side in ("left", "right"):
            if not self.input_ids.get(side) or not self.steering_ids.get(side):
                raise ValueError(f"Missing {side} input or steering neuron IDs")
        if self.encoder not in ("log", "hill"):
            raise ValueError("encoder must be log or hill")
        if not all(math.isfinite(v) and v > 0 for v in (self.ec50, self.hill)):
            raise ValueError("ec50 and hill must be finite and positive")
        if not (math.isfinite(self.lean) and abs(self.lean) < 1):
            raise ValueError("lean must be finite and between -1 and 1")
        if not (math.isfinite(self.dn_drive_hz) and self.dn_drive_hz >= 0):
            raise ValueError("dn_drive_hz must be finite and nonnegative")
        if self.dn_drive_hz > 0:
            # Hand-set walking-state background for the steering neurons (the model has
            # no such input; real DNa02 is active whenever the fly walks).
            ids = [*self.steering_ids["left"], *self.steering_ids["right"]]
            self.brain.set_drive_weight(ids, self.dn_drive_mv, label="DN background drive")

    def encode(self, intensity: float) -> float:
        if not math.isfinite(intensity) or intensity < 0:
            raise ValueError("Odor intensity must be finite and nonnegative")
        if intensity == 0:
            return 0.0
        if self.encoder == "hill":
            x = intensity**self.hill
            return self.rate_max_hz * x / (x + self.ec50**self.hill)
        return self.rate_max_hz * min(1.0, max(0.0, 1 + math.log10(intensity) / 3))

    def reset(self):
        self.filtered = 0.0

    def drive(
        self, left: float, right: float, dt: float, extra: dict | None = None
    ) -> tuple[tuple[float, float], float]:
        """``extra``: further Poisson rates by root ID (other senses), added unchanged."""
        self.stimulus_hz = [self.encode(left), self.encode(right)]
        smell = set(self.input_ids["left"]) | set(self.input_ids["right"])
        if smell & (extra or {}).keys():
            raise ValueError("Extra sensory input overlaps the smell neurons")
        stimulus = dict(self.spontaneous)
        stimulus.update(extra or {})
        for side, rate in zip(("left", "right"), self.stimulus_hz, strict=True):
            for i in self.input_ids[side]:
                stimulus[i] = self.spontaneous.get(i, 0.0) + rate
        if self.dn_drive_hz > 0:
            for side in ("left", "right"):
                stimulus.update(dict.fromkeys(self.steering_ids[side], self.dn_drive_hz))
        self.rates = self.brain.step(dt, stimulus)
        self.steer_hz = [
            sum(self.rates[i] for i in self.steering_ids[s]) for s in ("left", "right")
        ]
        difference = self.steer_hz[0] - self.steer_hz[1] - self.lean * sum(self.steer_hz)
        self.filtered += -math.expm1(-dt / self.tau_s) * (difference - self.filtered)
        turn = math.tanh(self.filtered / self.scale_hz)
        inner = self.base_drive * (1 - (1 + self.max_reverse) * abs(turn))
        mean = (left + right) / 2
        contrast = (left - right) / mean if mean > 0 else 0.0  # reported only, not used
        if turn > 0:
            return (inner, self.base_drive), contrast
        return (self.base_drive, inner), contrast


def orn_spontaneous(config: dict, dataset: Path, brain) -> dict:
    """Every olfactory receptor neuron (ORN_* types) at ``orn_spontaneous_hz`` (0: none)."""
    hz = float(config.get("orn_spontaneous_hz", 0.0))
    if not math.isfinite(hz) or hz < 0:
        raise ValueError("orn_spontaneous_hz must be finite and nonnegative")
    if hz == 0:
        return {}
    from .brain import antennal_lobe

    table = antennal_lobe.load_annotations(dataset)
    ids = table.index[table.cell_type.fillna("").str.startswith("ORN_")]
    simulated = set(brain.neuron_ids)
    return {i: hz for i in ids if i in simulated}


def make_steering(config: dict, dataset: Path):
    """The steering source named by ``config["steering"]`` and, for the brain, its circuit."""
    kind = config.get("steering", "handmade")
    if kind == "handmade":
        steering = BilateralOdorSteering(
            config["steering_gain"],
            config["base_drive"],
            config["max_reverse"],
            config["contrast_tau_s"],
        )
        return steering, None
    if kind != "brain":
        raise ValueError("steering must be handmade or brain; no fallback exists")
    from .brain import FlyWireBrain

    circuit = json.loads(Path(config["circuit"]).read_text(encoding="utf-8"))
    readouts = list(circuit["readout_ids"])
    readouts += [i for i in config.get("groom_decoder_ids", []) if i not in readouts]
    if "taste" in config.get("senses", ("smell",)):
        senses = json.loads(Path(config["senses_manifest"]).read_text(encoding="utf-8"))
        readouts += [i for i in senses["feeding_ids"] if i not in readouts]
    if config.get("engine", "brian2") == "fast":
        from .brain.fast import FastBrain

        brain = FastBrain(dataset, readouts, seed=config["seed"])
    else:
        brain = FlyWireBrain(
            dataset,
            readouts,
            seed=config["seed"],
            codegen_target=config.get("codegen_target", "numpy"),
        )
    # Optional model variants (docs/FOOD_SEEKING.md); the brain is never reset here.
    if config.get("brain_balance", False):
        from .brain.symmetry import bilateral_balance_factors

        factors, _ = bilateral_balance_factors(dataset)
        brain.scale_all_weights(factors, label="bilateral type balance")
    if config.get("drop_one_sided", False):
        # Input groups present on one side only, which the balance cannot equalize
        # (docs/FOOD_SEEKING.md); a recorded model change, the data is not altered.
        from .brain.symmetry import one_sided_rows

        keep = np.where(one_sided_rows(dataset), 0.0, 1.0)
        brain.scale_all_weights(keep, label="one-sided connections removed")
    boost = float(config.get("ipsi_boost", 1.0))
    if not math.isfinite(boost) or boost <= 0:
        raise ValueError("ipsi_boost must be finite and positive")
    if boost != 1.0:
        from .brain.symmetry import ipsilateral_orn_pairs

        brain.scale_connections(ipsilateral_orn_pairs(dataset), boost, label="ORN ipsi boost")
    variant = config.get("antennal_lobe", "source")
    receptor_factor = float(config.get("receptor_factor", 1.0))
    feedback = float(config.get("al_feedback_scale", 1.0))
    if variant != "source" or receptor_factor != 1.0 or feedback != 1.0:
        from .brain import antennal_lobe

        table = antennal_lobe.load_annotations(dataset)
        rows = antennal_lobe.load_rows(dataset)
        factors, _ = antennal_lobe.variant_factors(rows, table, variant, receptor_factor, feedback)
        label = f"antennal lobe {variant}, receptor output x{receptor_factor:g}"
        if feedback != 1.0:
            label += f", remaining feedback x{feedback:g}"
        brain.scale_all_weights(factors, label=label)
    relay = float(config.get("relay_junction_scale", 1.0))
    if not math.isfinite(relay) or relay < 0:
        raise ValueError("relay_junction_scale must be finite and nonnegative")
    if relay != 1.0:
        # Diagnostic: weaken the two-antennae relay where the smell side is diluted
        # (docs/FOOD_SEEKING.md); a hand change to the brain, not a finding about it.
        from .brain.symmetry import type_pairs

        pairs = type_pairs(dataset, "M_l2PNl20", "SIP022")
        brain.scale_connections(pairs, relay, label="relay M_l2PNl20 -> SIP022")
    if config.get("clamp_receptors", False):
        # Receptor spikes start in the sense organ: brain input onto receptor neurons
        # (presynaptic inhibition) must not suppress them (docs/FOOD_SEEKING.md).
        from .brain import antennal_lobe

        table = antennal_lobe.load_annotations(dataset)
        ids = list(table.index[table.cell_type.fillna("").str.startswith("ORN_")])
        ids += [i for v in jo_wind_ids(table).values() for i in v]
        brain.clamp_inputs(ids, label="receptor spikes set by the stimulus")
    steering = BrainOdorSteering(
        brain,
        circuit["input_ids"],
        circuit["steering_ids"],
        config["rate_max_hz"],
        config["steer_scale_hz"],
        config["base_drive"],
        config["max_reverse"],
        config["steer_tau_s"],
        encoder=config.get("encoder", "log"),
        ec50=float(config.get("encoder_ec50", 0.05)),
        hill=float(config.get("encoder_hill", 1.0)),
        lean=float(config.get("steer_lean", 0.0)),
        dn_drive_hz=float(config.get("dn_drive_hz", 0.0)),
        dn_drive_mv=float(config.get("dn_drive_mv", 2.0)),
        spontaneous=orn_spontaneous(config, dataset, brain),
    )
    return steering, circuit


def validate_food_config(config: dict) -> list[FoodPatch]:
    foods = [FoodPatch(float(x), float(y)) for x, y in config["foods_mm"]]
    if not foods or not all(math.isfinite(v) for f in foods for v in (f.x_mm, f.y_mm)):
        raise ValueError("foods_mm must list at least one finite [x, y] position")
    keys = ["coupling_s", "max_duration_s", "odor_length_mm", "reach_mm", "eat_s"]
    if config.get("navigation", "odor") not in ("odor", "wind", "plume"):
        raise ValueError("navigation must be odor, wind or plume")
    if config.get("navigation") == "wind":
        keys += ["wind_base_drive"]
        samples = config["coupling_s"] / 0.02
        if abs(samples - round(samples)) > 1e-9 or round(samples) < 1:
            raise ValueError("wind navigation needs coupling_s in whole 20 ms samples")
    if config.get("steering", "handmade") == "brain":
        keys += ["rate_max_hz", "steer_scale_hz", "steer_tau_s"]
    else:
        keys += ["contrast_tau_s"]
    senses = validate_senses(config.get("senses", ("smell",)))
    if senses != ("smell",):
        if config.get("steering", "handmade") != "brain":
            raise ValueError("Vision and taste are brain inputs; they need steering = brain")
        keys += [k for k, sense in SENSE_RATE_KEYS.items() if sense in senses]
    cloud = [k for k in ("odor_cloud_radius_mm", "odor_cloud_edge_mm") if k in config]
    if len(cloud) == 1:
        raise ValueError("odor_cloud_radius_mm and odor_cloud_edge_mm go together")
    keys += cloud
    for key in keys:
        if not math.isfinite(config[key]) or config[key] <= 0:
            raise ValueError(f"{key} must be finite and positive")
    coupling = config["coupling_s"]
    if not math.isclose(round(coupling / 0.0001) * 0.0001, coupling, abs_tol=1e-10):
        raise ValueError("coupling_s must align with the 0.1 ms physics step")
    return foods


SENSE_RATE_KEYS = {"vision_rate_max_hz": "vision", "taste_rate_hz": "taste"}
PLUME_KEYS = (
    "wind_mm_s",
    "release_hz",
    "puff_radius_mm",
    "spread_mm2_s",
    "meander_mm_s",
    "meander_tau_s",
    "jitter_mm2_s",
    "max_downwind_mm",
)


def wind_to_rad(foods: list[FoodPatch]) -> float:
    """Direction the wind blows: from the first food toward the start (the origin), as
    in wind-tunnel tests where flies start downwind of the odor source."""
    first = foods[0]
    return math.atan2(-first.y_mm, -first.x_mm)


def make_plume(config: dict, food: FoodPatch, wind_to: float, index: int) -> PuffPlume:
    settings = {k: float(config[f"plume_{k}"]) for k in PLUME_KEYS if f"plume_{k}" in config}
    plume = PuffPlume(
        (food.x_mm, food.y_mm), wind_to, seed=config["seed"] * 100 + index, **settings
    )
    plume.warm_up(float(config.get("plume_warm_up_s", 1.5)), config["coupling_s"])
    return plume


@dataclass
class Dust:
    """Dust on the antennae, as in Eon Systems' demo; a hand-made sensory and motor loop.

    At each time in ``times_s`` dust lands (level 1). While dusty, the antennal
    mechanosensory neurons of the grooming circuit (Johnston's organ JON-CE,
    configs/circuits/grooming_ce_v783.json) fire at ``level * rate_hz`` (``encoding``
    "level") or at ``rate_hz`` until the dust is gone ("constant"). The brain's
    grooming descending neurons (aDN1) are read by the project's GroomingDecoder; while
    it reports grooming, the fly stops walking, moves its forelegs (the project's
    hand-designed foreleg motion, not recorded grooming) and the level falls by
    ``strength * dt / clear_s``.
    """

    input_ids: list
    decoder: GroomingDecoder
    times_s: list
    rate_hz: float = 200.0
    clear_s: float = 0.4
    level: float = 0.0
    strength: float = 0.0
    encoding: str = "level"

    def __post_init__(self):
        if self.encoding not in ("level", "constant"):
            raise ValueError("dust encoding must be level or constant")

    def stimulus(self, t: float, dt: float) -> dict:
        if any(t - dt < when <= t + 1e-9 for when in self.times_s):
            self.level = 1.0
        if not self.level:
            return {}
        rate = self.rate_hz if self.encoding == "constant" else self.level * self.rate_hz
        return dict.fromkeys(self.input_ids, rate)

    def update(self, rates: dict, dt: float) -> float:
        self.strength = self.decoder.decode(rates, dt).groom_strength
        if self.strength > 0:
            self.level = max(0.0, self.level - self.strength * dt / self.clear_s)
        return self.strength


def make_wind_sense(config: dict, dataset: Path) -> WindSense | None:
    rate = float(config.get("wind_sense_hz", 0.0))
    if rate <= 0:
        return None
    from .brain import antennal_lobe

    return WindSense(jo_wind_ids(antennal_lobe.load_annotations(dataset)), rate)


def make_dust(config: dict) -> Dust | None:
    if not config.get("dust_times_s"):
        return None
    circuit = json.loads(Path(config["groom_circuit"]).read_text(encoding="utf-8"))
    decoder = GroomingDecoder(
        config["groom_decoder_ids"],
        config.get("groom_threshold_hz", 5.0),
        config.get("groom_scale_hz", 20.0),
        config.get("groom_tau_s", 0.05),
    )
    return Dust(
        list(circuit["input_ids"]),
        decoder,
        [float(t) for t in config["dust_times_s"]],
        float(config.get("groom_rate_hz", 200.0)),
        float(config.get("dust_clear_s", 0.4)),
        encoding=config.get("dust_encoding", "level"),
    )


def make_extra_senses(config: dict, body) -> ExtraSenses | None:
    senses = validate_senses(config.get("senses", ("smell",)))
    if senses == ("smell",):
        return None
    manifest = json.loads(Path(config["senses_manifest"]).read_text(encoding="utf-8"))
    bands = None
    if "vision" in senses:
        bands = ommatidium_bands(body.sim.retina.ommatidia_id_map, manifest["vision"]["bands"])
    eye_map = lamina = None
    if "vision" in senses and config.get("eye_map"):
        maps = json.loads(Path(config["eye_map"]).read_text(encoding="utf-8"))
        eye_map = maps["photoreceptor_to_ommatidium"]
        if config.get("eye_encoder") == "lamina":  # sign-corrected; see senses.py
            lamina = maps["lamina_to_ommatidia"]
    return ExtraSenses(
        manifest,
        senses,
        bands,
        config.get("vision_rate_max_hz", 50.0),
        config.get("taste_rate_hz", 100.0),
        eye_map=eye_map,
        lamina=lamina,
        lamina_rest_hz=config.get("lamina_rest_hz", 30.0),
        lamina_gain=config.get("lamina_gain", 1.0),
    )


def run_food_seeking(config: dict, output: Path, dataset: Path = DEFAULT_DATASET):
    """Walk to each food patch in turn; the next patch appears once one is eaten."""
    from .physics import FlyGymBody

    foods = validate_food_config(config)
    brain_mode = config.get("steering", "handmade") == "brain"
    wind_mode = config.get("navigation", "odor") == "wind"
    plume_mode = config.get("navigation", "odor") in ("wind", "plume")
    if brain_mode:
        labels = {
            "mode": "food_brain_steering",
            "biological_connectivity": True,
            "neural_computation": True,
            "neural_scope": "full_brain",
            "steering_rule": "hand-designed decoder: filtered left-minus-right DNa01+DNa02 rate"
            + (
                f" minus {config['steer_lean']:g} x their sum (measured lean)"
                if config.get("steer_lean")
                else ""
            )
            + (
                f"; DNa01/DNa02 background drive {config['dn_drive_hz']:g} Hz x "
                f"{config.get('dn_drive_mv', 2.0):g} mV (hand-set walking-state stand-in)"
                if config.get("dn_drive_hz")
                else ""
            ),
            "sensory_encoding": "hand-designed odor intensity to Poisson drive: "
            + ("Hill function" if config.get("encoder") == "hill" else "log compression"),
            "forward_drive": "hand-set base_drive; oDN1/P9 readouts recorded, not used",
            "senses": list(validate_senses(config.get("senses", ("smell",)))),
            "vision_encoding": (
                "hand-designed, sign-corrected: photoreceptors silent; each L1-L3 at "
                "lamina_rest_hz x (1 + lamina_gain x darkness of its own lenses vs the eye mean)"
                if config.get("eye_encoder") == "lamina"
                else "hand-designed: each photoreceptor at vision_rate_max_hz x its own "
                "lens's brightness"
                if config.get("eye_map")
                else "hand-designed: eye band brightness x vision_rate_max_hz"
            ),
            "taste_encoding": "hand-designed: sugar+water GRNs at taste_rate_hz while eating",
            "dataset_path": str(dataset),
        }
    else:
        labels = {
            "mode": "food_handmade_steering",
            "biological_connectivity": False,
            "neural_computation": False,
            "steering_rule": "hand-designed bilateral odor contrast; not a recovered circuit",
        }
    if wind_mode:
        labels |= {
            "steering_rule": "Alvarez-Salvado et al. 2018 walking model (authors code and "
            "fitted parameters) on the mean odor of both antennae; hand-made heading-to-drive "
            "rule" + ("; the brain receives the senses but does not steer" if brain_mode else ""),
            "forward_drive": "model ground speed / 6 mm/s x wind_base_drive",
        }
    config = dict(
        config,
        **labels,
        odor_model=(
            "puff plume carried by wind from the first food toward the start (hand-set "
            "parameters, Farrell/PomPy-style); only the current food releases odor"
            if plume_mode
            else "static 1/(1+(d/L)^2) field per food patch; no plume physics"
            + (
                "; confined to a cloud with a logistic edge (odor_cloud_radius_mm, "
                "odor_cloud_edge_mm)"
                if "odor_cloud_radius_mm" in config
                else ""
            )
        ),
        timing="sense at t; steering command applies to body [t+dt,t+2dt)",
    )
    dt = config["coupling_s"]
    recorder = RunRecorder(output, config)
    rows, found = [], []
    start = time.perf_counter()
    try:
        steering, circuit = make_steering(config, dataset)
        if circuit is not None:
            write_json(output / "circuit.json", circuit)
        senses = validate_senses(config.get("senses", ("smell",)))
        marks = [(f.x_mm, f.y_mm, f.radius_mm) for f in foods] if "vision" in senses else None
        with FlyGymBody(
            seed=config["seed"],
            render=config["video"],
            vision="vision" in senses,
            food_marks=marks,
        ) as body:
            extra_senses = make_extra_senses(config, body)
            dust = make_dust(config) if brain_mode else None
            wind_sense = make_wind_sense(config, dataset) if brain_mode and plume_mode else None
            groom_pending = 0.0
            feeding_ids = (
                json.loads(Path(config["senses_manifest"]).read_text(encoding="utf-8"))[
                    "feeding_ids"
                ]
                if "taste" in senses
                else []
            )
            wind_to = wind_to_rad(foods)
            leg_taste = (
                json.loads(Path(config["leg_taste"]).read_text(encoding="utf-8"))
                if config.get("leg_taste") and brain_mode
                else None
            )
            plume = make_plume(config, foods[0], wind_to, 0) if plume_mode else None
            navigator = (
                WindNavigator(
                    plume.upwind_rad,
                    seed=config["seed"] + 1000,
                    base_drive=float(config["wind_base_drive"]),
                    max_reverse=config["max_reverse"],
                )
                if wind_mode
                else None
            )
            setup_s = time.perf_counter() - start
            initial = body.observe()
            target, eating_until, pending = 0, None, (0.0, 0.0)
            first, prior_loop_wall_s = 0, 0.0
            if config.get("resume_from"):
                # Continue a saved run exactly: same settings, every changing state restored.
                import mujoco

                saved = load_checkpoint(config["resume_from"], config)
                first, rows, found = saved["next_index"], saved["rows"], saved["found"]
                for row in rows:
                    recorder.append(row)
                target, eating_until = saved["target"], saved["eating_until"]
                pending, groom_pending = saved["pending"], saved["groom_pending"]
                initial, prior_loop_wall_s = saved["initial"], saved["loop_wall_s"]
                plume, navigator = saved["plume"], saved["navigator"]
                dust, wind_sense, extra_senses = (
                    saved["dust"],
                    saved["wind_sense"],
                    saved["extra_senses"],
                )
                vars(steering).update(saved["steering"])
                if brain_mode:
                    steering.brain.set_state(saved["brain"])
                mujoco.mj_copyData(body.sim.mj_data, body.sim.mj_model, saved["mj_data"])
                body._steps, body.sim._curr_step = saved["body_steps"], saved["sim_step"]
                body.controller = saved["controller"]
            loop_start = time.perf_counter()
            for idx in range(first, round(config["max_duration_s"] / dt)):
                t = idx * dt
                if marks:
                    body.show_food(target)
                obs = body.observe()
                food = foods[target]
                if plume is not None:
                    left = plume.concentration(obs.antenna_left_mm)
                    right = plume.concentration(obs.antenna_right_mm)
                    if config.get("same_odor_both_antennae"):  # control: no side information
                        left = right = (left + right) / 2
                    if config.get("swap_antennae"):  # control: the smell side reversed
                        left, right = right, left
                else:
                    cloud = (config.get("odor_cloud_radius_mm"), config.get("odor_cloud_edge_mm"))
                    left = odor_intensity(
                        obs.antenna_left_mm, food, config["odor_length_mm"], *cloud
                    )
                    right = odor_intensity(
                        obs.antenna_right_mm, food, config["odor_length_mm"], *cloud
                    )
                head = np.mean([obs.antenna_left_mm, obs.antenna_right_mm], axis=0)
                distance = math.dist(head[:2], (food.x_mm, food.y_mm))
                feet_on = []
                if leg_taste is not None:
                    # Feet standing inside the food patch (the fly tastes with its feet).
                    from .physics import FEET

                    feet = body.feet_mm()
                    inside = np.hypot(feet[:, 0] - food.x_mm, feet[:, 1] - food.y_mm)
                    on = (inside <= food.radius_mm) & (feet[:, 2] <= FOOT_GROUND_MM)
                    feet_on = [FEET[i] for i in np.flatnonzero(on)]
                by_foot = bool(feet_on) and distance > config["reach_mm"]
                if eating_until is None and (distance <= config["reach_mm"] or feet_on):
                    # Foot contact starting the meal is a stand-in: in the fly, leg sugar
                    # neurons stop walking and start feeding through the nerve cord, which
                    # the brain-only data lacks (runs/leg-taste-screen: LgAG -> MN9 = 0 Hz).
                    eating_until = t + config["eat_s"]
                    found.append(
                        {
                            "food": target,
                            "time_s": t,
                            "distance_mm": distance,
                            "by": "foot" if by_foot else "head",
                            "feet_on_food": feet_on,
                        }
                    )
                eating = eating_until is not None
                extra = None
                if extra_senses is not None:
                    eyes = body.ommatidia() if extra_senses.vision else None
                    extra = extra_senses.encode(eyes, eating)
                if wind_sense is not None:  # the antennae feel the wind (Johnston's organ)
                    extra = merge_rates(
                        extra or {}, wind_sense.stimulus(plume.wind_from_rad, obs.yaw_rad)
                    )
                if dust is not None:
                    extra = merge_rates(extra or {}, dust.stimulus(t, dt)) or None
                if leg_taste is not None and feet_on:
                    sides = {"left" if f.startswith("l") else "right" for f in feet_on}
                    rate = float(config.get("taste_rate_hz", 100.0))
                    leg = {i: rate for side in sides for i in leg_taste["ids"][side]}
                    extra = merge_rates(extra or {}, leg)
                if eating:
                    if getattr(steering, "steps_during_eating", False):
                        # keep the brain's clock running
                        steering.drive(left, right, dt, **({"extra": extra} if extra else {}))
                    decided, contrast = (0.0, 0.0), 0.0
                elif navigator is not None:
                    if brain_mode:  # the brain senses but does not steer
                        steering.drive(left, right, dt, **({"extra": extra} if extra else {}))
                    decided, _ = navigator.drive((left + right) / 2, obs.yaw_rad, dt)
                    mean = (left + right) / 2
                    contrast = (left - right) / mean if mean > 0 else 0.0
                else:
                    decided, contrast = steering.drive(
                        left, right, dt, **({"extra": extra} if extra else {})
                    )
                if groom_pending > 0 and not eating:
                    body.advance_command(
                        dt, MotorCommand(behavior="groom", groom_strength=groom_pending)
                    )
                else:
                    body.advance(dt, pending)
                grooming = groom_pending > 0 and not eating
                if dust is not None:
                    groom_pending = dust.update(steering.rates, dt)
                row = {
                    **asdict(body.observe()),
                    "input_time_s": t,
                    "food_index": target,
                    "food_mm": [food.x_mm, food.y_mm],
                    "distance_to_food_mm": distance,
                    "odor": [left, right],
                    "odor_contrast": contrast,
                    "filtered_contrast": steering.filtered,
                    "eating": eating,
                    "drive": list(pending),
                    "decided_drive": list(decided),
                    "touch": [0.0, 0.0],
                    "rates_hz": steering.rates if brain_mode else {},
                    "spike_counts": steering.brain.last_spike_counts if brain_mode else {},
                    "stimulus_rate_hz": steering.stimulus_hz if brain_mode else [0.0, 0.0],
                    "steer_hz": steering.steer_hz if brain_mode else [0.0, 0.0],
                    "behavior": "eat" if eating else "groom" if grooming else "seek",
                    "feet_on_food": feet_on,
                    "dust": dust.level if dust is not None else 0.0,
                    "groom_strength": dust.strength if dust is not None else 0.0,
                }
                if plume is not None:
                    row |= {"wind_to_rad": wind_to, "puffs": np.round(plume.puffs, 3).tolist()}
                if wind_sense is not None:
                    row["wind_sense_hz"] = dict(wind_sense.last_hz)
                if navigator is not None:
                    row |= {
                        "model_on": navigator.on,
                        "model_off": navigator.off,
                        "model_speed_mm_s": navigator.speed_mm_s,
                        "model_turned": navigator.turned,
                    }
                if extra_senses is not None:
                    row["eye_light"] = extra_senses.eye_light
                    row["taste_on"] = extra_senses.taste_on
                    row["feeding_spikes"] = sum(
                        steering.brain.last_spike_counts.get(i, 0) for i in feeding_ids
                    )
                recorder.append(row)
                rows.append(row)
                pending = decided
                if eating and t + dt >= eating_until - 1e-9:
                    target, eating_until = target + 1, None
                    steering.reset()
                    if target == len(foods):
                        break
                    if plume is not None:
                        plume = make_plume(config, foods[target], wind_to, target)
                        if navigator is not None:
                            navigator.reset()
                if plume is not None:
                    plume.step(dt)
            loop_wall_s = prior_loop_wall_s + time.perf_counter() - loop_start
            if config.get("checkpoint_path"):
                save_checkpoint(
                    config["checkpoint_path"],
                    config,
                    {
                        "next_index": len(rows),
                        "rows": rows,
                        "found": found,
                        "target": target,
                        "eating_until": eating_until,
                        "pending": pending,
                        "groom_pending": groom_pending,
                        "initial": initial,
                        "loop_wall_s": loop_wall_s,
                        "plume": plume,
                        "navigator": navigator,
                        "dust": dust,
                        "wind_sense": wind_sense,
                        "extra_senses": extra_senses,
                        "steering": {k: v for k, v in vars(steering).items() if k != "brain"},
                        "brain": steering.brain.get_state() if brain_mode else None,
                        "mj_data": body.sim.mj_data,
                        "body_steps": body._steps,
                        "sim_step": body.sim._curr_step,
                        "controller": body.controller,
                    },
                )
            if config["video"]:
                label = "food search - brain steers" if brain_mode else "food search - no brain"
                body.save_video(output / "body.mp4", rows=rows, label=label)
            final = body.observe()
        xy = np.array([initial.position_mm[:2]] + [r["position_mm"][:2] for r in rows])
        simulated = len(rows) * dt
        metrics = {
            "simulated_s": simulated,
            "setup_wall_s": setup_s,
            "loop_wall_s": loop_wall_s,
            "real_time_factor": simulated / loop_wall_s,
            "foods": len(foods),
            "foods_found": len(found),
            "found_events": found,
            "path_length_mm": float(np.sum(np.linalg.norm(np.diff(xy, axis=0), axis=1))),
            "displacement_mm": (np.asarray(final.position_mm) - initial.position_mm).tolist(),
            "upright_fraction": float(np.mean([r["upright_cosine"] > 0.5 for r in rows])),
            "yaw_change_rad": float(
                np.unwrap([initial.yaw_rad] + [r["yaw_rad"] for r in rows])[-1] - initial.yaw_rad
            ),
            "neural_computation": brain_mode,
            "success_definition": "head within reach_mm of every food patch before max_duration_s",
            "all_found": len(found) == len(foods),
        }
        if feeding_ids:
            metrics["feeding_spikes"] = {
                state: sum(r["feeding_spikes"] for r in rows if r["eating"] == on)
                for state, on in (("while_eating", True), ("otherwise", False))
            }
        if brain_mode:
            metrics["steering_spikes"] = {
                side: sum(r["spike_counts"].get(i, 0) for r in rows for i in ids)
                for side, ids in circuit["steering_ids"].items()
            }
        title = (
            "Food search - whole brain steers (hand-made encoder/decoder)"
            if brain_mode
            else "Food search - hand-made odor steering, no brain"
        )
        plot_trace(output / "diagnostics.png", rows, title)
        recorder.finish(metrics, brain=steering.brain.metadata if brain_mode else None)
        return metrics
    finally:
        recorder.close()
