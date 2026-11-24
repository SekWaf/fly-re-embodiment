"""Food search toward static odor sources, steered by a hand-made rule or by the brain.

Each food patch has a static odor field; the two simulated antennae sample it.
``steering = "handmade"`` turns FlyGym's walking controller toward the stronger
side with a written rule and simulates no neurons: the engineering baseline.
``steering = "brain"`` drives identified vinegar-odor receptor neurons of each
antenna, runs the whole FlyWire v783 LIF brain, and steers from the left-minus-right
rate of the DNa01/DNa02 descending neurons. Its odor-to-spike encoder, spike-to-turn
decoder and forward walking drive are hand-designed. Nothing here is odor-plume
physics, measured receptor physiology or a claim about how real flies navigate.
"""

import json
import math
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from .recording import RunRecorder, plot_trace, write_json

DEFAULT_DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"


@dataclass(frozen=True)
class FoodPatch:
    x_mm: float
    y_mm: float
    radius_mm: float = 0.8


def odor_intensity(point_mm, food: FoodPatch, length_mm: float) -> float:
    """Static odor model: 1 at the food centre, falling as 1 / (1 + (d / length)^2)."""
    distance = math.dist(point_mm[:2], (food.x_mm, food.y_mm))
    return 1.0 / (1.0 + (distance / length_mm) ** 2)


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

    def encode(self, intensity: float) -> float:
        if not math.isfinite(intensity) or intensity < 0:
            raise ValueError("Odor intensity must be finite and nonnegative")
        if intensity == 0:
            return 0.0
        return self.rate_max_hz * min(1.0, max(0.0, 1 + math.log10(intensity) / 3))

    def reset(self):
        self.filtered = 0.0

    def drive(self, left: float, right: float, dt: float) -> tuple[tuple[float, float], float]:
        self.stimulus_hz = [self.encode(left), self.encode(right)]
        stimulus = dict.fromkeys(self.input_ids["left"], self.stimulus_hz[0])
        stimulus.update(dict.fromkeys(self.input_ids["right"], self.stimulus_hz[1]))
        self.rates = self.brain.step(dt, stimulus)
        self.steer_hz = [
            sum(self.rates[i] for i in self.steering_ids[s]) for s in ("left", "right")
        ]
        difference = self.steer_hz[0] - self.steer_hz[1]
        self.filtered += -math.expm1(-dt / self.tau_s) * (difference - self.filtered)
        turn = math.tanh(self.filtered / self.scale_hz)
        inner = self.base_drive * (1 - (1 + self.max_reverse) * abs(turn))
        mean = (left + right) / 2
        contrast = (left - right) / mean if mean > 0 else 0.0  # reported only, not used
        if turn > 0:
            return (inner, self.base_drive), contrast
        return (self.base_drive, inner), contrast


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
    brain = FlyWireBrain(
        dataset,
        circuit["readout_ids"],
        seed=config["seed"],
        codegen_target=config.get("codegen_target", "numpy"),
    )
    steering = BrainOdorSteering(
        brain,
        circuit["input_ids"],
        circuit["steering_ids"],
        config["rate_max_hz"],
        config["steer_scale_hz"],
        config["base_drive"],
        config["max_reverse"],
        config["steer_tau_s"],
    )
    return steering, circuit


def validate_food_config(config: dict) -> list[FoodPatch]:
    foods = [FoodPatch(float(x), float(y)) for x, y in config["foods_mm"]]
    if not foods or not all(math.isfinite(v) for f in foods for v in (f.x_mm, f.y_mm)):
        raise ValueError("foods_mm must list at least one finite [x, y] position")
    keys = ["coupling_s", "max_duration_s", "odor_length_mm", "reach_mm", "eat_s"]
    if config.get("steering", "handmade") == "brain":
        keys += ["rate_max_hz", "steer_scale_hz", "steer_tau_s"]
    else:
        keys += ["contrast_tau_s"]
    for key in keys:
        if not math.isfinite(config[key]) or config[key] <= 0:
            raise ValueError(f"{key} must be finite and positive")
    coupling = config["coupling_s"]
    if not math.isclose(round(coupling / 0.0001) * 0.0001, coupling, abs_tol=1e-10):
        raise ValueError("coupling_s must align with the 0.1 ms physics step")
    return foods


def run_food_seeking(config: dict, output: Path, dataset: Path = DEFAULT_DATASET):
    """Walk to each food patch in turn; the next patch appears once one is eaten."""
    from .physics import FlyGymBody

    foods = validate_food_config(config)
    brain_mode = config.get("steering", "handmade") == "brain"
    if brain_mode:
        labels = {
            "mode": "food_brain_steering",
            "biological_connectivity": True,
            "neural_computation": True,
            "neural_scope": "full_brain",
            "steering_rule": "hand-designed decoder: filtered left-minus-right DNa01+DNa02 rate",
            "sensory_encoding": "hand-designed log-compressed odor intensity to Poisson drive",
            "forward_drive": "hand-set base_drive; oDN1/P9 readouts recorded, not used",
            "dataset_path": str(dataset),
        }
    else:
        labels = {
            "mode": "food_handmade_steering",
            "biological_connectivity": False,
            "neural_computation": False,
            "steering_rule": "hand-designed bilateral odor contrast; not a recovered circuit",
        }
    config = dict(
        config,
        **labels,
        odor_model="static 1/(1+(d/L)^2) field per food patch; no plume physics",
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
        with FlyGymBody(seed=config["seed"], render=config["video"]) as body:
            setup_s = time.perf_counter() - start
            initial = body.observe()
            target, eating_until, pending = 0, None, (0.0, 0.0)
            loop_start = time.perf_counter()
            for idx in range(round(config["max_duration_s"] / dt)):
                t = idx * dt
                obs = body.observe()
                food = foods[target]
                left = odor_intensity(obs.antenna_left_mm, food, config["odor_length_mm"])
                right = odor_intensity(obs.antenna_right_mm, food, config["odor_length_mm"])
                head = np.mean([obs.antenna_left_mm, obs.antenna_right_mm], axis=0)
                distance = math.dist(head[:2], (food.x_mm, food.y_mm))
                if eating_until is None and distance <= config["reach_mm"]:
                    eating_until = t + config["eat_s"]
                    found.append({"food": target, "time_s": t, "distance_mm": distance})
                eating = eating_until is not None
                if eating:
                    if getattr(steering, "steps_during_eating", False):
                        steering.drive(left, right, dt)  # keep the brain's clock running
                    decided, contrast = (0.0, 0.0), 0.0
                else:
                    decided, contrast = steering.drive(left, right, dt)
                body.advance(dt, pending)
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
                    "behavior": "eat" if eating else "seek",
                }
                recorder.append(row)
                rows.append(row)
                pending = decided
                if eating and t + dt >= eating_until - 1e-9:
                    target, eating_until = target + 1, None
                    steering.reset()
                    if target == len(foods):
                        break
            loop_wall_s = time.perf_counter() - loop_start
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
