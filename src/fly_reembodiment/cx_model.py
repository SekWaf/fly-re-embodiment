"""Separate navigation-centre model (owner decision 2026-11-28; docs/tracks/cx-model-survey.md).

The connectome brain model cannot hold a heading or pass wind direction into its compass
(runs/wind-sub, wind-baseline, wind-chain). As vision uses FlyVis, the compass and the
goal-steering stage run here as published rate models, fed by the brain's own antenna wind
neurons and odor neurons, and writing their output into the brain's real PFL3 neurons, whose
synapses carry it to DNa02/DNa03.

Pieces and where they come from:
- Compass: Noorman et al. 2024 (Nat Neurosci) discrete ring attractor, threshold-linear units,
  tau 0.1 s, Ws = (JI + JE cos)/N, Wa = cos(. + pi/2)/N, JE at their optimal value for half the
  ring active (bump speed then linear in v_in: checked 0.02-1.5), JI from their bump-amplitude
  rule (A = 0.2, C0 = 1). Ported from their MATLAB
  (github.com/HermundstadLab/DiscreteRingAttractor, MIT).
- Self-motion: the body's yaw rate is the angular-velocity input (Noorman's v_in); the gain
  from yaw rate to v_in is calibrated so the bump turns 1:1 with the body (hand-set target).
- Wind: Okubo et al. 2020 (Neuron): ring neurons R1 rest 4.5 Hz, excited by wind from the
  other side, suppressed by wind from their own side; their tuning is w_i*d_i - w_c*d_c of the
  two antennae's displacements; they inhibit the compass so its phase follows the wind with
  slope about 1. Okubo published no dynamic model or weights: here the ring neurons' combined
  inhibition is a cosine over the columns, placed so a wind shift moves the bump the same way
  as the matching body turn (hand-made structure; strength hand-set).
- Goal and steering: Matheson et al. 2022 (hDeltaC goal = wind direction from PFN-like
  conjunction, gated by odor) and Westeinde et al. 2024 (PFL3 left/right = nonlinearity of
  heading sinusoid shifted +-90 deg plus goal sinusoid). Amplitudes, threshold, the odor gate
  from FB5AB and the PFL3 rates in Hz are hand-set.
"""

from __future__ import annotations

import functools
import math
from dataclasses import dataclass, field

import numpy as np

from .pipeline import Provenance


def _bump_functions(psi: float, thc: float, n: int) -> tuple[float, float]:
    """Noorman's calculateFunctions: (f_H0, f_rho) for a bump centred at psi, half-width thc."""
    th = np.arange(n) * 2 * np.pi / n
    d = np.angle(np.exp(1j * (th - psi)))
    act = np.abs(d) < thc
    if not act.any():
        return math.nan, math.nan
    diff = np.cos(d[act]) - math.cos(thc)
    return float(diff.sum() / n), float((diff * np.cos(d[act])).sum() / n)


def je_band(n: int) -> tuple[float, float]:
    """Noorman's computeOptJE: the JE values at which the bump has n/2+1 and n/2 active units;
    the model uses a JE between them (half the ring active, as in their N = 6 example)."""

    def je(nact: int) -> float:
        m = nact - n / 2
        inv = 0.25 + (m + math.sin(2 * math.pi * m / n) / math.sin(2 * math.pi / n)) / (2 * n)
        return 1 / inv

    return je(n // 2 + 1), je(n // 2)


@functools.lru_cache(maxsize=16)
def compute_ji(je: float, n: int, a: float = 0.2, c0: float = 1.0) -> float:
    """Noorman's computeJI: global inhibition giving a bump of amplitude about ``a``."""
    best = math.inf
    for psi in np.linspace(0, 2 * np.pi, 4 * n, endpoint=False):  # same value as 100 x 2000
        thcs = np.linspace(np.pi / n + 1e-6, np.pi - 1e-6, 400)
        vals = np.array([je * _bump_functions(psi, t, n)[1] - 1 for t in thcs])
        for i in np.flatnonzero(np.sign(vals[:-1]) * np.sign(vals[1:]) < 0):
            lo, hi = thcs[i], thcs[i + 1]
            for _ in range(40):
                mid = (lo + hi) / 2
                f = je * _bump_functions(psi, mid, n)[1] - 1
                if np.sign(f) == np.sign(je * _bump_functions(psi, lo, n)[1] - 1):
                    lo = mid
                else:
                    hi = mid
            thc = (lo + hi) / 2
            f0 = _bump_functions(psi, thc, n)[0]
            best = min(best, ((c0 / a - 1) * math.cos(thc) - c0 / a) / f0)
    return best


@dataclass
class RingAttractor:
    """Noorman et al. 2024 ring: tau dh/dt = -h + (Ws + v Wa) [h]+ + c0 + ext."""

    n: int = 8
    a: float = 0.2
    c0: float = 1.0
    tau_s: float = 0.1
    substep_s: float = 0.005
    je: float | None = None
    h: np.ndarray = field(init=False, repr=False)

    def __post_init__(self):
        if self.je is None:  # Noorman's optimal JE for half the ring active: linear integration
            self.je = je_band(self.n)[1]
        self.ji = compute_ji(self.je, self.n, self.a, self.c0)
        self.theta = np.arange(self.n) * 2 * np.pi / self.n
        d = self.theta[None, :] - self.theta[:, None]  # MATLAB th - th'
        self.ws = (self.ji + self.je * np.cos(d)) / self.n
        self.wa = np.cos(d + np.pi / 2) / self.n
        self.set_phase(0.0)

    def set_phase(self, phi: float, settle_s: float = 2.0) -> None:
        self.h = self.c0 + 0.5 * np.cos(self.theta - phi)
        for _ in range(round(settle_s / self.substep_s)):
            self._euler(0.0, None)

    def _euler(self, v: float, ext) -> None:
        r = np.maximum(self.h, 0.0)
        drive = (self.ws + v * self.wa) @ r + self.c0
        if ext is not None:
            drive = drive + ext
        self.h = self.h + self.substep_s / self.tau_s * (drive - self.h)

    def step(self, dt: float, v: float, ext=None) -> None:
        for _ in range(max(1, round(dt / self.substep_s))):
            self._euler(v, ext)

    @property
    def rates(self) -> np.ndarray:
        return np.maximum(self.h, 0.0)

    @property
    def phase(self) -> float:
        z = (self.rates * np.exp(1j * self.theta)).sum()
        return float(np.angle(z))

    @property
    def amplitude(self) -> float:
        return float(abs((self.rates * np.exp(1j * self.theta)).sum()) / self.n)


def calibrate_velocity_gain(ring: RingAttractor, v: float = 0.3, seconds: float = 4.0) -> float:
    """Bump angular velocity (rad/s) per unit v_in, measured on a copy of the ring."""
    test = RingAttractor(ring.n, ring.a, ring.c0, ring.tau_s, ring.substep_s, ring.je)
    unwrapped, last = 0.0, test.phase
    steps = round(seconds / 0.02)
    for k in range(steps):
        test.step(0.02, v)
        p = test.phase
        if k >= steps // 4:
            unwrapped += math.atan2(math.sin(p - last), math.cos(p - last))
        last = p
    return unwrapped / (seconds * (1 - (steps // 4) / steps)) / v


def antenna_displacement(rates: dict, full_hz: float) -> tuple[float, float]:
    """Push (+, zone E) minus pull (-, zone C) per antenna, from the brain's Johnston's organ
    zone C/E mean rates (Hz) over the rate a full deflection gives; (left, right)."""
    out = []
    for side in ("left", "right"):
        e, c = rates.get(("E", side), 0.0), rates.get(("C", side), 0.0)
        out.append(max(-1.0, min(1.0, (e - c) / full_hz)))
    return out[0], out[1]


@dataclass
class CxModel:
    """Compass + wind ring neurons + odor-gated goal + PFL3, stepped every loop step."""

    seed: int = 0
    n: int = 8
    wind_gain: float = 0.15  # strength of the ring-neuron inhibition (C0 = 1); hand-set
    r1_rest_hz: float = 4.5  # Okubo et al. 2020
    r1_mod_hz: float = 3.0  # hand-set (Okubo give the sign, not the size, in the text)
    goal_gain: float = 1.0  # hDeltaC goal amplitude relative to the heading input; hand-set
    odor_floor_hz: float = 2.0  # odor-neuron rate below which the goal stays off; hand-set
    odor_half_hz: float = 5.0  # rate above the floor giving half the goal; hand-set
    odor_tau_s: float = 0.3  # hand-set
    pfl3_max_hz: float = 40.0  # hand-set
    pfl3_slope: float = 3.0  # hand-set
    pfl3_threshold: float = 0.5  # hand-set
    pfl2_drive: bool = False  # optional population input based on Westeinde et al. Eq. 9
    plume_return: bool | str = False  # True for crosswind, "odor-contact" for the last sensed point
    # Owner-approved, labelled stand-in (2026-11-28): the search after losing the smell uses
    # the published walking model's OFF pathway (Alvarez-Salvado et al. 2018, authors' fitted
    # filters, plume.WindNavigator): after odor loss, random turns become more frequent and
    # walking slows. Each turn becomes a short goal to that side, carried by PFL3 like any goal.
    search_standin: bool = False
    search_hold_s: float = 0.3  # how long one search turn's goal is held; hand-set
    # "hold" (first version, runs/tunnel-cxs): each turn is a goal psi + turn held search_hold_s.
    # "accumulate" (runs/tunnel-cxa): as in the published model, turns add up to one target
    # heading that the fly steers to (plume.WindNavigator.drive); the target rests on the
    # current heading while the OFF response is below search_off_floor (hand-set).
    # "saccade" (runs/tunnel-cxsac): the same adding-up target, but the turn toward it is made
    # by the published model's own body rule (the saccade rule the published-model walker uses,
    # plume.WindNavigator): the outer legs speed up, the inner legs slow, by the target error;
    # blended with the brain's steering by that error (foraging.BehaviourChooser). Not via PFL3.
    # "pivot" (runs/tunnel-cxpiv): as "saccade", with the rule's drive pair taken relative to
    # this fly's normal walking drive (base_drive) instead of the body's 1.0: outer legs at the
    # normal walking pace, inner legs stopped. The published walker's outer 1.0 is its own normal
    # drive (plume.WindNavigator base_drive 1.0); real flies turn mostly by pivots in which the
    # outer stride is kept and the inner stride shortens, and forward speed falls (Yang et al.
    # 2024 Fig 1D-E, 4; docs/tracks/slow-turn-lit.md).
    search_mode: str = "hold"
    search_off_floor: float = 0.01
    base_drive: float = 0.43  # the loop's forward drive, scaled by the stand-in's slowing
    ring: RingAttractor = field(init=False, repr=False)
    return_memory = None  # also covers checkpoints written before return memory was added

    def __post_init__(self):
        self.ring = RingAttractor(self.n)
        self.v_gain = calibrate_velocity_gain(self.ring)  # rad/s per unit v_in
        rng = np.random.default_rng(self.seed)
        self.offset = float(rng.uniform(-np.pi, np.pi))  # per-fly wind-to-compass offset
        self.reset()

    def reset(self) -> None:
        self.ring.set_phase(0.0)
        self.odor_gate = 0.0
        self.pfl2_hz = 0.0
        self.last = {}
        self.forward = self.base_drive
        self.search_goal, self.search_left_s = 0.0, 0.0
        self.search_target = None
        if self.search_mode not in ("hold", "accumulate", "saccade", "pivot"):
            raise ValueError("search_mode must be hold, accumulate, saccade or pivot")
        self.search_error_deg = 0.0
        self.search = None
        self.return_memory = None
        if self.plume_return:
            from .plume_return import OdorContactReturn, PlumeReturn

            if self.plume_return == "odor-contact":
                self.return_memory = OdorContactReturn()
            elif self.plume_return is True:
                self.return_memory = PlumeReturn()
            else:
                raise ValueError("plume_return must be a boolean or 'odor-contact'")
        if self.search_standin:
            from .plume import WindNavigator

            # OFF pathway only: no baseline turns, no ON terms, no up/downwind steering
            self.search = WindNavigator(
                0.0,
                seed=self.seed + 7,
                turn_base=0.0,
                turn_mod_on=0.0,
                speed_mod_on=0.0,
                k_up_deg=0.0,
                k_down_deg=0.0,
            )

    def wind_bearing(self, d_left: float, d_right: float) -> tuple[float, float]:
        """Wind source direction relative to the heading (+ = from the left) and strength,
        from the two antennae (each preferred axis 45 deg to the other side, senses.WindSense)."""
        c = (d_left + d_right) / math.sqrt(2)
        s = (d_right - d_left) / math.sqrt(2)
        return math.atan2(s, c), min(1.0, math.hypot(c, s))

    def r1_rates(self, d_left: float, d_right: float) -> tuple[float, float]:
        """Okubo's R1 tuning with w_i = w_c: own antenna pushed raises, other's pushed lowers."""
        left = self.r1_rest_hz + self.r1_mod_hz * (d_left - d_right)
        right = self.r1_rest_hz + self.r1_mod_hz * (d_right - d_left)
        return max(0.0, left), max(0.0, right)

    def step(
        self,
        dt: float,
        yaw_rate: float,
        d_left: float,
        d_right: float,
        odor_hz: float,
        *,
        walking_drive: float = 0.0,
        tarsal_feeding_bearing: float | None = None,
    ) -> tuple[float, float]:
        """Advance; returns the PFL3 rates (Hz) of the populations that turn the fly left
        and right."""
        bearing, strength = self.wind_bearing(d_left, d_right)
        ext = None
        if strength > 0.05:
            # where the wind says the bump should sit: moves with the heading as a body turn does
            target = self.offset - bearing
            ext = self.wind_gain * strength * (np.cos(self.ring.theta - target) - 1.0)
        v = max(-2.0, min(2.0, yaw_rate / self.v_gain))
        self.ring.step(dt, v, ext)
        k = 1 - math.exp(-dt / self.odor_tau_s)
        x = max(0.0, odor_hz - self.odor_floor_hz)
        gate = x / (x + self.odor_half_hz)
        self.odor_gate += k * (gate - self.odor_gate)
        psi = self.ring.phase
        goal_phase = psi + bearing  # PFN-like: compass phase plus egocentric upwind
        th = self.ring.theta
        goal = self.goal_gain * self.odor_gate * strength * np.cos(th - goal_phase)
        search_turn = 0.0
        if self.search is not None:
            for _ in range(max(1, round(dt / 0.02))):  # the published model runs at 50 Hz
                turn = self.search.sample(self.odor_gate, 0.0)
                if self.search.turned:
                    search_turn = turn
            self.forward = self.base_drive * self.search.speed_mm_s / self.search.v_base_mm_s
            if self.search_mode in ("accumulate", "saccade", "pivot"):
                if self.search_target is None or self.search.off < self.search_off_floor:
                    self.search_target = psi
                self.search_target = float(
                    np.angle(np.exp(1j * (self.search_target + math.radians(search_turn))))
                )
                searching = self.search.off >= self.search_off_floor
                if searching and self.search_mode == "accumulate":
                    goal = goal + self.goal_gain * np.cos(th - self.search_target)
                e = self.search_target - psi
                self.search_error_deg = (
                    math.degrees(math.atan2(math.sin(e), math.cos(e))) if searching else 0.0
                )
            else:
                if search_turn:
                    self.search_goal = psi + math.radians(search_turn)
                    self.search_left_s = self.search_hold_s
                if self.search_left_s > 0:
                    goal = goal + self.goal_gain * np.cos(th - self.search_goal)
                    self.search_left_s -= dt

        return_goal = None
        if self.return_memory is not None:
            return_goal = self.return_memory.step(
                dt, psi, goal_phase, strength, self.odor_gate, walking_drive
            )
            if return_goal is not None:
                goal = self.goal_gain * np.cos(th - return_goal)
        if tarsal_feeding_bearing is not None:
            goal = self.goal_gain * np.cos(th - (psi + tarsal_feeding_bearing))

        def response(shift: float, goal_input, scale: float = 1.0):
            x = np.cos(th - (psi + shift)) + goal_input
            return scale / (1 + np.exp(-self.pfl3_slope * (x - self.pfl3_threshold)))

        left, right = (
            float(np.mean(response(shift, goal, self.pfl3_max_hz)))
            for shift in (math.pi / 2, -math.pi / 2)
        )
        r1 = self.r1_rates(d_left, d_right)
        self.last = {
            "cx_phase_deg": round(math.degrees(psi), 1),
            "cx_amp": round(self.ring.amplitude, 3),
            "cx_wind_deg": round(math.degrees(bearing), 1),
            "cx_goal_deg": round(math.degrees(goal_phase), 1),
            "cx_odor_gate": round(self.odor_gate, 3),
            "cx_r1_hz": [round(r1[0], 2), round(r1[1], 2)],
            "cx_pfl3_hz": [round(left, 2), round(right, 2)],
        }
        if self.return_memory is not None:
            self.last["cx_plume_return_deg"] = (
                None if return_goal is None else round(math.degrees(return_goal), 2)
            )
        if self.pfl2_drive:
            # The heading input to PFL2 is antiphase (Westeinde et al. Eq. 9). Inject
            # only the positive change from the no-goal population response.
            increment = response(math.pi, goal) - response(math.pi, 0.0)
            self.pfl2_hz = self.pfl3_max_hz * max(0.0, float(np.mean(increment)))
            self.last["cx_pfl2_hz"] = round(self.pfl2_hz, 3)
        if self.search is not None:
            self.last |= {
                "cx_search_off": round(self.search.off, 3),
                "cx_search_turn_deg": round(search_turn, 1),
                "cx_forward": round(self.forward, 3),
            }
            if self.search_target is not None:
                self.last["cx_search_target_deg"] = round(math.degrees(self.search_target), 1)
        return left, right


PROVENANCE = Provenance(
    "stand-in",
    "separate navigation-centre rate model (compass ring, wind ring neurons, odor-gated goal, "
    "PFL3) replacing the connectome model's silent central complex; published structure, "
    "hand-set gains",
    "Noorman 2024; Okubo 2020; Matheson 2022; Westeinde 2024 (docs/tracks/cx-model-survey.md)",
)


@dataclass
class CxInputs:
    """Readout half: the brain's antenna wind neurons (Johnston's organ zone C/E) and its odor
    neurons, read after each brain step. Odor: the vinegar projection neurons (default) or
    FB5AB (the real odor entry to the fan-shaped body, Matheson et al. 2022, which the
    connectome model does not drive with measured smell input: docs/tracks/smell.md)."""

    model: CxModel
    jo_ids: dict
    odor_ids: list
    name: str = "cx_inputs"
    provenance: Provenance = field(default_factory=lambda: PROVENANCE)

    def __post_init__(self):
        self.readout_ids = sorted({x for ids in self.jo_ids.values() for x in ids}) + sorted(
            self.odor_ids
        )
        self.jo = {}
        self.odor_hz = 0.0

    def read(self, rates, ctx) -> dict:
        self.jo = {
            key: float(np.mean([rates.get(x, 0.0) for x in ids]))
            for key, ids in self.jo_ids.items()
        }
        self.odor_hz = float(np.mean([rates.get(x, 0.0) for x in self.odor_ids]))
        if self.model.search is not None:  # the stand-in's slowing after odor loss
            out = {"forward": self.model.forward}
            if self.model.search_mode in ("saccade", "pivot"):
                nav = self.model.search
                k = self.model.base_drive if self.model.search_mode == "pivot" else 1.0
                out["search_turn"] = (
                    self.model.search_error_deg,
                    nav.saccade_deg,
                    k * nav.saccade_outer,
                    k * nav.saccade_inner,
                )
            return out
        return {}

    def row(self) -> dict:
        return {"cx_odor_hz": round(self.odor_hz, 2)}

    def reset(self) -> None:
        self.jo, self.odor_hz = {}, 0.0


@dataclass
class CxOutput:
    """Sense half: steps the model with the body's yaw rate and the last brain inputs, and
    drives the brain's PFL3 neurons. PFL3 cells with left somata send their axons to the
    right DNa02/DNa03 (FlyWire: 258 + 208 synapses), so they carry the turn-right signal."""

    model: CxModel
    inputs: CxInputs
    pfl3_turn_left_ids: list  # right-soma PFL3
    pfl3_turn_right_ids: list  # left-soma PFL3
    wind_full_hz: float = 80.0  # zone C/E rate at full deflection (senses.WindSense rate)
    name: str = "cx_output"
    provenance: Provenance = field(default_factory=lambda: PROVENANCE)
    pfl2_ids: tuple = field(default=(), kw_only=True)

    def __post_init__(self):
        self._last_yaw = None

    def stimulus(self, ctx) -> dict:
        yaw = float(ctx.obs.yaw_rad)
        rate = 0.0
        if self._last_yaw is not None:
            rate = (
                math.atan2(math.sin(yaw - self._last_yaw), math.cos(yaw - self._last_yaw)) / ctx.dt
            )
        self._last_yaw = yaw
        d_left, d_right = antenna_displacement(self.inputs.jo, self.wind_full_hz)
        walking_drive = ctx.extra["walking_drive"] if self.model.plume_return else 0.0
        left, right = self.model.step(
            ctx.dt,
            rate,
            d_left,
            d_right,
            self.inputs.odor_hz,
            walking_drive=walking_drive,
            tarsal_feeding_bearing=ctx.extra.get("tarsal_feeding_bearing"),
        )
        out = dict.fromkeys(self.pfl3_turn_left_ids, left)
        out.update(dict.fromkeys(self.pfl3_turn_right_ids, right))
        if self.pfl2_ids:
            out.update(dict.fromkeys(self.pfl2_ids, self.model.pfl2_hz))
        return out

    def row(self) -> dict:
        return dict(self.model.last)

    def reset(self) -> None:
        self._last_yaw = None
        self.model.reset()


def factory(config: dict, dataset, circuit) -> list:
    """``extra_parts = ["fly_reembodiment.cx_model:factory"]`` plus a ``[cx_model]`` table
    (CxModel fields; empty table = defaults). Without the table nothing is added."""
    spec = config.get("cx_model")
    if spec is None:
        return []
    from .brain import antennal_lobe as al
    from .senses import jo_wind_ids

    spec = dict(spec)
    source = spec.pop("odor_source", "pn")
    allowed = set(CxModel.__dataclass_fields__) - {"ring"}
    unknown = set(spec) - allowed
    if unknown:
        raise ValueError(f"cx_model: unknown keys {sorted(unknown)}")
    table = al.load_annotations(dataset)
    ct = table.cell_type.fillna("")
    if source == "pn":  # the circuit's vinegar projection neurons (DM1, VA2)
        labels = circuit.get("readout_labels", {})
        odor_ids = sorted(k for k, v in labels.items() if "PN" in v)
    elif source == "fb5ab":
        odor_ids = sorted(table.index[ct == "FB5AB"])
    else:
        raise ValueError("cx_model.odor_source must be pn or fb5ab")
    if not odor_ids:
        raise ValueError("cx_model: no odor neurons found")
    defaults = {
        "seed": int(config.get("seed", 0)),
        "base_drive": float(config.get("base_drive", 0.43)),
    }
    model = CxModel(**(defaults | spec))
    inputs = CxInputs(model, jo_wind_ids(table), odor_ids)
    pfl3 = table[ct == "PFL3"]
    pfl2_ids = tuple(sorted(table.index[ct == "PFL2"])) if model.pfl2_drive else ()
    provenance = PROVENANCE
    if model.pfl2_drive:
        if not pfl2_ids:
            raise ValueError("cx_model: no PFL2 neurons found")
        provenance = Provenance(
            PROVENANCE.kind,
            PROVENANCE.what
            + "; PFL2 receives a uniform population drive above the no-goal baseline "
            "(Westeinde et al. Eq. 9 heading offset, hand-set sigmoid and rate scale)",
            PROVENANCE.source,
        )
    if model.plume_return:
        behavior = (
            "return to last scented point estimated from walking drive and heading"
            if model.plume_return == "odor-contact"
            else "short crosswind return estimated from recent drive and heading"
        )
        provenance = Provenance(
            provenance.kind,
            provenance.what + "; " + behavior,
            provenance.source,
        )
    output = CxOutput(
        model,
        inputs,
        sorted(pfl3.index[pfl3.side == "right"]),
        sorted(pfl3.index[pfl3.side == "left"]),
        float(config.get("wind_sense_hz", 80.0)),
        provenance=provenance,
        pfl2_ids=pfl2_ids,
    )
    return [inputs, output]
