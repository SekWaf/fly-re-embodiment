"""Reduced mechanics of the fly's cibarial pump.

MN12 expands the chamber and MN11 compresses it. Liquid can enter only
through a mouth in contact with liquid food. The model has no pump
oscillator or behavior decision. All volumes are fractions of the
maximum chamber displacement.
"""

import math
from dataclasses import dataclass, field
from itertools import pairwise

from .pipeline import Provenance

# Approximate wild-type means read from Qin et al. 2024, Fig. 1 supplement 1A–B.
# doi:10.7554/eLife.88614
FILL_TIME_S = 0.091
EMPTY_TIME_S = 0.054
PHARYNGEAL_STRETCH_TYPES = ("aPhM1", "aPhM2b", "aPhM5")
MIN_INLET_GAP_MM = 0.005  # development assumption for a clear opening in the reduced lips
MIN_VERIFIED_SWALLOW = 1e-12  # chamber volumes, tolerance for the recorded bout audit


def inlet_contacts_liquid(geometry, center_mm, radius_mm, liquid_height_mm):
    """Check the signed lip opening and the midpoint's contact with the local liquid film."""
    left, right = geometry["edges_mm"]
    axis = geometry["lateral_axis"]
    if (
        any(len(vector) != 3 or not all(math.isfinite(value) for value in vector)
            for vector in (left, right, axis))
        or not math.isclose(math.hypot(*axis), 1.0, rel_tol=0, abs_tol=1e-9)
    ):
        raise ValueError("Invalid labellar inlet geometry")
    gap = sum((a - b) * direction for a, b, direction in zip(left, right, axis, strict=True))
    x, y, z = ((a + b) * 0.5 for a, b in zip(left, right, strict=True))
    return (
        gap >= MIN_INLET_GAP_MM
        and 0 <= z <= liquid_height_mm
        and math.hypot(x - center_mm[0], y - center_mm[1]) <= radius_mm
    )


@dataclass
class PharyngealStretchSense:
    """Drive candidate mechanoreceptors from the current modeled chamber volume."""

    ids: tuple[str, ...]
    full_rate_hz: float
    name = "pharyngeal_stretch"
    rate_hz: float = field(default=0.0, init=False)

    def __post_init__(self):
        if not self.ids or len(set(self.ids)) != len(self.ids):
            raise ValueError("Pharyngeal stretch requires distinct receptor IDs")

    @property
    def provenance(self):
        return Provenance(
            "hand-made",
            f"Current cibarial volume fraction drives the mapped aPhN candidate cells up to "
            f"{self.full_rate_hz:g} Hz. The mapping and rate scale are development assumptions.",
            "Qin et al., doi:10.7554/eLife.88614 (mechanosensory feedback)",
        )

    def stimulus(self, ctx):
        self.rate_hz = self.full_rate_hz * ctx.extra["cibarial_chamber_fraction"]
        return dict.fromkeys(self.ids, self.rate_hz) if self.rate_hz else {}

    def row(self):
        return {"pharyngeal_stretch_rate_hz": self.rate_hz}

    def reset(self):
        self.rate_hz = 0.0


@dataclass(frozen=True)
class PharyngealMotorReadout:
    """Translate spikes in each 20 ms motor window into pump muscle effort."""

    fill_ids: tuple[str, ...]
    empty_ids: tuple[str, ...]
    spike_timing: bool = False
    name = "pharyngeal_motors"

    @property
    def provenance(self):
        timing = "for 20 ms after each spike" if self.spike_timing else "for the full 20 ms spike window"
        return Provenance(
            "brain", f"MN12 activity drives expansion and MN11 activity drives compression {timing} at unit effort",
            "doi:10.7554/eLife.88614 (muscle actions); pulse length and effort are model assumptions",
        )

    def __post_init__(self):
        if not self.fill_ids or not self.empty_ids or set(self.fill_ids) & set(self.empty_ids):
            raise ValueError("Pharyngeal transport requires distinct fill and empty motor groups")

    @property
    def readout_ids(self) -> list[str]:
        return [*self.fill_ids, *self.empty_ids]

    def attach(self, brain, _body):
        if self.spike_timing:
            brain.watch_spike_times(self.readout_ids)

    def read(self, _rates, ctx):
        signals = {
            "pharyngeal_fill": any(ctx.spike_counts.get(cell, 0) > 0 for cell in self.fill_ids),
            "pharyngeal_empty": any(ctx.spike_counts.get(cell, 0) > 0 for cell in self.empty_ids),
        }
        if self.spike_timing:
            signals["pharyngeal_spike_offsets_s"] = tuple(
                tuple(sorted({offset for cell in group for offset in ctx.spike_times_s[cell]}))
                for group in (self.fill_ids, self.empty_ids)
            )
        return signals

    def row(self):
        return {}

    def reset(self):
        pass


@dataclass
class CibarialPump:
    """Conserve aspirated liquid while motor effort changes the chamber volume."""

    fill_time_s: float = FILL_TIME_S
    empty_time_s: float = EMPTY_TIME_S
    chamber: float = field(default=0.0, init=False)
    liquid_in_chamber: float = field(default=0.0, init=False)
    aspirated: float = field(default=0.0, init=False)
    swallowed: float = field(default=0.0, init=False)
    _fill_active_s: float = field(default=0.0, init=False)
    _empty_active_s: float = field(default=0.0, init=False)
    _liquid_by_serving: dict[int, float] = field(default_factory=dict, init=False, repr=False)

    def __post_init__(self):
        if not all(
            math.isfinite(value) and value > 0 for value in (self.fill_time_s, self.empty_time_s)
        ):
            raise ValueError("Pump stroke times must be positive and finite")

    def advance(self, dt, *, fill_effort, empty_effort, mouth_wet):
        """Apply muscle efforts in [0, 1] and return newly swallowed liquid."""
        if not math.isfinite(dt) or dt <= 0:
            raise ValueError("Pump timestep must be positive and finite")
        if not (0 <= fill_effort <= 1 and 0 <= empty_effort <= 1):
            raise ValueError("Pump muscle efforts must be in [0, 1]")

        movement = dt * (fill_effort / self.fill_time_s - empty_effort / self.empty_time_s)
        volume = min(1.0, max(0.0, self.chamber + movement))
        change = volume - self.chamber
        swallowed = 0.0
        if change > 0 and mouth_wet:
            self.liquid_in_chamber += change
            self.aspirated += change
        elif change < 0:
            # Fluid and air leave in proportion to the current chamber contents.
            swallowed = self.liquid_in_chamber * (-change / self.chamber)
            self.liquid_in_chamber -= swallowed
            self.swallowed += swallowed
        self.chamber = volume
        return swallowed

    def advance_for_serving(self, dt, *, fill_effort, empty_effort, mouth_wet, serving):
        """Advance the chamber and attribute mixed fluid to the serving it came from."""
        previous_liquid, previous_intake = self.liquid_in_chamber, self.aspirated
        swallowed = self.advance(dt, fill_effort=fill_effort, empty_effort=empty_effort, mouth_wet=mouth_wet)
        swallowed_current = 0.0
        if swallowed:
            fraction = swallowed / previous_liquid
            swallowed_current = self._liquid_by_serving.get(serving, 0.0) * fraction
            self._liquid_by_serving = {
                source: amount * (1.0 - fraction)
                for source, amount in self._liquid_by_serving.items()
                if fraction < 1.0
            }
        drawn = self.aspirated - previous_intake
        if drawn:
            self._liquid_by_serving[serving] = self._liquid_by_serving.get(serving, 0.0) + drawn
        return swallowed, swallowed_current

    def spike_efforts(self, dt, *, fill_offsets_s, empty_offsets_s, activation_s):
        """Return successive (duration, fill, empty) efforts and carry pulse tails forward."""
        if not all(math.isfinite(value) and value > 0 for value in (dt, activation_s)):
            raise ValueError("Pump step and motor activation must be positive and finite")
        phases = []
        for offsets, tail in ((fill_offsets_s, self._fill_active_s), (empty_offsets_s, self._empty_active_s)):
            intervals = [(0.0, tail)] if tail > 0 else []
            for onset in offsets:
                if not math.isfinite(onset) or not 0 <= onset < dt:
                    raise ValueError("Motor spike time must lie inside the current pump step")
                intervals.append((onset, onset + activation_s))
            phases.append(intervals)

        boundaries = {0.0, dt}
        for phase in phases:
            boundaries.update(edge for interval in phase for edge in interval if 0 < edge < dt)
        efforts = []
        for start, stop in pairwise(sorted(boundaries)):
            fill, empty = (any(on <= start < off for on, off in phase) for phase in phases)
            efforts.append((stop - start, fill, empty))
        self._fill_active_s, self._empty_active_s = (
            max((off - dt for _, off in phase if off > dt), default=0.0) for phase in phases
        )
        return efforts

    def advance_spikes(self, dt, *, fill_offsets_s, empty_offsets_s, activation_s, mouth_wet):
        """Apply elapsed muscle effort without advancing over a future motor spike."""
        efforts = self.spike_efforts(dt, fill_offsets_s=fill_offsets_s, empty_offsets_s=empty_offsets_s,
                                    activation_s=activation_s)
        return sum(self.advance(duration, fill_effort=fill, empty_effort=empty, mouth_wet=mouth_wet)
                   for duration, fill, empty in efforts)
