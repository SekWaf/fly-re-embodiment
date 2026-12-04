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
    name = "pharyngeal_motors"
    provenance = Provenance(
        "brain",
        "MN12 spike presence drives expansion and MN11 spike presence drives compression "
        "for one 20 ms window at unit effort",
        "doi:10.7554/eLife.88614 (muscle actions); window effort is a model assumption",
    )

    def __post_init__(self):
        if not self.fill_ids or not self.empty_ids or set(self.fill_ids) & set(self.empty_ids):
            raise ValueError("Pharyngeal transport requires distinct fill and empty motor groups")

    @property
    def readout_ids(self) -> list[str]:
        return [*self.fill_ids, *self.empty_ids]

    def read(self, _rates, ctx):
        return {
            "pharyngeal_fill": any(ctx.spike_counts.get(cell, 0) > 0 for cell in self.fill_ids),
            "pharyngeal_empty": any(ctx.spike_counts.get(cell, 0) > 0 for cell in self.empty_ids),
        }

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

    def advance_spikes(self, dt, *, fill_offsets_s, empty_offsets_s, activation_s, mouth_wet):
        """Apply causal, saturating muscle pulses and carry their tails into the next step."""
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
        swallowed = 0.0
        for start, stop in pairwise(sorted(boundaries)):
            fill, empty = (any(on <= start < off for on, off in phase) for phase in phases)
            swallowed += self.advance(stop - start, fill_effort=fill, empty_effort=empty, mouth_wet=mouth_wet)
        self._fill_active_s, self._empty_active_s = (
            max((off - dt for _, off in phase if off > dt), default=0.0) for phase in phases
        )
        return swallowed
