"""Food search toward odor sources, steered by a hand-made rule, a wind model or the brain.

Each food patch has an odor field (static, or a drifting puff plume with ``navigation``
"plume"/"wind"); the two simulated antennae sample it.
``steering = "handmade"`` turns FlyGym's walking controller toward the stronger
side with a written rule and simulates no neurons: the engineering baseline.
``steering = "brain"`` runs the whole FlyWire v783 brain in a closed loop built from
parts (``parts.py``, contracts in ``pipeline.py``): senses turn what the body senses
into identified-neuron input, readouts turn firing into turn and groom signals, and
one behaviour chooser here combines them. Every part states whether it is the brain,
measured, hand-made or a stand-in; the run's manifest lists them (``parts``).

``navigation = "wind"`` turns with the published walking-fly model of
Alvarez-Salvado et al. 2018 (``plume.py``) instead; the brain, if on, still receives
the senses and drives grooming and feeding, but does not steer.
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
from .leg_feedback import LegMechanosensation, LegSpikeMonitor
from .leg_senses import WINDOW_MS, bind_cells
from .motor import DNA01_GAIN, DNA02_GAIN, validate_forward_curve, validate_stationary_yaw_curve
from .parts import (
    DustSense,
    FeedingMonitor,
    GroomReadout,
    LegTasteSense,
    MouthTasteSense,
    RestingFiring,
    SmellSense,
    SteeringReadout,
    VisionSense,
    WalkingStateDrive,
    WindOnAntennae,
    orn_resting_rates,
    turn_to_drive,
)
from .pharynx import (
    MIN_VERIFIED_SWALLOW,
    PHARYNGEAL_STRETCH_TYPES,
    CibarialPump,
    PharyngealMotorReadout,
    PharyngealStretchSense,
    inlet_contacts_liquid,
)
from .pipeline import (
    Provenance,
    ReadoutContext,
    StepContext,
    attach,
    check_readouts,
    close,
    collect_signals,
    ledger,
    merge_stimuli,
)
from .plume import PuffPlume, WindNavigator, WindTunnel
from .recording import RunRecorder, plot_trace, write_json
from .senses import MEASURED_WIND_AXIS_DEG, WindSense, jo_wind_ids, validate_senses

DEFAULT_DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
CHECKPOINT_VERSION = 2  # 2026-11-28: parts-based loop; version 1 runs continue on commit 13c9c6c
FOOT_GROUND_MM = 0.15  # a foot this low stands on the ground (resting feet sit at 0.06-0.09)
# Settings that may differ between a saved run and its continuation.
CONTINUE_FREE = ("max_duration_s", "resume_from", "checkpoint_path", "video")
STEERING_TIMING = "sense at t; steering command applies to body [t+dt,t+2dt)"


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
        raise ValueError(
            f"{path}: checkpoint version {state.get('version')} is not supported "
            "(runs saved before 2026-11-28 continue on commit 13c9c6c)"
        )
    legacy = config.copy()
    if legacy.pop("native_motor_timing", None) == "next_window":
        legacy["timing"] = STEERING_TIMING
    if state["settings"] not in (_settings(config), _settings(legacy)):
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


def odor_contrast(left: float, right: float) -> float:
    mean = (left + right) / 2
    return (left - right) / mean if mean > 0 else 0.0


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

    provenance = Provenance("hand-made", "turn toward the antenna that smells more (no brain)")
    name = "handmade_steering"

    def reset(self):
        self.filtered = 0.0

    def drive(self, left: float, right: float, dt: float) -> tuple[tuple[float, float], float]:
        if not all(math.isfinite(v) and v >= 0 for v in (left, right)):
            raise ValueError("Odor intensities must be finite and nonnegative")
        if not math.isfinite(dt) or dt <= 0:
            raise ValueError("dt must be finite and positive")
        contrast = odor_contrast(left, right)
        self.filtered += -math.expm1(-dt / self.tau_s) * (contrast - self.filtered)
        turn = math.tanh(self.gain * self.filtered)
        return turn_to_drive(turn, self.base_drive, self.max_reverse), contrast


@dataclass
class BrainOdorSteering:
    """Smell -> brain -> DNa01/DNa02 steering, as one object for open-loop scripts and tests.

    Built from the same parts the closed loop uses (``SmellSense``, ``WalkingStateDrive``,
    ``SteeringReadout``); see those for the hand-made encoder and decoder. ``drive``
    steps the brain once with smell plus ``extra`` rates and returns the wheel drives.
    """

    brain: object
    input_ids: dict
    steering_ids: dict
    rate_max_hz: float = 150.0
    scale_hz: float = 50.0
    base_drive: float = 1.0
    max_reverse: float = 0.4
    tau_s: float = 0.1
    encoder: str = "log"
    ec50: float = 0.05
    hill: float = 1.0
    lean: float = 0.0
    dn_drive_hz: float = 0.0
    dn_drive_mv: float = 2.0
    spontaneous: dict = field(default_factory=dict)
    steps_during_eating = True

    def __post_init__(self):
        values = (self.rate_max_hz, self.scale_hz, self.base_drive, self.max_reverse, self.tau_s)
        if not all(math.isfinite(v) and v > 0 for v in values[:3]) or not all(
            math.isfinite(v) and v >= 0 for v in values[3:]
        ):
            raise ValueError("Brain steering parameters must be finite and positive")
        self.smell = SmellSense(
            self.input_ids, self.rate_max_hz, self.encoder, self.ec50, self.hill, self.spontaneous
        )
        self.readout = SteeringReadout(self.steering_ids, self.scale_hz, self.tau_s, self.lean)
        self.walking = None
        if not (math.isfinite(self.dn_drive_hz) and self.dn_drive_hz >= 0):
            raise ValueError("dn_drive_hz must be finite and nonnegative")
        if self.dn_drive_hz > 0:
            self.walking = WalkingStateDrive(
                self.readout.readout_ids, self.dn_drive_hz, self.dn_drive_mv
            )
            self.walking.attach(self.brain, None)
        self.rates = {}

    @property
    def filtered(self) -> float:
        return self.readout.filtered

    @property
    def stimulus_hz(self) -> list:
        return self.smell.stimulus_hz

    @property
    def steer_hz(self) -> list:
        return self.readout.steer_hz

    def encode(self, intensity: float) -> float:
        return self.smell.encode(intensity)

    def reset(self):
        self.readout.reset()

    def drive(
        self, left: float, right: float, dt: float, extra: dict | None = None
    ) -> tuple[tuple[float, float], float]:
        """``extra``: further Poisson rates by root ID (other senses), added unchanged."""
        ctx = StepContext(0.0, dt, None, None, None, (left, right))
        parts = [("smell", self.smell.stimulus(ctx)), ("extra", extra or {})]
        if self.walking is not None:
            parts.append(("walking", self.walking.stimulus(ctx)))
        self.rates = self.brain.step(dt, merge_stimuli(parts, exclusive=("smell",)))
        turn = self.readout.read(self.rates, ReadoutContext(0.0, dt, False, {}))["turn"]
        return turn_to_drive(turn, self.base_drive, self.max_reverse), odor_contrast(left, right)


def orn_spontaneous(config: dict, dataset: Path, brain) -> dict:
    """Every olfactory receptor neuron (ORN_* types) at ``orn_spontaneous_hz`` (0: none)."""
    return orn_resting_rates(dataset, brain, float(config.get("orn_spontaneous_hz", 0.0)))


def _configure_orn_depression(brain, annotations, depression):
    simulated = set(brain.neuron_ids)
    receptors = annotations.index[annotations.cell_type.str.startswith("ORN_", na=False)]
    brain.set_depression(
        [cell for cell in receptors if cell in simulated],
        float(depression[0]),
        float(depression[1]),
        label="ORN output depression",
    )


def make_brain(config: dict, dataset: Path, extra_readouts=()):
    """The whole brain with the model variants ``config`` asks for, and its circuit
    manifest. Readouts: the circuit's, grooming's, feeding's (with taste) and ``extra``."""
    from .brain import FlyWireBrain

    depression = config.get("orn_depression")
    if config.get("connectome") == "malecns-v1.0":
        from .brain import malecns

        table = malecns.annotations(dataset)
        circuit = malecns.circuit(table)
        readouts = list(dict.fromkeys([*circuit["readout_ids"], *extra_readouts]))
        brain = malecns.model(
            dataset,
            table,
            readouts,
            seed=config["seed"],
            antennal_lobe_variant=config.get("antennal_lobe", "source"),
            receptor_factor=float(config.get("receptor_factor", 1.0)),
            al_feedback_scale=float(config.get("al_feedback_scale", 1.0)),
            al_gap_total=float(config.get("al_gap_total", 0.0)),
            # owner 2026-12-04 (D-FLY-1 A): under-traced mouth motor cells get their twin mirrored
            mirror_repair=bool(config.get("malecns_mirror_repair", True)),
            # owner 2026-12-06: the right CB0683, missing from MaleCNS, is mirrored from the left
            mirror_missing=bool(config.get("malecns_mirror_missing", True)),
            mirror_extra=tuple(config.get("malecns_mirror_extra", ())),
            # [PROPOSED] D-FLY-6 unanswered: mirrored left-antenna wind cells on the right; off by default
            mirror_antenna_wind=bool(config.get("malecns_mirror_antenna_wind", False)),
            # Owner D-FLY-11 A, 2026-12-10: mirror surplus right ORNs onto the left.
            mirror_left_orns=bool(config.get("malecns_mirror_left_orns", False)),
            # Diagnostic only (docs/tracks/lean-trace-PLAN.md); off by default.
            mirror_all_orns=config.get("malecns_mirror_all_orns"),
        )
        table = getattr(brain, "mirrored_orn_annotations", table)
        if depression:
            _configure_orn_depression(brain, table, depression)
        if config.get("taste_hunger_hours") is not None:  # measured (hunger.py)
            from .hunger import apply_taste_hunger

            apply_taste_hunger(brain, table, float(config["taste_hunger_hours"]))
        if config.get("hunger_hours") is not None:  # measured smell gains (hunger.py)
            from .hunger import apply_smell_hunger_malecns

            apply_smell_hunger_malecns(brain, table, float(config["hunger_hours"]))
        return brain, circuit

    circuit = json.loads(Path(config["circuit"]).read_text(encoding="utf-8"))
    readouts = list(circuit["readout_ids"])
    readouts += [i for i in config.get("groom_decoder_ids", []) if i not in readouts]
    if "taste" in config.get("senses", ("smell",)):
        senses = json.loads(Path(config["senses_manifest"]).read_text(encoding="utf-8"))
        readouts += [i for i in senses["feeding_ids"] if i not in readouts]
    readouts += [i for i in extra_readouts if i not in readouts]
    if config.get("engine", "brian2") == "fast":
        from .brain.fast import FastBrain

        brain = FastBrain(
            dataset,
            readouts,
            seed=config["seed"],
            # control: scrambled connectome (step 3 named it shuffled_seed, step 4 brain_shuffle_seed)
            shuffled_seed=config.get("shuffled_seed", config.get("brain_shuffle_seed")),
        )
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
    gap = float(config.get("al_gap_total", 0.0))
    if not math.isfinite(gap) or gap < 0:
        raise ValueError("al_gap_total must be finite and nonnegative")
    if gap > 0:
        # Electrical coupling of excitatory local neurons to relay neurons (measured to be
        # electrical, Yaksi & Wilson 2010). The pattern is the connectome's eLN-PN contacts
        # (synapse counts as relative sizes); each neuron's total coupling is ``gap`` leak
        # conductances at most (the value is hand-set).
        if config.get("engine", "brian2") != "fast":
            raise ValueError("al_gap_total needs engine = 'fast'")
        from .brain import antennal_lobe

        table = antennal_lobe.load_annotations(dataset)
        rows = antennal_lobe.load_rows(dataset)
        pairs, strengths = antennal_lobe.gap_junction_strengths(rows, table, gap)
        brain.add_gap_junctions(pairs, strengths, label=f"eLN-PN gap junctions, total {gap:g}")
    if depression:
        # Measured receptor-to-relay short-term depression (Kazama & Wilson 2009).
        if config.get("engine", "brian2") != "fast":
            raise ValueError("orn_depression needs engine = 'fast'")
        from .brain import antennal_lobe

        _configure_orn_depression(brain, antennal_lobe.load_annotations(dataset), depression)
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
    if config.get("hunger_hours") is not None:  # measured starvation gains (hunger.py)
        from .hunger import apply_hunger

        apply_hunger(brain, dataset, float(config["hunger_hours"]))
    return brain, circuit


def make_steering(config: dict, dataset: Path):
    """The steering source named by ``config["steering"]`` and, for the brain, its circuit
    (open-loop scripts and tests; the closed loop builds its parts with ``make_parts``)."""
    kind = config.get("steering", "handmade")
    if kind == "handmade":
        return make_handmade(config), None
    if kind != "brain":
        raise ValueError("steering must be handmade or brain; no fallback exists")
    brain, circuit = make_brain(config, dataset)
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


def make_handmade(config: dict) -> BilateralOdorSteering:
    return BilateralOdorSteering(
        config["steering_gain"],
        config["base_drive"],
        config["max_reverse"],
        config["contrast_tau_s"],
    )


def validate_food_config(config: dict) -> list[FoodPatch]:
    neural_control = config.get("neural_control", False)
    if config.get("neural_neck_pitch") and not neural_control:
        raise ValueError("neural_neck_pitch requires neural_control")
    if config.get("sucrose_sensillum_rates") and (
        not neural_control or config.get("leg_sugar_hz") is not None
    ):
        raise ValueError("sucrose_sensillum_rates requires neural_control and the published rates")
    if config.get("connectome", "flywire-v783") not in ("flywire-v783", "malecns-v1.0"):
        raise ValueError("Unsupported connectome source")
    male_cns = config.get("connectome") == "malecns-v1.0"
    senses = validate_senses(config.get("senses", ("smell",)))
    if male_cns and (not neural_control or config.get("engine") != "fast"):
        raise ValueError("MaleCNS requires the fast native neural loop")
    leg_mechanosensation = config.get("leg_mechanosensation", False)
    if not isinstance(leg_mechanosensation, bool):
        raise ValueError("leg_mechanosensation must be a boolean")
    if leg_mechanosensation and (
        not male_cns or config.get("steering") != "brain"
        or not math.isclose(config["coupling_s"], WINDOW_MS / 1000, abs_tol=1e-12)
    ):
        raise ValueError("leg_mechanosensation requires MaleCNS brain steering at 20 ms coupling")
    for option in ("native_measured_wind_axis", "native_head_frame_wind"):
        if config.get(option):
            wind_rate = config.get("wind_sense_hz", 0.0)
            if not male_cns or type(wind_rate) not in (int, float) or not math.isfinite(wind_rate) or wind_rate <= 0.0:
                raise ValueError(f"{option} requires MaleCNS and active wind receptors")
    if config.get("native_head_frame_wind") and config.get("navigation") != "plume":
        raise ValueError("native_head_frame_wind requires a plume with a local airflow direction")
    if config.get("native_lamina_temporal") and (
        not male_cns or "vision" not in senses or config.get("eye_encoder") != "lamina"
        or not math.isclose(config["coupling_s"], 0.02, rel_tol=0, abs_tol=1e-10)
    ):
        raise ValueError("native_lamina_temporal requires MaleCNS lamina vision and 20 ms coupling")
    if config.get("native_pharyngeal_transport") and (
        not male_cns or not math.isclose(config["coupling_s"], 0.02, rel_tol=0, abs_tol=1e-10)
    ):
        raise ValueError("native_pharyngeal_transport requires MaleCNS and 20 ms coupling")
    pump_timing = config.get("native_pharyngeal_spike_timing", False)
    if type(pump_timing) is not bool or (pump_timing and not config.get("native_pharyngeal_transport")):
        raise ValueError("native_pharyngeal_spike_timing requires live pharyngeal transport and a boolean setting")
    stretch_hz = config.get("native_pharyngeal_stretch_hz")
    if stretch_hz is not None and (
        not config.get("native_pharyngeal_transport")
        or config.get("eating_rule") != "brain"
        or type(stretch_hz) not in (int, float)
        or not 0 < stretch_hz <= 10_000
    ):
        raise ValueError("native_pharyngeal_stretch_hz requires live brain feeding and a rate in (0, 10000] Hz")
    if config.get("native_labellar_floor_contact") and not (male_cns and config.get("proboscis")):
        raise ValueError("native_labellar_floor_contact requires MaleCNS and a movable proboscis")
    if config.get("native_labellar_abduction") and not (
        male_cns and config.get("proboscis") and config.get("eating_rule") == "brain"
    ):
        raise ValueError("native_labellar_abduction requires MaleCNS with a brain-driven proboscis")
    inertial_partition = config.get("native_labellar_inertial_partition", False)
    if type(inertial_partition) is not bool or (inertial_partition and not config.get("native_labellar_abduction")):
        raise ValueError("native_labellar_inertial_partition requires moving labella and a boolean setting")
    if config.get("native_labellar_inlet") and not (
        config.get("native_labellar_abduction") and config.get("native_pharyngeal_transport")
    ):
        raise ValueError("native_labellar_inlet requires moving labella and live pharyngeal transport")
    if config.get("native_labellar_surface_contact") and not config.get("native_labellar_inlet"):
        raise ValueError("native_labellar_surface_contact requires live labellar intake")
    bristles = config.get("native_labellar_bristles")
    if bristles is not None:
        if not (male_cns and config.get("proboscis") and config.get("eating_rule") == "brain"):
            raise ValueError("native_labellar_bristles requires MaleCNS and a movable proboscis")
        if (
            not isinstance(bristles, dict)
            or set(bristles) != {"reach_mm", "full_rate_hz"}
            or not all(
                type(value) in (int, float) and math.isfinite(value) and value > 0
                for value in bristles.values()
            )
        ):
            raise ValueError(
                "native_labellar_bristles needs positive finite reach_mm and full_rate_hz"
            )
    if neural_control:
        overrides = (
            "extra_parts",
            "navigation_cx",
            "cx_model",
            "direct_stim",
            "dn_drive_hz",
            "command_drive_hz",
            "steer_lean",
            "feeding_manifest",
            "leg_taste",
            "orn_table",
            "leg_sugar_brake",
            "tarsal_feeding_approach",
            "lower_on_sugar",
            "proboscis_leg_extension",
            "proboscis_head_aim",
            "feeding_reach",
            "dust_times_s",
        )
        enabled = [key for key in overrides if config.get(key)]
        if enabled:
            raise ValueError(f"neural_control forbids behavior overrides: {', '.join(enabled)}")
        if (
            config.get("steering") != "brain"
            or config.get("motor_mapping") != "measured"
            or config.get("speed_mapping") != "measured"
            or config.get("eating_rule") != "brain"
            or config.get("orn_model") != "measured"
            or (
                senses != ("smell",)
                and not (
                    male_cns and senses == ("smell", "vision")
                    and config.get("eye_encoder") == "lamina"
                    and config.get("eye_map") and config.get("senses_manifest")
                )
            )
            or not config.get("proboscis")
            or "proboscis_touch_height_mm" not in config
            or config.get("navigation", "odor") not in ("odor", "plume")
        ):
            raise ValueError(
                "neural_control requires mapped smell, neural yaw and speed, and physical feeding"
            )
        speed_types = config.get("speed_cell_types") or []
        if not set(speed_types).issubset({"CB0257", "DNp09", "DNg97", "DNg100"}):
            raise ValueError("neural_control requires identified walking-command cell types")
        if config.get("navigation") == "plume" and "wind_to_deg" not in config:
            raise ValueError("neural_control requires an independent wind direction for plume runs")
        if not 0 < config["proboscis_touch_height_mm"] <= 0.06 or not (
            math.isfinite(config["eat_s"]) and config["eat_s"] >= 0.4
        ):
            raise ValueError("neural_control requires the registered mouth-contact and bout limits")
    portion = config.get("food_meals_per_patch")
    if portion is not None and (
        type(portion) is not int
        or portion < 1
        or not (neural_control or config.get("tarsal_feeding_approach"))
    ):
        raise ValueError("food_meals_per_patch requires a positive integer and physical feeding")
    radius = float(config.get("food_radius_mm", FoodPatch.radius_mm))  # opt-in; default 0.8
    if not (math.isfinite(radius) and radius > 0):
        raise ValueError("food_radius_mm must be finite and positive")
    if "odor_level_cap" in config and not (
        math.isfinite(float(config["odor_level_cap"])) and float(config["odor_level_cap"]) > 0
    ):
        raise ValueError("odor_level_cap must be finite and positive")
    foods = [FoodPatch(float(x), float(y), radius) for x, y in config["foods_mm"]]
    if not foods or not all(math.isfinite(v) for f in foods for v in (f.x_mm, f.y_mm)):
        raise ValueError("foods_mm must list at least one finite [x, y] position")
    for key in ("spawn_yaw_deg", "wind_to_deg"):
        if key in config and not math.isfinite(float(config[key])):
            raise ValueError(f"{key} must be finite")
    if config.get("forward_only_turns") and (
        config.get("steering") != "brain" or config.get("motor_mapping") != "measured"
    ):
        raise ValueError("forward_only_turns requires the measured brain steering mapping")
    if config.get("reflected_stride_turns") and (
        config.get("steering") != "brain"
        or config.get("motor_mapping") != "measured"
        or config.get("forward_only_turns")
    ):
        raise ValueError(
            "reflected_stride_turns requires measured brain steering and opposed drives"
        )
    if "native_stationary_yaw_curve" in config:
        if not neural_control or not config.get("reflected_stride_turns"):
            raise ValueError("A stationary yaw curve requires native steering with reflected strides")
        validate_stationary_yaw_curve(config["native_stationary_yaw_curve"])
    if "native_forward_curve" in config:
        if not neural_control or not config.get("reflected_stride_turns"):
            raise ValueError("A forward curve requires native walking with reflected strides")
        validate_forward_curve(config["native_forward_curve"])
    keys = ["coupling_s", "max_duration_s", "odor_length_mm", "reach_mm", "eat_s"]
    if config.get("navigation", "odor") not in ("odor", "wind", "plume", "tunnel"):
        raise ValueError("navigation must be odor, wind, plume or tunnel")
    walker = config.get("tunnel_walker", "brain")
    if config.get("navigation") == "tunnel":
        if walker not in ("model", "random", "brain"):
            raise ValueError("tunnel_walker must be model, random or brain")
        if (walker == "brain") != (config.get("steering", "handmade") == "brain"):
            raise ValueError("tunnel_walker = brain goes with steering = brain, and only then")
    if config.get("navigation") == "wind" or (
        config.get("navigation") == "tunnel" and walker != "brain"
    ):
        keys += ["wind_base_drive"]
        if config.get("wind_translator", "proportional") not in ("proportional", "saccade"):
            raise ValueError("wind_translator must be proportional or saccade")
        samples = config["coupling_s"] / 0.02
        if abs(samples - round(samples)) > 1e-9 or round(samples) < 1:
            raise ValueError("wind navigation needs coupling_s in whole 20 ms samples")
    if config.get("steering", "handmade") == "brain":
        keys += ["rate_max_hz", "steer_scale_hz", "steer_tau_s"]
    else:
        keys += ["contrast_tau_s"]
    if config.get("eating_rule", "reach") not in ("reach", "brain"):
        raise ValueError("eating_rule must be reach or brain")
    if config.get("eating_rule") == "brain" and config.get("steering", "handmade") != "brain":
        raise ValueError("eating_rule = brain needs steering = brain")
    if config.get("proboscis") and config.get("eating_rule") != "brain":
        raise ValueError("proboscis needs eating_rule = brain (the brain drives it)")
    if config.get("proboscis"):
        height = config.get("proboscis_touch_height_mm", 0.7)
        if not (math.isfinite(height) and height > 0):
            raise ValueError("proboscis_touch_height_mm must be finite and positive")
    if config.get("proboscis_leg_extension") and not config.get("proboscis"):
        raise ValueError("proboscis_leg_extension needs proboscis = true")
    if config.get("lower_on_sugar") and not config.get("leg_sugar_brake"):
        raise ValueError("lower_on_sugar needs leg_sugar_brake (it lowers the stopped fly)")
    if config.get("lower_on_sugar"):
        unknown = set(config["lower_on_sugar"]) - {"tibia_rad", "tau_s"}
        if unknown or "tibia_rad" not in config["lower_on_sugar"]:
            raise ValueError("lower_on_sugar = {tibia_rad, tau_s?}")
    if config.get("proboscis_anatomical_hinge") and not config.get("proboscis"):
        raise ValueError("proboscis_anatomical_hinge needs proboscis = true")
    if config.get("proboscis_head_aim") and not config.get("proboscis"):
        raise ValueError("proboscis_head_aim needs proboscis = true")
    if config.get("feeding_reach"):
        if not config.get("reproduce_withdrawn_reach"):
            raise ValueError(
                "feeding_reach was withdrawn (2026-11-30): it let the mouth count as on the food "
                "with the labellum tip up to 1 mm outside it; a mouth reaches about 0.2 mm in front "
                "of the head (docs/tracks/find-food-confirm2-PLAN.md, correction 2). Set "
                "reproduce_withdrawn_reach = true only to reproduce an old run."
            )
        if not config.get("proboscis"):
            raise ValueError("feeding_reach needs proboscis = true")
        unknown = set(config["feeding_reach"]) - {"head_mm", "min_extension"}
        if unknown or "head_mm" not in config["feeding_reach"]:
            raise ValueError("feeding_reach = {head_mm, min_extension?}")
    if config.get("leg_sugar_brake") and config.get("steering", "handmade") != "brain":
        raise ValueError("leg_sugar_brake needs steering = brain")
    if config.get("leg_sugar_brake") and config.get("navigation", "odor") == "wind":
        raise ValueError("leg_sugar_brake slows the brain's walking; the wind model walks instead")
    if config.get("tastant", "sugar") not in ("sugar", "bitter", "both", "none"):
        raise ValueError("tastant must be sugar, bitter, both or none")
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


def tunnel_navigator(config: dict) -> bool:
    """The tunnel's walker is the published model (or its odor-blind random walk)."""
    return config.get("navigation") == "tunnel" and config.get("tunnel_walker") in (
        "model",
        "random",
    )


def make_plume(config: dict, food: FoodPatch, wind_to: float, index: int):
    if config.get("navigation") == "tunnel":
        keys = ("on_s", "pulse_s", "level", "wind_mm_s", "rise_s", "fall_s")
        return WindTunnel(
            wind_to, **{k: float(config[f"tunnel_{k}"]) for k in keys if f"tunnel_{k}" in config}
        )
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

    def clear(self, strength: float, dt: float) -> None:
        """Grooming at ``strength`` (0..1) for ``dt`` wipes dust off."""
        self.strength = strength
        if strength > 0:
            self.level = max(0.0, self.level - strength * dt / self.clear_s)

    def update(self, rates: dict, dt: float) -> float:
        """Decode grooming from ``rates`` and clear; for scripts and tests."""
        self.clear(self.decoder.decode(rates, dt).groom_strength, dt)
        return self.strength


def make_wind_sense(config: dict, dataset: Path, annotations=None) -> WindSense | None:
    rate = float(config.get("wind_sense_hz", 0.0))
    if rate <= 0:
        return None
    from .brain import antennal_lobe

    table = antennal_lobe.load_annotations(dataset) if annotations is None else annotations
    ids = jo_wind_ids(table)
    if config.get("malecns_mirror_antenna_wind"):  # [PROPOSED] D-FLY-6: drive the mirrored right copies
        if config.get("connectome") != "malecns-v1.0":
            raise ValueError("malecns_mirror_antenna_wind needs the MaleCNS connectome")
        from .brain.malecns import MIRROR_ID_OFFSET

        for zone in {z for z, _ in ids}:
            ids[(zone, "right")] = sorted(str(MIRROR_ID_OFFSET + int(i)) for i in ids[(zone, "left")])
    if config.get("native_measured_wind_axis"):
        return WindSense(ids, rate, axis_deg=MEASURED_WIND_AXIS_DEG)
    return WindSense(ids, rate)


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


@dataclass
class ReachEating:
    """Eating starts when the head is within ``reach_mm`` of the food, or (with foot
    taste, a stand-in for the nerve cord) when a foot stands on it, and lasts ``eat_s``."""

    reach_mm: float
    eat_s: float
    by_foot: bool = False
    name = "eating_rule"

    @property
    def provenance(self) -> Provenance:
        what = f"eating starts when the head is within {self.reach_mm:g} mm of the food"
        if self.by_foot:
            what += " or a foot stands on it (stand-in for the nerve cord)"
        return Provenance("hand-made", what + f"; lasts {self.eat_s:g} s")

    def starts(self, distance_mm: float, feet_on: list, signals: dict, mouth_on=None) -> bool:
        return distance_mm <= self.reach_mm or bool(feet_on)

    def ends(self, t: float, dt: float, until: float, signals: dict) -> bool:
        return t + dt >= until - 1e-9

    def reset(self) -> None:
        pass


@dataclass
class BrainEating:
    """Eating starts when the brain decides: last step's "eat" signal from the proboscis
    motor neurons (feeding.FeedingReadout, threshold from open-loop calibration). A meal lasts
    ``eat_s`` (hand-made: the model has no satiety), and walking stops while eating (stand-in:
    the nerve-cord halting neurons are absent from the brain data)."""

    eat_s: float
    stops_walk: bool = True
    name = "eating_rule"

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "brain",
            "eating starts on the brain's eat signal (feeding motor neurons); meal length "
            f"{self.eat_s:g} s scoring interval"
            + ("; walking stops while eating (stand-in)" if self.stops_walk else ""),
            "runs/feed-calibration (threshold), Sapkal et al. 2024 (halting is in the nerve cord)",
        )

    def starts(self, distance_mm: float, feet_on: list, signals: dict, mouth_on=None) -> bool:
        # A meal needs food under the mouth: the eat signal must come with the labellum on
        # this food in the same step (``mouth_on``; None when there is no labellum sense).
        # Without it, the eat signal that outlasts a meal by a few steps started a "meal" at
        # the next target 11-14 mm away (docs/tracks/find-food-confirm2-PLAN.md, correction).
        return bool(signals.get("eat")) and mouth_on is not False

    def ends(self, t: float, dt: float, until: float, signals: dict) -> bool:
        return t + dt >= until - 1e-9

    def reset(self) -> None:
        pass


@dataclass
class BehaviourChooser:
    """The loop's one place that turns signals into a body command (hand-made).

    Priority: eat > groom > walk. Eating starts and ends by ``eat_rule`` (world contact
    or, for a brain rule, last step's signals). Walking: a readout's "stop" signal halts
    it; forward drive is the "forward" signal if a readout emits one, else ``base_drive``;
    the "turn" signal becomes left/right leg drives (``turn_to_drive``).
    """

    eat_rule: object
    base_drive: float
    max_reverse: float
    eating_until: float | None = None
    brake: object | None = None  # feeding.LegSugarBrake (stand-in), or none
    forward_only_turns: bool = False
    reflected_stride_turns: bool = False
    preserve_forward: bool = False
    stationary_yaw_curve: dict | None = None
    name = "behaviour_chooser"

    @property
    def provenance(self) -> Provenance:
        turn_mapping = (
            "; while seeking, compensate for unavailable inner-leg drive by increasing "
            "outer-leg drive without reversing either side"
            if self.forward_only_turns
            else ""
        )
        if self.reflected_stride_turns:
            turn_mapping = "; opposed foot paths carry out the live neural turn command"
        return Provenance(
            "hand-made",
            "priority eat > groom > walk; forward = 'forward' signal or a fixed "
            f"{self.base_drive:g}; turn -> left/right leg drive" + turn_mapping,
        )

    @property
    def eating(self) -> bool:
        return self.eating_until is not None

    def start_eating(self, t, distance_mm, feet_on, signals, mouth_on=None) -> bool:
        if self.eating_until is None and self.eat_rule.starts(
            distance_mm, feet_on, signals, mouth_on
        ):
            self.eating_until = t + self.eat_rule.eat_s
            return True
        return False

    def finish_eating(self, t, dt, signals) -> bool:
        if self.eating and self.eat_rule.ends(t, dt, self.eating_until, signals):
            self.eating_until = None
            return True
        return False

    def feel(self, t, feet_on, what) -> None:
        """Feet on the food (and what it contains) for the brake, if there is one."""
        if self.brake is not None:
            self.brake.feel(t, feet_on, what)

    def walk(self, signals: dict) -> tuple[float, float]:
        if self.reflected_stride_turns and (
            "search_turn" in signals or "turn_delta" not in signals
        ):
            raise RuntimeError(
                "Reflected-stride turns require an exclusive neural steering command"
            )
        if signals.get("stop"):
            return (0.0, 0.0)
        forward = signals.get("forward", self.base_drive)
        braked = (
            self.brake is not None and self.brake.active and not signals.get("feeding_approach")
        )
        if braked and self.brake.turn_factor is not None:
            # measured on-sugar slowing: the legs' common drive x factor, their difference
            # (the turn) x turn_factor, a side never below the walking floor
            left, right = self._walk(signals, forward, 1.0, braked)
            common, turn = (left + right) / 2, (left - right) / 2
            low = -self.max_reverse * forward
            k, kt = self.brake.factor, self.brake.turn_factor
            return tuple(min(1.5, max(low, common * k + s * turn * kt)) for s in (1, -1))
        return self._walk(signals, forward, self.brake.factor if braked else 1.0, braked)

    def _walk(self, signals: dict, forward: float, k: float, braked: bool) -> tuple[float, float]:
        forward *= k
        if "turn_delta" in signals:  # measured steering (motor.py): leg drives from the DNs
            from .motor import apply_turn_delta, reflected_turn_drive

            if self.reflected_stride_turns and not braked:
                return reflected_turn_drive(
                    forward,
                    signals["turn_delta"],
                    preserve_forward=self.preserve_forward
                    or signals.get("feeding_approach", False),
                    stationary_yaw_curve=self.stationary_yaw_curve,
                )
            drive = apply_turn_delta(
                forward,
                signals["turn_delta"],
                self.max_reverse,
                forward_only=self.forward_only_turns and not braked,
            )
        else:
            drive = turn_to_drive(signals["turn"], forward, self.max_reverse)
        if "search_turn" in signals:  # cx_model search stand-in, search_mode "saccade"/"pivot"
            error_deg, saccade_deg, outer, inner = signals["search_turn"]
            # the foot-on-sugar stop slows the search turn's legs too (all legs stop on sugar)
            drive = blend_search_saccade(
                drive, forward, error_deg, saccade_deg, k * outer, k * inner
            )
        return drive

    def reset(self) -> None:
        pass


def blend_search_saccade(
    drive: tuple, forward: float, error_deg: float, saccade_deg: float, outer: float, inner: float
) -> tuple[float, float]:
    """The search stand-in's turn toward its target heading, made by the published-model
    walker's saccade rule (plume.WindNavigator): with m = min(1, |error| / saccade_deg), the
    outer legs go from ``forward`` toward ``outer`` and the inner toward ``inner``; the brain's
    own drive keeps weight 1 - m (hand-made blend). Positive error = target to the left."""
    m = min(1.0, abs(error_deg) / saccade_deg)
    if m == 0.0:
        return drive
    base = min(outer, forward)
    hi, lo = base + (outer - base) * m, base + (inner - base) * m
    sac = (lo, hi) if error_deg > 0 else (hi, lo)
    return tuple((1 - m) * d + m * s for d, s in zip(drive, sac, strict=True))


@dataclass
class Parts:
    """The closed loop's senses and readouts (brain mode) or its non-brain steering."""

    senses: list = field(default_factory=list)
    readouts: list = field(default_factory=list)
    handmade: BilateralOdorSteering | None = None
    steering: object | None = None  # SteeringReadout or motor.MeasuredSteeringReadout
    speed: object | None = None  # motor.WalkingCommandReadout, if speed_mapping = "measured"
    dust: Dust | None = None
    feeding_ids: list = field(default_factory=list)
    leg_sense: LegMechanosensation | None = None

    def all(self) -> list:
        return [*self.senses, *self.readouts, *([self.handmade] if self.handmade else [])]

    @property
    def needs_eyes(self) -> bool:
        return any(getattr(p, "needs_eyes", False) for p in self.senses)


def extra_parts(config: dict, dataset: Path, circuit: dict) -> list:
    """Parts named in ``config["extra_parts"]`` as "fly_reembodiment.module:factory"; each
    factory(config, dataset, circuit) returns a list of senses and readouts."""
    import importlib

    found = []
    for spec in config.get("extra_parts", []):
        module, _, factory = spec.partition(":")
        if not module.startswith("fly_reembodiment.") or not factory:
            raise ValueError(f"extra part {spec!r} must be fly_reembodiment.module:factory")
        found += list(getattr(importlib.import_module(module), factory)(config, dataset, circuit))
    return found


def make_brake(config: dict):
    """``leg_sugar_brake = {factor, hold_s, any_food}`` -> feeding.LegSugarBrake, else None."""
    spec = config.get("leg_sugar_brake")
    if not spec:
        return None
    from .feeding import LegSugarBrake

    unknown = set(spec) - {"factor", "hold_s", "any_food", "turn_factor", "stop_s"}
    if unknown:
        raise ValueError(f"leg_sugar_brake: unknown keys {sorted(unknown)}")
    turn = spec.get("turn_factor")
    stop_s = spec.get("stop_s")
    return LegSugarBrake(
        float(spec["factor"]),
        float(spec["hold_s"]),
        bool(spec.get("any_food", False)),
        None if turn is None else float(turn),
        None if stop_s is None else {k: float(v) for k, v in stop_s.items()},
        seed=int(config.get("seed", 0)) + 7919,  # its own stream, fixed by the run's seed
    )


def food_tastant(food, default: str) -> str:
    from .feeding import tastant

    return tastant(food, default)


def make_parts(config: dict, dataset: Path, circuit, plume_mode: bool) -> Parts:
    """Build every part the configuration asks for, in a fixed order, from the
    configuration alone; ``attach`` finishes them once the brain and body exist."""
    resting_firing = config.get("resting_firing", [])
    if circuit is None:
        RestingFiring.from_config(resting_firing, None)
        return Parts(handmade=make_handmade(config))
    parts = Parts()
    senses = validate_senses(config.get("senses", ("smell",)))
    measured_sucrose = config.get("sucrose_sensillum_rates", False)
    annotation_loader = table = None
    if config.get("connectome") == "malecns-v1.0":
        from .brain import malecns

        annotation_loader = malecns.annotations
        table = annotation_loader(dataset)
    parts.senses.extend(RestingFiring.from_config(resting_firing, table))
    if config.get("orn_model") == "measured":
        from .orn import OrnSense

        keys = {
            "orn_k": "k",
            "orn_hill": "hill",
            "orn_lp_tau_s": "lp_tau_s",
            "orn_adapt_tau_s": "adapt_tau_s",
            "orn_adapt_ka": "adapt_ka",
            "orn_sub_gain": "sub_gain",
            "orn_sub_tau_s": "sub_tau_s",
        }
        parts.senses.append(
            OrnSense(
                Path(config.get("orn_table", "configs/circuits/orn_responses_acv_v783.json")),
                float(config.get("orn_spontaneous_hz", 8.0)),
                dataset,
                {name: float(config[key]) for key, name in keys.items() if key in config},
                annotation_loader=annotation_loader,
            )
        )
    else:
        parts.senses.append(
            SmellSense(
                circuit["input_ids"],
                config["rate_max_hz"],
                config.get("encoder", "log"),
                float(config.get("encoder_ec50", 0.05)),
                float(config.get("encoder_hill", 1.0)),
                spontaneous_hz=float(config.get("orn_spontaneous_hz", 0.0)),
                dataset=dataset,
            )
        )
    motor = config.get("motor_mapping", "hand-made")
    if motor not in ("hand-made", "measured"):
        raise ValueError("motor_mapping must be hand-made or measured")
    speed = config.get("speed_mapping", "fixed")
    if speed not in ("fixed", "measured"):
        raise ValueError("speed_mapping must be fixed or measured")
    ids = None
    if motor == "measured" or speed == "measured" or config.get("direct_stim"):
        from .brain import antennal_lobe
        from .motor import motor_ids

        if table is None:
            table = antennal_lobe.load_annotations(dataset)
        ids = motor_ids(table)
    steering_ids = [*circuit["steering_ids"]["left"], *circuit["steering_ids"]["right"]]
    if motor == "measured":
        from .motor import MeasuredSteeringReadout

        parts.steering = MeasuredSteeringReadout(
            circuit["steering_ids"],
            ids,
            config["max_reverse"],
            float(config.get("dna02_gain", DNA02_GAIN)),
            float(config.get("dna01_gain", DNA01_GAIN)),
            float(config.get("dng13_gain", 0.0)),
            float(config.get("p9_turn_gain", 0.0)),
            float(config.get("steer_lean", 0.0)),
        )
    else:
        parts.steering = SteeringReadout(
            circuit["steering_ids"],
            config["steer_scale_hz"],
            config["steer_tau_s"],
            float(config.get("steer_lean", 0.0)),
        )
    dn_hz = float(config.get("dn_drive_hz", 0.0))
    if dn_hz > 0:
        drive_ids = steering_ids
        drive_types = config.get("dn_drive_types")
        if drive_types:  # e.g. ["DNa02"]: only the cell types whose walking rate was measured
            if motor != "measured":
                raise ValueError("dn_drive_types needs the measured motor readout")
            drive_ids = [i for t in drive_types for s in ("left", "right") for i in parts.steering.ids[t][s]]
        parts.senses.append(
            WalkingStateDrive(drive_ids, dn_hz, float(config.get("dn_drive_mv", 2.0)))
        )
    if speed == "measured":
        from .motor import WalkingCommandDrive, WalkingCommandReadout, type_ids

        types = config.get("speed_cell_types")
        if types:  # neurons found in the model, by annotation cell type
            command = type_ids(table, types)
            what = "+".join(types)
        else:  # literature neurons
            command = [
                i for g in ("RRN", "P9", "oDN1") for s in ("left", "right") for i in ids[g][s]
            ]
            what = "RRN, P9, oDN1"
        if float(config.get("command_drive_hz", 0.0)) > 0:
            parts.senses.append(
                WalkingCommandDrive(
                    command,
                    float(config["command_drive_hz"]),
                    float(config.get("command_drive_mv", 2.0)),
                )
            )
        if config.get("neural_control"):
            parts.speed = WalkingCommandReadout.for_native(command, config, what)
        else:
            parts.speed = WalkingCommandReadout(
                command,
                float(config["command_rest_hz"]),
                float(config.get("speed_span_hz", 25.0)),
                config["base_drive"],
                float(config.get("speed_floor", 0.3)),
                float(config.get("speed_ceiling", 1.5)),
                float(config.get("speed_tau_s", 0.2)),
                what,
            )
    if config.get("direct_stim"):
        from .motor import DirectStimulus

        spec = config["direct_stim"]

        def pick(entries):
            return [i for g, s in entries for i in ids[g][s]]

        base = spec.get("baseline")
        parts.senses.append(
            DirectStimulus(
                [
                    {
                        "ids": pick([(e["group"], e["side"])]),
                        "rate_hz": float(e["rate_hz"]),
                        "start_s": float(e["start_s"]),
                        "stop_s": float(e["stop_s"]),
                    }
                    for e in spec["plan"]
                ],
                {"ids": pick(base["groups"]), "rate_hz": float(base["rate_hz"])} if base else None,
            )
        )
    manifest = None
    if senses != ("smell",):
        manifest = json.loads(Path(config["senses_manifest"]).read_text(encoding="utf-8"))
    if "vision" in senses:
        maps = (
            json.loads(Path(config["eye_map"]).read_text(encoding="utf-8"))
            if config.get("eye_map")
            else {}
        )
        lamina = maps.get("lamina_to_ommatidia") if config.get("eye_encoder") == "lamina" else None
        native_lamina = config.get("neural_control") and config.get("connectome") == "malecns-v1.0"
        if native_lamina:
            from .brain import malecns

            assigned = table.loc[table.type.isin(("L1", "L2"))].dropna(
                subset=["assignedOlHex1", "assignedOlHex2"]
            )
            l3_mapping = maps.get("l3_mapping")
            if l3_mapping is not None:
                l3 = table.loc[table.type.eq("L3")]
                known_l3 = l3.dropna(subset=["assignedOlHex1", "assignedOlHex2"]).index
                inferred = set(l3_mapping["inferred_ids"])
                if (
                    l3_mapping.get("connection_sha256") != malecns.FILES[malecns.CONNECTIONS]
                    or not inferred.issubset(l3.index.difference(known_l3))
                    or not inferred.issubset(lamina or {})
                ):
                    raise ValueError("Native L3 vision requires columns from the pinned connections")
                allowed = assigned.index.union(known_l3).union(list(inferred))
                assigned = table.loc[allowed]
            if (
                maps.get("annotation_sha256") != malecns.FILES[malecns.ANNOTATIONS]
                or not lamina
                or any(
                    neuron not in assigned.index or eye != assigned.at[neuron, "side"]
                    for neuron, (eye, _) in lamina.items()
                )
                or maps.get("vision") != manifest["vision"]
                or manifest["vision"].get("ocellar_ids")
                or any(band for side in manifest["vision"]["eye_ids"].values() for band in side)
            ):
                raise ValueError("Native vision requires mapped lamina cells from the pinned eyes")
        parts.senses.append(
            VisionSense(
                manifest,
                config.get("vision_rate_max_hz", 50.0),
                eye_map=maps.get("photoreceptor_to_ommatidium"),
                lamina=lamina,
                lamina_rest_hz=config.get("lamina_rest_hz", 30.0),
                lamina_gain=config.get("lamina_gain", 1.0),
                lamina_contrast_only=bool(native_lamina),
                lamina_temporal_types=(
                    tuple(table.loc[list(lamina), "type"])
                    if config.get("native_lamina_temporal") else ()
                ),
            )
        )
    if config.get("eating_rule", "reach") == "brain":
        # Track B: the labellum touching food drives taste; the brain decides to eat.
        from .feeding import (
            LABELLAR_L8_RATE_HZ,
            PROBOSCIS_THRESHOLD,
            SUCROSE_RECORDING,
            SUGAR_RATE_HZ,
            FeedingReadout,
            LabellarBristleSense,
            LabellumTasteSense,
        )
        from .feeding import load_manifest as feeding_manifest
        from .proboscis import LabellarAbductionReadout, ProboscisReadout

        fm = (
            circuit
            if config.get("connectome") == "malecns-v1.0"
            else feeding_manifest(
                Path(config.get("feeding_manifest", "configs/circuits/feeding_v783.json"))
            )
        )
        parts.senses.append(
            LabellumTasteSense(
                fm["sugar_ids"],
                fm["bitter_ids"],
                sugar_hz=LABELLAR_L8_RATE_HZ if measured_sucrose else SUGAR_RATE_HZ,
                sugar_rate_source=SUCROSE_RECORDING if measured_sucrose else None,
                tastant=config.get("tastant", "sugar"),
                articulated_contact=bool(config.get("native_labellar_surface_contact")),
                touch_height_mm=float(config.get("proboscis_touch_height_mm", 0.7))
                if config.get("proboscis")
                else None,
                **(
                    {
                        "head_reach_mm": float(config["feeding_reach"]["head_mm"]),
                        "reach_min_extension": float(
                            config["feeding_reach"].get("min_extension", 0.5)
                        ),
                    }
                    if config.get("feeding_reach")
                    else {}
                ),
            )
        )
        if (bristles := config.get("native_labellar_bristles")) is not None:
            receptors = table.loc[table.type.eq("BM_Taste") & table.entryNerve.eq("MxLbN")]
            left = tuple(receptors.index[receptors.rootSide.eq("L")])
            right = tuple(receptors.index[receptors.rootSide.eq("R")])
            parts.senses.append(LabellarBristleSense((left, right), **bristles))
        native = config.get("neural_control", False)
        pump_ids = fm.get("pump_motor_ids")
        extension_ids = fm["proboscis_motor_ids"]
        if native and pump_ids is None:
            from .motor import type_ids

            # MaleCNS v1.0 cross-references the pump and extension motor types to FlyWire.
            pump_ids = type_ids(table, ("CB0700", "CB0708"))
            extension_ids = type_ids(table, ("CB0701", "CB0845", "CB0858"))
        parts.readouts.append(
            FeedingReadout(
                pump_ids if native else fm["proboscis_motor_ids"],
                PROBOSCIS_THRESHOLD,
                hold_s=0.0 if native else 0.4,
                motor_group="MN11D/V pharyngeal pumps" if native else "proboscis motor group",
            )
        )
        if config.get("native_pharyngeal_transport"):
            from .brain.malecns import pharyngeal_fill_ids

            parts.readouts.append(PharyngealMotorReadout(
                pharyngeal_fill_ids(table), tuple(pump_ids),
                spike_timing=config.get("native_pharyngeal_spike_timing", False),
            ))
        if config.get("native_labellar_abduction"):
            from .brain.malecns import labellar_abductor_ids

            parts.readouts.append(LabellarAbductionReadout(labellar_abductor_ids(table)))
        if (stretch_hz := config.get("native_pharyngeal_stretch_hz")) is not None:
            receptors = table.loc[table.type.isin(PHARYNGEAL_STRETCH_TYPES) & table.entryNerve.eq("aPhN")]
            if set(receptors.type) != set(PHARYNGEAL_STRETCH_TYPES):
                raise ValueError("Pharyngeal stretch requires every mapped accessory-pharyngeal group")
            parts.senses.append(PharyngealStretchSense(tuple(receptors.index), stretch_hz))
        if config.get("proboscis"):  # opt-in movable proboscis (src/fly_reembodiment/proboscis.py)
            parts.readouts.append(
                ProboscisReadout(
                    extension_ids,
                    frozen=bool(config.get("proboscis_frozen")),
                    motor_group="MN9/MN4a/MN6" if native else None,
                )
            )
    elif "taste" in senses:
        taste = manifest["taste"]
        parts.senses.append(
            MouthTasteSense(
                taste["sugar_ids"] + taste["water_ids"], float(config.get("taste_rate_hz", 100.0))
            )
        )
    if config.get("neural_neck_pitch"):
        from .motor import type_ids
        from .proboscis import NeckPitchReadout

        neck_type = "CvN7" if config.get("connectome") == "malecns-v1.0" else "CB0831"
        parts.readouts.append(NeckPitchReadout(type_ids(table, (neck_type,))))
    if "taste" in senses:
        parts.feeding_ids = list(manifest["feeding_ids"])
    wind = make_wind_sense(config, dataset, table) if plume_mode else None
    if wind is not None:
        parts.senses.append(WindOnAntennae(wind, head_frame=bool(config.get("native_head_frame_wind"))))
    parts.dust = make_dust(config)
    if parts.dust is not None:
        parts.senses.append(DustSense(parts.dust))
    if config.get("leg_taste"):
        leg = json.loads(Path(config["leg_taste"]).read_text(encoding="utf-8"))
        parts.senses.append(LegTasteSense(leg["ids"], float(config.get("taste_rate_hz", 100.0))))
    if "leg_sugar_ids" in circuit and not config.get("leg_taste_blind"):
        from .feeding import SUCROSE_RECORDING, TARSAL_F5S_RATE_HZ
        from .parts import LegSweetReceptors

        parts.senses.append(
            LegSweetReceptors(
                circuit["leg_sugar_ids"],
                TARSAL_F5S_RATE_HZ if measured_sucrose else float(config.get("leg_sugar_hz", 50.0)),
                rate_source=SUCROSE_RECORDING if measured_sucrose else None,
            )
        )
    if config.get("leg_mechanosensation", False):
        bindings = bind_cells(table)
        parts.leg_sense = LegMechanosensation(bindings)
        parts.senses.append(parts.leg_sense)
        parts.readouts.append(LegSpikeMonitor(table, bindings))
    parts.readouts.append(parts.steering)
    if parts.speed is not None:
        parts.readouts.append(parts.speed)
    if parts.dust is not None:
        parts.readouts.append(GroomReadout(parts.dust.decoder))
    if parts.feeding_ids:
        parts.readouts.append(FeedingMonitor(parts.feeding_ids))
    if config.get("navigation_cx"):  # central-complex steering (docs/tracks/nav.md)
        from .navigation import add_cx_parts

        add_cx_parts(parts, config, dataset)
    if config.get("activity_monitor"):
        from .orn import BrainActivityMonitor

        parts.senses.append(BrainActivityMonitor(dataset))
    for part in extra_parts(config, dataset, circuit):
        (parts.readouts if hasattr(part, "read") else parts.senses).append(part)
    return parts


def world_ledger(config: dict, plume_mode: bool, wind_mode: bool) -> list[Provenance]:
    """Provenance of the world and of the non-brain parts of the loop."""
    tunnel = config.get("navigation") == "tunnel"
    rows = [
        Provenance(
            "measured",
            "wind tunnel: steady wind 11.9 cm/s and one 10 s odor pulse with ~180/220 ms "
            "rise/fall (measured); no walls, odor everywhere at once, pulse level hand-set",
            "Alvarez-Salvado et al. 2018",
        )
        if tunnel
        else Provenance(
            "hand-made",
            "odor: puff plume carried by wind (hand-set parameters)"
            if plume_mode
            else "odor: static 1/(1+(d/L)^2) field per food",
        ),
        Provenance(
            "stand-in",
            "joint trajectories: FlyGym six-leg pattern generator driven by decoded leg drives"
            if config.get("neural_control")
            else "walking itself: FlyGym's six-leg pattern generator (no nerve cord)",
        ),
    ]
    if wind_mode:
        rows.append(
            Provenance(
                "measured",
                "steering and speed: published walking-fly model on mean odor and wind "
                "(fitted parameters; heading-to-drive rule hand-made)",
                "Alvarez-Salvado et al. 2018",
            )
        )
    if config.get("native_labellar_floor_contact"):
        rows.append(
            Provenance(
                "hand-made", "Mouth surfaces collide with the flat substrate using FlyGym contacts"
                if config.get("native_labellar_abduction") else
                "Haustellum mesh collides with the flat substrate using FlyGym contacts"
            )
        )
    if config.get("native_labellar_inertial_partition"):
        rows.append(Provenance(
            "hand-made", "Split the bundled haustellum mass and inertia between the parent and articulated "
            "lobes, preserving the total rigid-pose mass, center of mass and inertia. Lobe shapes are approximations.",
            "FlyGym NeuroMechFly haustellum asset",
        ))
    return rows


def run_food_seeking(
    config: dict, output: Path, dataset: Path = DEFAULT_DATASET, *, body_factory=None, replay=None
):
    """Walk to each food patch in turn; the next patch appears once one is eaten."""
    from .physics import FlyGymBody

    foods = validate_food_config(config)
    neural_control = config.get("neural_control", False)
    portion = config.get("food_meals_per_patch")
    remaining = None if portion is None else [portion] * len(foods)
    brain_mode = config.get("steering", "handmade") == "brain"
    wind_mode = config.get("navigation", "odor") == "wind" or tunnel_navigator(config)
    plume_mode = config.get("navigation", "odor") in ("wind", "plume", "tunnel")
    tarsal_approach = None
    if config.get("tarsal_feeding_approach"):
        from .feeding import TarsalFeedingApproach

        if not (
            brain_mode
            and not wind_mode
            and config.get("eating_rule") == "brain"
            and config.get("cx_model")
            and config.get("motor_mapping") == "measured"
            and config.get("reflected_stride_turns")
            and config.get("lower_on_sugar")
            and config.get("proboscis_anatomical_hinge")
            and config.get("proboscis_leg_extension")
            and not config.get("feeding_reach")
            and not config.get("proboscis_head_aim")
            and "fly_reembodiment.cx_model:factory" in config.get("extra_parts", ())
        ):
            raise ValueError(
                "Tarsal feeding approach requires brain steering, CX, and physical feeding"
            )
        tarsal_approach = TarsalFeedingApproach()
    verified_contact = neural_control or tarsal_approach is not None
    # The tunnel's random walker: the published model with its odor input set to 0.
    model_odor = 0.0 if config.get("tunnel_walker") == "random" else 1.0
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
    if brain_mode and config.get("motor_mapping") == "measured":
        labels["steering_rule"] = (
            "measured DNa02/DNa01 (Rayshubskiy et al.) left-minus-right firing -> yaw rate with "
            "150 ms lag, converted to leg drives by the body's calibration (motor.py)"
        )
    if brain_mode and config.get("speed_mapping") == "measured":
        labels["forward_drive"] = (
            "walking-command neurons (RRN, P9, oDN1) rate / rest rate, clipped (motor.py)"
        )
    if neural_control:
        labels["forward_drive"] = (
            "filtered spike rate of the bound walking-command neurons scaled to bilateral drive"
        )
        if config.get("native_forward_curve"):
            labels["forward_drive"] += ". Weak requests use the inverse of food-free body measurements."
        if config.get("native_stationary_yaw_curve"):
            labels["stationary_turn"] = (
                "Inverse of the no-food paired yaw measurements when live forward drive is zero. "
                "The curve uses the magnitude of the live yaw request and preserves its direction."
            )
        labels["taste_encoding"] = "local labellar taste"
        if config.get("connectome") == "malecns-v1.0" and not config.get("leg_taste_blind"):
            labels["taste_encoding"] += " and leg-specific tarsal sweet receptor input"
        elif config.get("leg_taste"):
            labels["taste_encoding"] += " and configured tarsal taste receptor input"
        labels["feeding_rule"] = "MN11D/V pump output and sustained physical labellar contact"
        if config.get("native_pharyngeal_transport"):
            labels["pharyngeal_transport"] = (
                "Live MN12/MN11 efforts act on a liquid chamber calibrated to Qin et al. "
                "doi:10.7554/eLife.88614. Filling requires contact at both ends of the body step. "
                "Volumes are in chamber displacements."
            )
        if config.get("native_pharyngeal_spike_timing"):
            labels["pharyngeal_spike_timing"] = "20 ms pump muscle pulses start at recorded neural spike offsets."
        if config.get("native_labellar_inlet"):
            labels["pharyngeal_inlet"] = (
                "Suction requires a wetted labellar opening at both step edges. Each serving "
                "depletes only after verified contact and liquid swallowed from that serving."
            )
        if config.get("native_labellar_surface_contact"):
            labels["labellar_contact"] = (
                "Liquid touches either articulated lobe within the physical food film. "
                "Surface contact drives labellar taste and is required across both step edges for feeding."
            )
        if "vision" in labels["senses"]:
            labels["vision_encoding"] = (
                "Mapped MaleCNS lamina with cell-type temporal filters and clipped contrast rates"
                if config.get("native_lamina_temporal")
                else "Mapped MaleCNS lamina at lamina_rest_hz x clipped local dark contrast "
                     "scaled by lamina_gain, without tonic drive"
            )
    if wind_mode:
        labels |= {
            "steering_rule": "Alvarez-Salvado et al. 2018 walking model (authors code and "
            "fitted parameters) on the mean odor of both antennae; hand-made heading-to-drive "
            "rule ("
            + str(config.get("wind_translator", "proportional"))
            + ")"
            + ("; the brain receives the senses but does not steer" if brain_mode else ""),
            "forward_drive": "model ground speed / 6 mm/s x wind_base_drive",
        }
    config = dict(
        config,
        **labels,
        odor_model=(
            "wind tunnel after Alvarez-Salvado et al. 2018: steady wind, one odor pulse "
            "everywhere (plume.WindTunnel)"
            if config.get("navigation") == "tunnel"
            else "puff plume carried by wind "
            + (
                f"toward {float(config['wind_to_deg']):g} deg in world coordinates"
                if "wind_to_deg" in config
                else "from the first food toward the start"
            )
            + " (hand-set parameters, Farrell/PomPy-style); only the current food releases odor"
            if plume_mode
            else "static 1/(1+(d/L)^2) field per food patch; no plume physics"
            + (
                "; confined to a cloud with a logistic edge (odor_cloud_radius_mm, "
                "odor_cloud_edge_mm)"
                if "odor_cloud_radius_mm" in config
                else ""
            )
        ),
        timing=STEERING_TIMING,
    )
    if neural_control:
        config["native_motor_timing"] = "next_window"
        config["timing"] = "sense at t; neural motor commands apply over [t+dt,t+2dt)"
    saved = load_checkpoint(config["resume_from"], config) if config.get("resume_from") else None
    if saved is not None and saved["settings"] != _settings(config):
        config.pop("native_motor_timing")
        config["timing"] = STEERING_TIMING
    causal_motors = config.get("native_motor_timing") == "next_window"
    timed_pump = config.get("native_pharyngeal_spike_timing", False)
    dt = config["coupling_s"]
    reflected_strides = None
    if config.get("reflected_stride_turns"):
        from .stride_geometry import fit_reflected_strides

        with FlyGymBody() as calibration_body:
            reflected_strides = fit_reflected_strides(calibration_body)
    recorder = RunRecorder(output, config)
    rows, found = [], []
    start = time.perf_counter()
    try:
        if config.get("connectome") == "malecns-v1.0":
            from .brain import malecns

            circuit = malecns.circuit(malecns.annotations(dataset))
        else:
            circuit = (
                json.loads(Path(config["circuit"]).read_text(encoding="utf-8"))
                if brain_mode
                else None
            )
        parts = make_parts(config, dataset, circuit, plume_mode)
        brain = None
        if brain_mode:
            needed = [i for r in parts.readouts for i in r.readout_ids]
            brain, circuit = make_brain(config, dataset, extra_readouts=needed)
            check_readouts(parts.readouts, brain.readout_ids)
            write_json(output / "circuit.json", circuit)
        brain_eats = config.get("eating_rule", "reach") == "brain"
        chooser = BehaviourChooser(
            BrainEating(config["eat_s"], stops_walk=not neural_control)
            if brain_eats
            else ReachEating(config["reach_mm"], config["eat_s"], bool(config.get("leg_taste"))),
            config["base_drive"],
            config["max_reverse"],
            brake=make_brake(config),
            forward_only_turns=bool(config.get("forward_only_turns")),
            reflected_stride_turns=bool(config.get("reflected_stride_turns")),
            preserve_forward=neural_control,
            stationary_yaw_curve=config.get("native_stationary_yaw_curve"),
        )
        extra = [chooser.brake] if chooser.brake is not None else []
        from .proboscis import make_leg_drive, make_mouth_aim

        leg_drive = make_leg_drive(config)
        if leg_drive is not None:
            extra.append(leg_drive)
        mouth_aim = make_mouth_aim(config)
        if mouth_aim is not None:
            extra.append(mouth_aim)
        if tarsal_approach is not None:
            extra.append(tarsal_approach)
        behavior_parts = [chooser.eat_rule] if neural_control else [chooser.eat_rule, chooser]
        ledger_rows = ledger([*parts.all(), *behavior_parts, *extra]) + [
            {"part": "world", "kind": p.kind, "what": p.what, "source": p.source}
            for p in world_ledger(config, plume_mode, wind_mode)
        ]
        write_json(output / "parts.json", ledger_rows)
        eyes = parts.needs_eyes
        marks = [(f.x_mm, f.y_mm, f.radius_mm) for f in foods] if eyes else None
        neural_neck_pitch = config.get("neural_neck_pitch", False)
        mouth_options = (
            {"labellar_floor_contact": True} if config.get("native_labellar_floor_contact") else {}
        )
        labellar_abduction = bool(config.get("native_labellar_abduction"))
        labellar_inlet = bool(config.get("native_labellar_inlet"))
        if labellar_abduction:
            mouth_options["labellar_abduction"] = True
        if config.get("native_labellar_inertial_partition"):
            mouth_options["labellar_inertial_partition"] = True
        with (body_factory or FlyGymBody)(
            seed=config["seed"],
            render=config["video"],
            vision=eyes,
            food_marks=marks,
            proboscis=bool(config.get("proboscis")),
            head_aim=mouth_aim is not None or neural_neck_pitch,
            anatomical_hinge=bool(config.get("proboscis_anatomical_hinge")),
            spawn_yaw_deg=float(config.get("spawn_yaw_deg", 0.0)),
            reflected_stride_curves=reflected_strides,
            **mouth_options,
        ) as body:
            if parts.leg_sense is not None:
                body.enable_leg_sampling()
            if replay is not None:
                replay.attach(body)
            for part in parts.all():
                attach(part, brain, body)
            primary = parts.steering if brain_mode else parts.handmade
            groom_pending = 0.0
            last_signals = {}
            feeding_rest = {
                "proboscis": 0.0, "labellar_abduction": (0.0, 0.0), "neck_pitch_rad": 0.0,
                "pharyngeal_fill": False, "pharyngeal_empty": False,
                "pharyngeal_spike_offsets_s": ((), ()),
            }
            last_mouth_on = None  # labellum on the target food in the last step (None: no sense)
            pending_meal = None
            pharynx = CibarialPump() if config.get("native_pharyngeal_transport") else None
            wind_to = (
                math.radians(float(config["wind_to_deg"]))
                if "wind_to_deg" in config
                else wind_to_rad(foods)
            )
            leg_taste = brain_mode and bool(config.get("leg_taste") or "leg_sugar_ids" in circuit)
            plume = make_plume(config, foods[0], wind_to, 0) if plume_mode else None
            navigator = (
                WindNavigator(
                    plume.upwind_rad,
                    seed=config["seed"] + 1000,
                    base_drive=float(config["wind_base_drive"]),
                    max_reverse=config["max_reverse"],
                    translator=config.get("wind_translator", "proportional"),
                )
                if wind_mode
                else None
            )
            setup_s = time.perf_counter() - start
            initial = body.observe()
            target, pending = 0, (0.0, 0.0)
            first, prior_loop_wall_s = 0, 0.0
            if saved is not None:
                # Continue a saved run exactly: same settings, every changing state restored.
                import mujoco

                first, rows, found = saved["next_index"], saved["rows"], saved["found"]
                if remaining is not None:
                    for event in found:
                        remaining[event["food"]] -= 1
                for row in rows:
                    recorder.append(row)
                    if replay is not None:
                        replay.rows.append(row)
                target, chooser = saved["target"], saved["chooser"]
                if target >= len(foods):
                    raise ValueError("this run already found every food; nothing to continue")
                pending, groom_pending = saved["pending"], saved["groom_pending"]
                last_signals = saved["last_signals"]
                last_mouth_on = saved.get("last_mouth_on")
                tarsal_approach = saved.get("tarsal_approach")
                pending_meal = saved.get("pending_meal")
                if pharynx is not None:
                    pharynx = saved["pharynx"]
                initial, prior_loop_wall_s = saved["initial"], saved["loop_wall_s"]
                plume, navigator, parts = saved["plume"], saved["navigator"], saved["parts"]
                primary = parts.steering if brain_mode else parts.handmade
                if brain_mode:
                    brain.set_state(saved["brain"])
                mujoco.mj_copyData(body.sim.mj_data, body.sim.mj_model, saved["mj_data"])
                body._steps, body.sim._curr_step = saved["body_steps"], saved["sim_step"]
                body.controller = saved["controller"]
            if pharynx is not None:
                labellum = next(sense for sense in parts.senses if sense.name == "labellum_taste")
            loop_start = time.perf_counter()
            for idx in range(first, round(config["max_duration_s"] / dt)):
                t = idx * dt
                available = remaining is None or remaining[target] > 0
                if marks:
                    body.show_food(target if available else None)
                obs = body.observe()
                food = foods[target]
                what = food_tastant(food, config.get("tastant", "sugar"))
                if plume is not None and (available or isinstance(plume, PuffPlume)):
                    left = plume.concentration(obs.antenna_left_mm)
                    right = plume.concentration(obs.antenna_right_mm)
                    if config.get("same_odor_both_antennae"):  # control: no side information
                        left = right = (left + right) / 2
                    if config.get("swap_antennae"):  # control: the smell side reversed
                        left, right = right, left
                    cap = config.get("odor_level_cap")
                    if cap is not None and (left + right) / 2 > cap:
                        # diagnostic only: strong odor scaled down to a mid-range level, the
                        # left/right ratio kept (what gain control would do; not a model part)
                        k = cap / ((left + right) / 2)
                        left, right = left * k, right * k
                elif available:
                    cloud = (config.get("odor_cloud_radius_mm"), config.get("odor_cloud_edge_mm"))
                    left = odor_intensity(
                        obs.antenna_left_mm, food, config["odor_length_mm"], *cloud
                    )
                    right = odor_intensity(
                        obs.antenna_right_mm, food, config["odor_length_mm"], *cloud
                    )
                else:
                    left = right = 0.0
                if config.get("odor_blind"):  # leave wind and contact sensing active
                    left = right = 0.0
                head = np.mean([obs.antenna_left_mm, obs.antenna_right_mm], axis=0)
                distance = math.dist(head[:2], (food.x_mm, food.y_mm))
                feet_on = []
                if (
                    leg_taste
                    or chooser.brake is not None
                    or leg_drive is not None
                    or mouth_aim is not None
                    or tarsal_approach is not None
                    or config.get("record_feet_on_food")  # recorded only, changes nothing
                ):
                    # Feet standing inside the food patch (the fly tastes with its feet).
                    from .physics import FEET

                    feet = body.feet_mm()
                    inside = np.hypot(feet[:, 0] - food.x_mm, feet[:, 1] - food.y_mm)
                    on = available & (inside <= food.radius_mm) & (feet[:, 2] <= FOOT_GROUND_MM)
                    feet_on = [FEET[i] for i in np.flatnonzero(on)]
                if tarsal_approach is not None:
                    tarsal_approach.feel(
                        t,
                        obs.position_mm,
                        obs.yaw_rad,
                        feet[on, :2],
                        what in ("sugar", "both"),
                    )
                by_foot = leg_taste and bool(feet_on) and distance > config["reach_mm"]
                if available and chooser.start_eating(
                    t, distance, feet_on if leg_taste else [], last_signals, last_mouth_on
                ):
                    # Foot contact starting the meal is a stand-in: in the fly, leg sugar
                    # neurons stop walking and start feeding through the nerve cord, which
                    # the brain-only data lacks (runs/leg-taste-screen: LgAG -> MN9 = 0 Hz).
                    event = {
                        "food": target,
                        "time_s": t,
                        "distance_mm": distance,
                        "by": "brain" if brain_eats else "foot" if by_foot else "head",
                        "feet_on_food": feet_on,
                    }
                    if verified_contact:
                        pending_meal = event
                        if labellar_inlet:
                            pending_meal.update(wet_windows=0, swallowed_from_serving=0.0)
                    else:
                        found.append(event)
                eating = chooser.eating
                chooser.feel(t, feet_on, what)
                if leg_drive is not None:
                    leg_drive.feel(t, feet_on, what)
                if mouth_aim is not None:
                    from .physics import FEET

                    spots = {f: tuple(feet[FEET.index(f)][:2]) for f in feet_on}
                    mouth_aim.feel(
                        t,
                        spots,
                        what,
                        head,
                        obs.yaw_rad,
                    )
                    body.set_aim(*mouth_aim.angles())
                ctx = StepContext(
                    t,
                    dt,
                    obs,
                    body,
                    food,
                    (left, right),
                    plume.wind_from_rad if plume is not None else None,
                    eating,
                    {
                        "feet_on_food": feet_on,
                        "sweet_feet": feet_on if what in ("sugar", "both") else [],
                        "food_available": available,
                        "walking_drive": 0.0 if groom_pending > 0 else sum(pending) / 2,
                        "tarsal_feeding_bearing": (
                            None if tarsal_approach is None else tarsal_approach.bearing
                        ),
                    },
                )
                if pharynx is not None:
                    ctx.extra["cibarial_chamber_fraction"] = pharynx.chamber
                signals, rates = {}, {}
                if brain_mode:  # senses -> brain -> readouts, every step (also while eating)
                    stimulus = merge_stimuli(
                        [(s.name, s.stimulus(ctx)) for s in parts.senses], exclusive=("smell",)
                    )
                    if verified_contact:
                        sweet_contact = ctx.extra["labellum_on_food"] and what in ("sugar", "both")
                        if tarsal_approach is not None:
                            tarsal_approach.taste(t, sweet_contact)
                        if eating and not sweet_contact:
                            eating = ctx.eating = False
                            chooser.eating_until = pending_meal = None
                    rates = brain.step(dt, stimulus)
                    if replay is not None:
                        replay.record_brain(brain)
                    seen = ReadoutContext(
                        t, dt, eating and not neural_control, brain.last_spike_counts,
                        brain.last_spike_times_s if timed_pump else {},
                    )
                    signals = collect_signals(parts.readouts, rates, seen)
                    if neural_control and eating and not signals["eat"]:
                        eating = False
                        chooser.eating_until = pending_meal = None
                    if parts.dust is not None:  # grooming wipes the dust off
                        parts.dust.clear(signals["groom"], dt)
                holding = tarsal_approach is not None and tarsal_approach.holding(t)
                approaching = tarsal_approach is not None and tarsal_approach.bearing is not None
                if approaching:
                    signals["feeding_approach"] = True
                    signals["forward"] = tarsal_approach.forward
                feeding_motors = (last_signals or feeding_rest) if causal_motors else signals
                lower = config.get("lower_on_sugar")
                if lower and chooser.brake is not None:
                    # Stand-in (owner decision 2026-11-30): a fly stopped on sugar lowers its
                    # body (Thoma, Kobayashi, Tanimoto 2017 review; amount not published: set
                    # so the extended mouth reaches the floor, head about 0.91 mm up as in a
                    # feeding fly photographed side-on, McKellar et al. 2020 Fig 2A, rough).
                    body.set_lowering(
                        float(chooser.brake.active or holding or approaching),
                        float(lower["tibia_rad"]),
                        float(lower.get("tau_s", 0.15)),
                    )
                if getattr(
                    body, "proboscis", False
                ):  # the brain's motor neurons move the mouthpart
                    brain_ext = (
                        feeding_motors["proboscis"] if neural_control else signals.get("proboscis", 0.0)
                    )
                    extension = (
                        leg_drive.extension(brain_ext) if leg_drive is not None else brain_ext
                    )
                    if holding or approaching:
                        extension = max(extension, leg_drive.level)
                    body.set_proboscis(extension)
                if labellar_abduction:
                    abduction = feeding_motors["labellar_abduction"]
                    body.set_labellar_abduction(abduction)
                if neural_neck_pitch:
                    body.set_aim(0.0, feeding_motors["neck_pitch_rad"], 0.0)
                # Behaviour chooser (hand-made priority): eat > groom > walk.
                if neural_control:
                    if "forward" not in signals or "turn_delta" not in signals:
                        raise RuntimeError(
                            "neural motor output must include both speed and steering"
                        )
                    decided = chooser.walk(
                        {"forward": signals["forward"], "turn_delta": signals["turn_delta"]}
                    )
                    contrast = odor_contrast(left, right)
                elif eating or holding:
                    decided, contrast = (0.0, 0.0), 0.0
                elif navigator is not None:
                    decided, _ = navigator.drive(model_odor * (left + right) / 2, obs.yaw_rad, dt)
                    contrast = odor_contrast(left, right)
                elif brain_mode:
                    decided = chooser.walk(signals)
                    contrast = odor_contrast(left, right)
                else:
                    decided, contrast = parts.handmade.drive(left, right, dt)
                inlet_start = body.labellar_inlet_geometry() if labellar_inlet else None
                if groom_pending > 0 and not eating:
                    body.advance_command(
                        dt, MotorCommand(behavior="groom", groom_strength=groom_pending)
                    )
                else:
                    body.advance(dt, pending)
                if parts.leg_sense is not None:
                    parts.leg_sense.sample_body(body)
                grooming = groom_pending > 0 and not eating
                groom_pending = signals.get("groom", groom_pending)
                row = {
                    **asdict(body.observe()),
                    "input_time_s": t,
                    "food_index": target,
                    "food_mm": [food.x_mm, food.y_mm],
                    "distance_to_food_mm": distance,
                    "odor": [left, right],
                    "odor_contrast": contrast,
                    "filtered_contrast": primary.filtered,
                    "eating": eating,
                    "drive": list(pending),
                    "decided_drive": list(decided),
                    "touch": [0.0, 0.0],
                    "rates_hz": rates,
                    "spike_counts": brain.last_spike_counts if brain_mode else {},
                    "stimulus_rate_hz": [0.0, 0.0],
                    "steer_hz": [0.0, 0.0],
                    "behavior": "eat" if eating else "groom" if grooming else "seek",
                    "feet_on_food": feet_on,
                    "dust": 0.0,
                    "groom_strength": 0.0,
                }
                for part in [*parts.senses, *parts.readouts]:
                    row |= part.row()
                if labellar_abduction:
                    row["labella"] = {**body.labellar_pose(), "motor_activation": abduction}
                if pharynx is not None:
                    end_lobes = body.labellar_contact_geometry() if labellum.articulated_contact else None
                    end_contact, end_distance, end_height = labellum.physical_contact(body, food, lobes=end_lobes)
                    wet = ctx.extra["labellum_on_food"] and end_contact
                    fill = feeding_motors["pharyngeal_fill"]
                    empty = feeding_motors["pharyngeal_empty"]
                    transport = {}
                    efforts = [(dt, fill, empty)]
                    if timed_pump:
                        fill_offsets, empty_offsets = feeding_motors["pharyngeal_spike_offsets_s"]
                        efforts = pharynx.spike_efforts(
                            dt, fill_offsets_s=fill_offsets, empty_offsets_s=empty_offsets, activation_s=dt,
                        )
                        transport = {"motor_spikes_s": brain.last_spike_times_s,
                                     "fill_active": any(filling for _, filling, _ in efforts)}
                    if labellar_inlet:
                        inlet_end = body.labellar_inlet_geometry()
                        inlet_wet = wet and all(
                            inlet_contacts_liquid(pose, (food.x_mm, food.y_mm), food.radius_mm, labellum.touch_height_mm)
                            for pose in (inlet_start, inlet_end)
                        )
                        swallowed = from_serving = 0.0
                        for duration, filling, emptying in efforts:
                            delivered, credited = pharynx.advance_for_serving(
                                duration, fill_effort=filling, empty_effort=emptying,
                                mouth_wet=inlet_wet, serving=target,
                            )
                            swallowed += delivered
                            from_serving += credited
                        bout_start = None
                        if eating and pending_meal is not None:
                            bout_start = pending_meal["time_s"]
                            pending_meal["wet_windows"] += wet
                            pending_meal["swallowed_from_serving"] += from_serving
                        transport |= {
                            "inlet_geometry_mm": {"start": inlet_start, "end": inlet_end},
                            "inlet_wet": inlet_wet,
                            "swallowed_from_serving": from_serving,
                            "bout_start_s": bout_start,
                        }
                    else:
                        swallowed = sum(pharynx.advance(duration, fill_effort=filling,
                                                       empty_effort=emptying, mouth_wet=wet)
                                        for duration, filling, emptying in efforts)
                    row["pharynx"] = {
                        "contact_geometry_mm": {
                            "start_distance": labellum.distance_mm,
                            "start_height": labellum.tip_height_mm,
                            "end_distance": end_distance,
                            "end_height": end_height,
                        },
                        "mouth_wet": wet,
                        "fill_effort": fill,
                        "empty_effort": empty,
                        "chamber": pharynx.chamber,
                        "liquid_in_chamber": pharynx.liquid_in_chamber,
                        "swallowed": swallowed,
                        **transport,
                    }
                    if labellum.articulated_contact:
                        row["pharynx"]["labellar_surfaces_mm"] = {
                            "start": labellum.contact_geometry_mm, "end": end_lobes,
                        }
                if neural_control:
                    row["proboscis_extension"] = round(body.proboscis_extension, 4)
                    row["neural_motor"] = {
                        key: signals[key] for key in ("forward", "turn_delta", "proboscis", "eat")
                    }
                    if labellar_abduction and causal_motors:
                        row["neural_motor"]["labellar_abduction"] = signals["labellar_abduction"]
                    if neural_neck_pitch:
                        row["neural_motor"]["neck_pitch_rad"] = signals["neck_pitch_rad"]
                        row["applied_neck_pitch_rad"] = body.neck_pitch_command_rad
                if chooser.brake is not None:
                    row |= chooser.brake.row()
                if config.get("lower_on_sugar"):
                    row["body_lowering"] = round(body.lowering, 3)
                if leg_drive is not None:
                    row |= leg_drive.row()
                if mouth_aim is not None:
                    row |= mouth_aim.row()
                if tarsal_approach is not None:
                    row |= tarsal_approach.row(t)
                if remaining is not None:
                    row["food_remaining_fraction"] = remaining[target] / portion
                    row["food_patches_finished"] = remaining.count(0)
                if plume is not None:
                    row |= {"wind_to_rad": wind_to, "puffs": np.round(plume.puffs, 3).tolist()}
                if navigator is not None:
                    row |= {
                        "model_on": navigator.on,
                        "model_off": navigator.off,
                        "model_speed_mm_s": navigator.speed_mm_s,
                        "model_turned": navigator.turned,
                        "model_error_deg": navigator.error_deg,
                    }
                recorder.append(row)
                rows.append(row)
                if replay is not None:
                    replay.rows.append(row)
                pending = decided
                last_signals = signals
                if "labellum_on_food" in ctx.extra:
                    last_mouth_on = bool(ctx.extra["labellum_on_food"])
                meal_ended = eating and chooser.finish_eating(t, dt, signals)
                if meal_ended and labellar_inlet:
                    meal_ended = (
                        pending_meal["wet_windows"] == math.ceil(round(config["eat_s"] / dt, 9))
                        and pending_meal["swallowed_from_serving"] > MIN_VERIFIED_SWALLOW
                    )
                    if not meal_ended:
                        pending_meal = None
                if meal_ended:
                    if not neural_control:
                        last_signals = {}  # legacy meal-cycle latch
                    if verified_contact:
                        found.append(pending_meal)
                        pending_meal = None
                    if remaining is not None:
                        remaining[target] -= 1
                        if (
                            remaining[target] == 0
                            and isinstance(plume, PuffPlume)
                            and (not neural_control or target + 1 == len(foods))
                        ):
                            plume.release_hz = 0
                advance_patch = (
                    not config.get("keep_last_patch") or target + 1 < len(foods)
                    if remaining is None
                    else remaining[target] == 0 and target + 1 < len(foods)
                )
                if meal_ended and advance_patch:
                    target += 1
                    if last_mouth_on is not None:
                        last_mouth_on = False  # the mouth is not on the next food yet
                    if not neural_control:
                        for part in [*parts.all(), chooser.eat_rule, *extra]:
                            part.reset()
                    if target == len(foods):
                        break
                    if plume is not None:
                        if neural_control:
                            plume.move_source((foods[target].x_mm, foods[target].y_mm))
                        else:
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
                        "chooser": chooser,
                        "pending": pending,
                        "groom_pending": groom_pending,
                        "last_signals": last_signals,
                        "last_mouth_on": last_mouth_on,
                        "tarsal_approach": tarsal_approach,
                        "pending_meal": pending_meal,
                        "pharynx": pharynx,
                        "initial": initial,
                        "loop_wall_s": loop_wall_s,
                        "plume": plume,
                        "navigator": navigator,
                        "parts": parts,
                        "brain": brain.get_state() if brain_mode else None,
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
        distinct_foods_found = len({event["food"] for event in found})
        metrics = {
            "simulated_s": simulated,
            "setup_wall_s": setup_s,
            "loop_wall_s": loop_wall_s,
            "real_time_factor": simulated / loop_wall_s,
            "foods": len(foods),
            "foods_found": distinct_foods_found,
            "found_events": found,
            "path_length_mm": float(np.sum(np.linalg.norm(np.diff(xy, axis=0), axis=1))),
            "displacement_mm": (np.asarray(final.position_mm) - initial.position_mm).tolist(),
            "upright_fraction": float(np.mean([r["upright_cosine"] > 0.5 for r in rows])),
            "yaw_change_rad": float(
                np.unwrap([initial.yaw_rad] + [r["yaw_rad"] for r in rows])[-1] - initial.yaw_rad
            ),
            "neural_computation": brain_mode,
            "success_definition": "head within reach_mm of every food patch before max_duration_s",
            "all_found": distinct_foods_found == len(foods),
        }
        if verified_contact:
            metrics |= {
                "success_definition": "brain feeding with continuous physical labellar sugar contact",
                "verified_meals": len(found),
                "foods_eaten": distinct_foods_found,
                "all_eaten": distinct_foods_found == len(foods),
            }
        if remaining is not None:
            metrics |= {
                "success_definition": "deplete each serving through verified, brain-triggered feeding",
                "food_bouts_remaining": remaining,
                "foods_eaten": remaining.count(0),
                "all_eaten": not any(remaining),
            }
        if pharynx is not None:
            metrics["pharyngeal_transport_chambers"] = {
                "aspirated": pharynx.aspirated,
                "swallowed": pharynx.swallowed,
            }
        if parts.feeding_ids:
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
        native_readout = {}
        if neural_control:
            pump = next(part for part in parts.readouts if part.name == "feeding")
            native_readout["pump_readout"] = {
                "ids": pump.readout_ids,
                "window_s": pump.window_s,
                "threshold": pump.threshold,
            }
            native_readout["speed_readout"] = {"ids": parts.speed.readout_ids}
            native_readout["steering_readout"] = {
                "steering_ids": parts.steering.steering_ids,
                "motor_ids": parts.steering.ids,
            }
        if pharynx is not None:
            muscles = next(part for part in parts.readouts if part.name == "pharyngeal_motors")
            native_readout["pharyngeal_motors"] = {
                "fill_ids": muscles.fill_ids,
                "empty_ids": muscles.empty_ids,
                "fill_time_s": pharynx.fill_time_s,
                "empty_time_s": pharynx.empty_time_s,
            }
            if timed_pump:
                native_readout["pharyngeal_motors"]["spike_step_s"] = brain.dt_s
                native_readout["pharyngeal_motors"]["activation_s"] = dt
        recorder.finish(
            metrics,
            brain=brain.metadata if brain_mode else None,
            parts=ledger_rows,
            initial_yaw_rad=initial.yaw_rad,
            **native_readout,
        )
        return metrics
    finally:
        for part in parts.all() if "parts" in locals() else []:
            close(part)
        recorder.close()
