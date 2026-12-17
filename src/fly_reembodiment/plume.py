"""Wind, a drifting odor plume, and a published walking-fly navigation model.

``PuffPlume`` releases odor puffs at a source; wind carries them downwind while a
slowly wandering crosswind component makes the plume meander, and each puff spreads
as it travels. The concentration at a point is the sum of Gaussian puffs, each
keeping its mass (peak falls as 1 / radius^2). The structure follows the filament
model of Farrell et al. 2002 as implemented in PomPy (Poisson puff release, linear
growth of the squared radius, advection by wind plus noise); every number here is
hand-set for a millimetre-scale arena, not fitted to a measured plume, except the wind
speed, which is the measured walking-plume main flow (150 mm/s, Demir et al. 2020).

``WindNavigator`` is the navigation model of Álvarez-Salvado et al. 2018 (eLife
7:e37815), transcribed from the authors' code (github.com/nagellab/
AlvarezSalvado_ElementaryTransformations, Code/navigation_model_vec.m) with their
fitted parameters ("MODEL FITTED PARAMETERS Alvarez-Salvado et al. 2018.txt"). Odor
is adapted and compressed, then filtered into an ON response (drives upwind turning
and speeds up walking) and an OFF response (after odor is lost: more turning, slower
walking). Random turns and a weak downwind bias act at all times. The model was
fitted at 50 Hz; ``dt`` must be a whole number of 20 ms samples.
"""

import math
from dataclasses import dataclass, field

import numpy as np

SAMPLE_S = 0.02  # the model's fitted sample time (50 Hz)


@dataclass
class PuffPlume:
    """Odor puffs released at ``source_mm`` and carried by wind toward ``wind_to_rad``."""

    source_mm: tuple
    wind_to_rad: float
    seed: int = 0
    # Measured walking-plume wind: 150 mm/s main flow (Demir et al. 2020, eLife 9:e57524, Fig. 1);
    # owner 2026-12-07 "Use the better wind speed" (was a hand-set 40 mm/s). Other numbers stay hand-set.
    wind_mm_s: float = 150.0
    release_hz: float = 60.0
    puff_radius_mm: float = 0.4
    spread_mm2_s: float = 30.0
    meander_mm_s: float = 15.0
    meander_tau_s: float = 0.5
    jitter_mm2_s: float = 0.16  # per-puff random spread (diffusion coefficient)
    max_downwind_mm: float = 40.0
    meander: float = 0.0
    puffs: np.ndarray = field(default_factory=lambda: np.zeros((0, 3)))  # x, y, r^2

    def __post_init__(self):
        values = (
            self.wind_mm_s,
            self.release_hz,
            self.puff_radius_mm,
            self.spread_mm2_s,
            self.meander_tau_s,
            self.max_downwind_mm,
        )
        if not all(math.isfinite(v) and v > 0 for v in values):
            raise ValueError("Plume parameters must be finite and positive")
        if not all(math.isfinite(v) and v >= 0 for v in (self.meander_mm_s, self.jitter_mm2_s)):
            raise ValueError("Plume noise must be finite and nonnegative")
        self.rng = np.random.default_rng(self.seed)
        self.down = np.array([math.cos(self.wind_to_rad), math.sin(self.wind_to_rad)])
        self.cross = np.array([-self.down[1], self.down[0]])
        self.source = np.asarray(self.source_mm[:2], dtype=float)

    @property
    def upwind_rad(self) -> float:
        return math.atan2(-self.down[1], -self.down[0])

    @property
    def wind_from_rad(self) -> float:
        """Direction the wind currently comes from, including the wandering crosswind."""
        velocity = self.wind_mm_s * self.down + self.meander * self.cross
        return math.atan2(-velocity[1], -velocity[0])

    def move_source(self, source_mm: tuple[float, float]) -> None:
        """Activate the next emitter without changing the in-flight puffs or wind state."""
        self.source_mm = source_mm
        self.source = np.asarray(source_mm, dtype=float)
        self._use_puff_age = True

    def step(self, dt: float) -> None:
        if not math.isfinite(dt) or dt <= 0:
            raise ValueError("dt must be finite and positive")
        a = math.exp(-dt / self.meander_tau_s)
        self.meander = a * self.meander + self.meander_mm_s * math.sqrt(1 - a * a) * (
            self.rng.standard_normal()
        )
        velocity = self.wind_mm_s * self.down + self.meander * self.cross
        if len(self.puffs):
            noise = self.rng.standard_normal((len(self.puffs), 2))
            self.puffs[:, :2] += velocity * dt + noise * math.sqrt(2 * self.jitter_mm2_s * dt)
            self.puffs[:, 2] += self.spread_mm2_s * dt
        new = self.rng.poisson(self.release_hz * dt)
        if new:
            # released at random moments within the step: moved and spread for their age only
            age = self.rng.random(new) * dt
            born = np.column_stack(
                [
                    self.source[0] + velocity[0] * age,
                    self.source[1] + velocity[1] * age,
                    self.puff_radius_mm**2 + self.spread_mm2_s * age,
                ]
            )
            self.puffs = np.vstack([self.puffs, born])
        if len(self.puffs):
            if getattr(self, "_use_puff_age", False):
                # Radius growth gives the elapsed age independently of the current emitter.
                max_age = self.max_downwind_mm / self.wind_mm_s
                keep = self.puffs[:, 2] <= self.puff_radius_mm**2 + self.spread_mm2_s * max_age
            else:
                keep = (self.puffs[:, :2] - self.source) @ self.down <= self.max_downwind_mm
            self.puffs = self.puffs[keep]

    def warm_up(self, seconds: float, dt: float) -> None:
        for _ in range(round(seconds / dt)):
            self.step(dt)

    def concentration(self, point_mm) -> float:
        """Sum of puffs; one puff at its release size gives 1 at its centre."""
        if not len(self.puffs):
            return 0.0
        d2 = np.sum((self.puffs[:, :2] - np.asarray(point_mm[:2], dtype=float)) ** 2, axis=1)
        r2 = self.puffs[:, 2]
        return float(np.sum(self.puff_radius_mm**2 / r2 * np.exp(-d2 / (2 * r2))))


@dataclass
class WindTunnel:
    """The walking-fly wind tunnel of Álvarez-Salvado et al. 2018 (eLife 7:e37815): steady
    laminar wind (11.9 cm/s, measured) and one odor pulse (10 s, measured) that fills the
    arena, rising and falling with time constants from the reported ~180 ms rise and
    ~220 ms fall (read as 10-90 % times: UNVERIFIED). Hand-made here: no walls (their chamber
    is 14 x 4 cm), the odor arrives everywhere at once (theirs reaches the far end up to
    ~1 s later), and the pulse ``level`` in the simulation's odor units.

    Same interface as ``PuffPlume`` (``concentration``, ``step``, ``upwind_rad``,
    ``wind_from_rad``, ``puffs``), so the loop and its wind sense use it unchanged."""

    wind_to_rad: float
    on_s: float = 10.0
    pulse_s: float = 10.0
    level: float = 1.0
    wind_mm_s: float = 119.0
    rise_s: float = 0.18
    fall_s: float = 0.22
    t: float = 0.0
    value: float = 0.0
    puffs: np.ndarray = field(default_factory=lambda: np.zeros((0, 3)))

    def __post_init__(self):
        for v in (self.wind_to_rad, self.on_s, self.pulse_s, self.level, self.wind_mm_s):
            if not math.isfinite(v):
                raise ValueError("wind tunnel settings must be finite")
        if self.pulse_s < 0 or self.level < 0 or self.rise_s <= 0 or self.fall_s <= 0:
            raise ValueError("pulse, level and rise/fall times must be positive")

    @property
    def upwind_rad(self) -> float:
        return math.atan2(-math.sin(self.wind_to_rad), -math.cos(self.wind_to_rad))

    @property
    def wind_from_rad(self) -> float:
        return self.upwind_rad

    @property
    def odor_on(self) -> bool:
        return self.on_s <= self.t < self.on_s + self.pulse_s

    def step(self, dt: float) -> None:
        if not math.isfinite(dt) or dt <= 0:
            raise ValueError("dt must be finite and positive")
        tau = (self.rise_s if self.odor_on else self.fall_s) / math.log(9.0)  # 10-90 % time
        goal = self.level if self.odor_on else 0.0
        self.value = goal + (self.value - goal) * math.exp(-dt / tau)
        self.t += dt

    def warm_up(self, seconds: float, dt: float) -> None:
        pass

    def concentration(self, point_mm) -> float:
        return float(self.value)


@dataclass
class WindNavigator:
    """Álvarez-Salvado et al. 2018 walking model; turns become a target heading that a
    hand-made rule turns into FlyGym's left/right drive.

    translator "proportional" (the first rule): turning strength = heading error / 30 deg,
    scaled with the model's forward speed, error clipped to a quarter turn. "saccade": turn like
    a real walking fly, about 15 deg within about 90 ms (Geurten et al. 2014), using the drive
    pair that makes this body do so (outer 1.0 / inner 0, between the measured 0.8 and 1.2
    settings in runs/tunnel/turn_sweep.json); turning strength does not depend on speed and the
    error is kept up to a half turn."""

    upwind_rad: float
    seed: int = 0
    base_drive: float = 1.0
    max_reverse: float = 0.4
    full_turn_deg: float = 30.0
    translator: str = "proportional"
    saccade_deg: float = 15.0
    saccade_outer: float = 1.0
    saccade_inner: float = 0.0
    # fitted parameters, per 50 Hz sample unless stated (authors' file)
    beta: float = 0.01
    tau_a_on: float = 490.0
    tau_a_off: float = 504.0
    tau_on: float = 36.0
    tau_off1: float = 31.0
    tau_off2: float = 242.0
    turn_base: float = 0.12
    turn_sigma_deg: float = 20.0
    v_base_mm_s: float = 6.0
    turn_mod_on: float = 0.03
    turn_mod_off: float = 0.75
    speed_mod_on: float = 0.45
    speed_mod_off: float = 0.8
    k_up_deg: float = 5.0
    k_down_deg: float = 0.5
    a_on: float = 0.0
    a_off: float = 0.0
    on: float = 0.0
    r_fast: float = 0.0
    r_slow: float = 0.0
    off: float = 0.0
    speed_mm_s: float = 6.0
    target: float | None = None
    turned: bool = False
    error_deg: float = 0.0

    def __post_init__(self):
        if not all(math.isfinite(v) for v in (self.upwind_rad, self.base_drive)):
            raise ValueError("upwind_rad and base_drive must be finite")
        if not 0 < self.base_drive <= 1.5 or not 0 <= self.max_reverse <= 1.5:
            raise ValueError("Drive parameters out of range")
        if self.translator not in ("proportional", "saccade"):
            raise ValueError("translator must be proportional or saccade")
        if not self.saccade_deg > 0 or not 0 <= self.saccade_inner < self.saccade_outer <= 1.2:
            raise ValueError("Saccade parameters out of range")
        self.rng = np.random.default_rng(self.seed)

    def reset(self):
        self.target = None

    def sample(self, odor: float, heading_rad: float) -> float:
        """One 20 ms sample of the model; returns the heading change in degrees."""
        self.a_on += (odor - self.a_on) / self.tau_a_on
        self.a_off += (odor - self.a_off) / self.tau_a_off
        c_on = odor / (odor + self.beta + self.a_on)
        c_off = odor / (odor + self.beta + self.a_off)
        self.on += (c_on - self.on) / self.tau_on
        self.r_fast += (c_off - self.r_fast) / self.tau_off1
        self.r_slow += (c_off - self.r_slow) / self.tau_off2
        self.off = max(0.0, self.r_slow - self.r_fast)
        p_turn = self.turn_base - self.turn_mod_on * self.on + self.turn_mod_off * self.off
        self.turned = bool(self.rng.random() < p_turn)
        noise = 0.0
        if self.turned:
            sign = 1.0 if self.rng.random() < 0.5 else -1.0
            noise = sign * self.turn_sigma_deg * self.rng.standard_normal() ** 2
        relative = math.atan2(
            math.sin(heading_rad - self.upwind_rad), math.cos(heading_rad - self.upwind_rad)
        )
        upwind = -self.k_up_deg * self.on * math.sin(relative)
        downwind = self.k_down_deg * math.sin(relative)
        self.speed_mm_s = max(
            0.0,
            self.v_base_mm_s * (1 + self.speed_mod_on * self.on - self.speed_mod_off * self.off),
        )
        return noise + upwind + downwind

    def drive(
        self, odor: float, heading_rad: float, dt: float
    ) -> tuple[tuple[float, float], float]:
        """Left/right drive for the next ``dt``; also returns the turn command (-1..1)."""
        if not math.isfinite(odor) or odor < 0:
            raise ValueError("odor must be finite and nonnegative")
        samples = round(dt / SAMPLE_S)
        if samples < 1 or not math.isclose(samples * SAMPLE_S, dt, abs_tol=1e-9):
            raise ValueError("dt must be a whole number of 20 ms samples")
        if self.target is None:
            self.target = heading_rad
        for _ in range(samples):
            self.target += math.radians(self.sample(odor, heading_rad))
        error = math.atan2(math.sin(self.target - heading_rad), math.cos(self.target - heading_rad))
        self.error_deg = math.degrees(error)
        if self.translator == "saccade":
            self.target = heading_rad + error  # up to a half turn; nothing dropped
            mag = min(1.0, abs(self.error_deg) / self.saccade_deg)
            forward = min(self.saccade_outer, self.base_drive * self.speed_mm_s / self.v_base_mm_s)
            outer = forward + (self.saccade_outer - forward) * mag
            inner = forward + (self.saccade_inner - forward) * mag
            if error > 0:  # target to the left (counter-clockwise): slow the left legs
                return (inner, outer), mag
            return (outer, inner), -mag
        error = max(-math.pi / 2, min(math.pi / 2, error))
        self.target = heading_rad + error  # no wind-up beyond a quarter turn
        turn = max(-1.0, min(1.0, math.degrees(error) / self.full_turn_deg))
        outer = min(1.5, self.base_drive * self.speed_mm_s / self.v_base_mm_s)
        inner = outer * (1 - (1 + self.max_reverse) * abs(turn))
        if turn > 0:  # target to the left (counter-clockwise): slow the left legs
            return (inner, outer), turn
        return (outer, inner), turn
