"""Reduced mechanics of the fly's cibarial pump.

MN12 expands the chamber and MN11 compresses it. Liquid can enter only
through a mouth in contact with liquid food. The model has no pump
oscillator or behavior decision. All volumes are fractions of the
maximum chamber displacement.
"""

import math
from dataclasses import dataclass, field

# Approximate wild-type means read from Qin et al. 2024, Fig. 1 supplement 1A–B.
# doi:10.7554/eLife.88614
FILL_TIME_S = 0.091
EMPTY_TIME_S = 0.054


@dataclass
class CibarialPump:
    """Conserve aspirated liquid while motor effort changes the chamber volume."""

    fill_time_s: float = FILL_TIME_S
    empty_time_s: float = EMPTY_TIME_S
    chamber: float = field(default=0.0, init=False)
    liquid_in_chamber: float = field(default=0.0, init=False)
    aspirated: float = field(default=0.0, init=False)
    swallowed: float = field(default=0.0, init=False)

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
