"""Manually designed encoding/decoding. These mappings are not recovered circuits."""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from .interfaces import MotorCommand, Observation


def _check_ids(ids: Sequence[str]) -> tuple[str, ...]:
    result = tuple(ids)
    if not result or any(not isinstance(i, str) or not i.isdecimal() for i in result):
        raise ValueError("A nonempty population of exact decimal string neuron IDs is required")
    if len(set(result)) != len(result):
        raise ValueError("Population contains duplicate neuron IDs")
    return result


@dataclass
class TouchEncoder:
    left_ids: Sequence[str]
    right_ids: Sequence[str]
    rate_hz: float = 150.0

    def __post_init__(self):
        self.left_ids = _check_ids(self.left_ids)
        self.right_ids = _check_ids(self.right_ids)
        if set(self.left_ids) & set(self.right_ids):
            raise ValueError("Sensory populations must be disjoint")
        if not math.isfinite(self.rate_hz) or self.rate_hz <= 0:
            raise ValueError("rate_hz must be finite and positive")

    def encode(self, observation: Observation) -> dict[str, float]:
        result = {}
        for ids, touch in (
            (self.left_ids, observation.touch_left),
            (self.right_ids, observation.touch_right),
        ):
            if not math.isfinite(touch) or not 0 <= touch <= 1:
                raise ValueError("Touch signals must be finite values in [0, 1]")
            result.update({i: touch * self.rate_hz for i in ids})
        return result


@dataclass
class RateMotorDecoder:
    """Engineering rate→CPG mapping; requires bilateral locomotor readout IDs.

    Zero rates produce zero drive. There is no hidden tonic walking drive and
    this object has no access to touch or the stimulus schedule.
    """

    left_ids: Sequence[str]
    right_ids: Sequence[str]
    scale_hz: float = 100.0
    max_drive: float = 1.2

    def __post_init__(self):
        self.left_ids = _check_ids(self.left_ids)
        self.right_ids = _check_ids(self.right_ids)
        if set(self.left_ids) & set(self.right_ids):
            raise ValueError("Decoder populations must be disjoint")
        if not math.isfinite(self.scale_hz) or self.scale_hz <= 0:
            raise ValueError("scale_hz must be finite and positive")
        if not math.isfinite(self.max_drive) or not 0 < self.max_drive <= 1.5:
            raise ValueError("max_drive must be in (0, 1.5]")

    def decode(self, rates_hz: Mapping[str, float], duration_s: float) -> MotorCommand:
        if not math.isfinite(duration_s) or duration_s <= 0:
            raise ValueError("duration_s must be finite and positive")
        drives = []
        for ids in (self.left_ids, self.right_ids):
            if any(i not in rates_hz for i in ids):
                raise ValueError("Missing required neural readout ID")
            rates = [rates_hz[i] for i in ids]
            if any(not math.isfinite(r) or r < 0 for r in rates):
                raise ValueError("Firing rates must be finite and nonnegative")
            drives.append(min(self.max_drive, sum(rates) / len(rates) / self.scale_hz))
        return MotorCommand(*drives, behavior="walk" if max(drives) > 0 else "hold")


@dataclass
class PopulationEncoder:
    """Touch intensity drives a documented population, without inventing lateral roles."""

    input_ids: Sequence[str]
    rate_hz: float = 200.0

    def __post_init__(self):
        self.input_ids = _check_ids(self.input_ids)
        if not math.isfinite(self.rate_hz) or not 0 < self.rate_hz <= 10000:
            raise ValueError("rate_hz must be in (0, 10000]")

    def encode(self, observation: Observation) -> dict[str, float]:
        touch = (observation.touch_left, observation.touch_right)
        if any(not math.isfinite(v) or not 0 <= v <= 1 for v in touch):
            raise ValueError("Touch must be finite and normalized")
        return {i: max(touch) * self.rate_hz for i in self.input_ids}


@dataclass
class GroomingDecoder:
    """Manually filter aDN rates and gate a hand-designed foreleg motion proxy."""

    readout_ids: Sequence[str]
    threshold_hz: float = 5.0
    scale_hz: float = 20.0
    tau_s: float = 0.05
    filtered_hz: float = 0.0

    def __post_init__(self):
        self.readout_ids = _check_ids(self.readout_ids)
        if any(
            not math.isfinite(v) or v <= 0 for v in (self.threshold_hz, self.scale_hz, self.tau_s)
        ):
            raise ValueError("Decoder thresholds and time constants must be finite and positive")

    def decode(self, rates_hz: Mapping[str, float], duration_s: float) -> MotorCommand:
        if not math.isfinite(duration_s) or duration_s <= 0:
            raise ValueError("duration_s must be positive")
        if any(i not in rates_hz for i in self.readout_ids):
            raise ValueError("Missing grooming descending-neuron readout")
        rates = [rates_hz[i] for i in self.readout_ids]
        if any(not math.isfinite(r) or r < 0 for r in rates):
            raise ValueError("Firing rates must be finite and nonnegative")
        alpha = -math.expm1(-duration_s / self.tau_s)
        self.filtered_hz += alpha * (sum(rates) / len(rates) - self.filtered_hz)
        strength = max(0.0, min(1.0, (self.filtered_hz - self.threshold_hz) / self.scale_hz))
        return MotorCommand(behavior="groom" if strength > 0 else "hold", groom_strength=strength)


@dataclass
class AntennaProbe:
    """World-space geometric tactile proxy, not MuJoCo contact force or JON transduction.

    A probe is enabled on a timed interval. Its distance to the actual moving
    left antenna modulates touch, providing body-dependent feedback. No lateral
    neural interpretation is attached to stimulating the CE population.
    """

    center_mm: tuple[float, float, float]
    radius_mm: float
    onset_s: float
    offset_s: float

    def __post_init__(self):
        if (
            len(self.center_mm) != 3
            or not all(math.isfinite(x) for x in self.center_mm)
            or not math.isfinite(self.radius_mm)
            or self.radius_mm <= 0
            or not 0 <= self.onset_s < self.offset_s
            or not math.isfinite(self.offset_s)
        ):
            raise ValueError("Invalid probe geometry or event interval")

    def observe(self, obs: Observation) -> Observation:
        if obs.antenna_left_mm is None:
            raise ValueError("Body does not provide antenna position for closed-loop sensing")
        distance = math.dist(obs.antenna_left_mm, self.center_mm)
        if not math.isfinite(distance):
            raise ValueError("Nonfinite antenna position")
        intensity = max(0.0, 1.0 - distance / self.radius_mm)
        active = self.onset_s <= obs.time_s < self.offset_s
        return replace(obs, touch_left=intensity if active else 0.0, touch_right=0.0)
