"""Mouth taste, eating, stopping and speed parts for the closed loop (track ``feed``).

* ``LabellumTasteSense``: the labellum (FlyGym body ``c_haustellum``) touching food drives the
  labellar sugar and bitter receptor neurons at measured-order rates.
* ``FeedingReadout``: eat decision from MN9 (and, optionally, other proboscis motor neurons):
  eat when at least ``threshold`` spikes fall in a sliding window. The threshold comes from
  the open-loop calibration (runs/feed-calibration, rule R4), never from closed-loop success.
* ``StopStandIn``: the stop is a stand-in tied to the eating decision (no brain stop signal
  carried in the calibration; see docs/tracks/feed.md). ``StopReadout`` reads GABAergic
  walk-OFF candidates and is only for use if the calibration's rule R2 carries.
* ``SpeedReadout``: forward drive from walking descending neurons' rate relative to a rest rate.
  Use only if rule R3 carries; otherwise the loop keeps its fixed forward drive.

Neuron groups come from configs/circuits/feeding_v783.json (scripts/build_feeding_manifest.py).
"""

import json
import math
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .mouth_geometry import labellar_surface_wet
from .pipeline import Provenance, StepContext

MANIFEST = Path(__file__).resolve().parents[2] / "configs/circuits/feeding_v783.json"

# Labellar receptor rates while the labellum touches the tastant.
SUGAR_RATE_HZ = 50.0  # labellar sugar cells fire >= 30-50 spikes/s to 100 mM sucrose
# (Charlu et al. 2013 Nat Commun 4:2042, as a sensillum inclusion criterion; UNVERIFIED rate)
BITTER_RATE_HZ = 40.0  # UNVERIFIED: no labellar bitter spike rate was found

# Wang et al. (2022), Figure 3 supplement 1 at 100 mM sucrose, read from the plots.
# L8 and f5s are representative high-response sensilla, not population averages.
LABELLAR_L8_RATE_HZ = 80.0
TARSAL_F5S_RATE_HZ = 120.0
SUCROSE_RECORDING = "Wang et al. 2022, eLife 11:e81703, Figure 3 supplement 1"


# Eat-decision thresholds from calibration rule R4 (runs/feed-calibration/summary.json): spikes in
# a 0.2 s window = 1 + the most seen in any window without sugar (192 windows, 0 false alarms).
# MN9 alone (2 neurons): 2 spikes, but it detects sugar in only 31 % of smell-on windows, below the
# plan's 50 % bar, so it is NOT used. All 24 proboscis motor neurons: 3 spikes, 100 % hits with
# smell on or off.
MN9_THRESHOLD = 2
PROBOSCIS_THRESHOLD = 3


def load_manifest(path: Path = MANIFEST) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def labellum_mm(body) -> np.ndarray:
    """Position (mm) of the FlyGym ``c_haustellum`` segment (the labellum, at the tip of the
    proboscis). The proboscis is not extended in the body model, so this is its resting spot,
    about 0.4 mm behind and 0.3 mm below the antennae. With a movable proboscis
    (``body.proboscis``) it is the real labellum tip, which moves as the proboscis extends."""
    if getattr(body, "proboscis", False):
        return body.labellum_tip_mm()
    index = getattr(body, "_haustellum_index", None)
    if index is None:
        from flygym.anatomy import BodySegment

        index = body.fly.get_bodysegs_order().index(BodySegment("c_haustellum"))
        body._haustellum_index = index
    return np.asarray(body.sim.get_body_positions(body.fly.name)[index], float)


def tastant(food, default: str = "sugar") -> str:
    """What the food contains: sugar (default), bitter, both or none (controls)."""
    value = getattr(food, "tastant", default)
    if value not in ("sugar", "bitter", "both", "none"):
        raise ValueError("food.tastant must be sugar, bitter, both or none")
    return value


def _bristle_current_fraction(deflection_um: float) -> float:
    # Zhou et al., Fig. 2E. Use the measured current shape as a rate proxy.
    return 1.0 / (1.0 + math.exp((4.0 - deflection_um) / 2.1))


_BRISTLE_CURRENT_AT_REST = _bristle_current_fraction(0.0)
_BRISTLE_CURRENT_SPAN = _bristle_current_fraction(10.0) - _BRISTLE_CURRENT_AT_REST


@dataclass
class LabellarBristleSense:
    """Local flat-surface deflection proxy for the two labellar bristle groups."""

    ids_by_side: tuple[tuple[str, ...], tuple[str, ...]]
    reach_mm: float
    full_rate_hz: float
    name: str = "labellar_bristles"
    clearances_mm: tuple[float, float] | None = field(default=None, init=False)
    rates_hz: tuple[float, float] = field(default=(0.0, 0.0), init=False)

    def __post_init__(self):
        if not all(
            math.isfinite(value) and value > 0 for value in (self.reach_mm, self.full_rate_hz)
        ):
            raise ValueError("Labellar bristle reach and full rate must be finite and positive")
        if not all(self.ids_by_side) or set(self.ids_by_side[0]).intersection(self.ids_by_side[1]):
            raise ValueError(
                "Labellar bristles require distinct nonempty left and right populations"
            )

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "hand-made",
            f"Outward extensions of each distal labellar half sample the flat substrate. "
            f"A {self.reach_mm:g} mm "
            f"virtual bristle reach and {self.full_rate_hz:g} Hz full rate are development "
            "assumptions. Rate uses the normalized measured current shape as a proxy.",
            "Zhou et al. 2019, doi:10.1126/sciadv.aaw5141, Figure 2E",
        )

    def stimulus(self, ctx: StepContext) -> dict[str, float]:
        self.clearances_mm = ctx.body.labellar_ground_clearance_mm(self.reach_mm)
        deflections_um = np.clip(-np.asarray(self.clearances_mm) * 1000, 0, 10)
        left, right = (
            self.full_rate_hz
            * (_bristle_current_fraction(value) - _BRISTLE_CURRENT_AT_REST)
            / _BRISTLE_CURRENT_SPAN
            for value in deflections_um
        )
        self.rates_hz = left, right
        return {
            neuron: rate
            for ids, rate in zip(self.ids_by_side, self.rates_hz, strict=True)
            if rate > 0
            for neuron in ids
        }

    def row(self) -> dict:
        return {"labellar_bristles": {"clearance_mm": self.clearances_mm, "rate_hz": self.rates_hz}}

    def reset(self) -> None:
        self.clearances_mm = None
        self.rates_hz = (0.0, 0.0)


@dataclass
class LabellumTasteSense:
    """Food under the labellum -> labellar sugar (and bitter) receptor neurons.

    Contact (hand-made geometry): the labellum's ground position lies inside the food patch
    (``food.radius_mm`` + ``margin_mm``). Rates: ``sugar_hz`` / ``bitter_hz`` while in contact.
    Water neurons are not driven (water and sugar share a path, so water is a poor control).
    ``on`` is also written to ``ctx.extra['labellum_on_food']`` for other parts.
    """

    sugar_ids: list
    bitter_ids: list
    sugar_hz: float = SUGAR_RATE_HZ
    bitter_hz: float = BITTER_RATE_HZ
    margin_mm: float = 0.0
    touch_height_mm: float | None = None  # movable proboscis only: tip must be this near the ground
    # Measured feeding reach (opt-in, movable proboscis only): the mouth also counts as on the
    # food while the proboscis is extended (commanded extension >= ``reach_min_extension``) and
    # the head's centre is within ``head_reach_mm`` of the patch edge. Real flies' first
    # proboscis extensions on a food patch: 95% with the head centre within 1 mm of the edge of a
    # 1.5 mm-radius patch (Corrales-Carvajal et al. 2016 eLife 5:e19920, Methods and Fig 1-fig
    # suppl 1D; the dataset's patch_feeding_radius 2.5 mm); real heads stop a median 0.46 mm
    # outside the edge (runs/real-arrival). Why real flies reach that far (proboscis length,
    # the drop spreading, head-centroid tracking) is not known.
    head_reach_mm: float | None = None
    reach_min_extension: float = 0.5
    tastant: str = "sugar"  # what every food contains unless the food has its own ``tastant``
    on: bool = False
    distance_mm: float = math.inf
    tip_height_mm: float = math.nan
    head_distance_mm: float = math.nan
    name: str = "labellum_taste"
    sugar_rate_source: str | None = None
    articulated_contact: bool = False
    contact_geometry_mm: list[dict] | None = field(default=None, init=False)
    provenance: Provenance = field(
        default=Provenance(
            "hand-made",
            "labellum (FlyGym c_haustellum) inside the food patch -> labellar sugar/bitter "
            "receptor neurons at 50/40 Hz (bitter rate UNVERIFIED)",
            "Charlu et al. 2013 (sugar rate order)",
        ),
        init=False,
    )

    def __post_init__(self):
        for value in (self.sugar_hz, self.bitter_hz, self.margin_mm):
            if not (math.isfinite(value) and value >= 0):
                raise ValueError("taste rates and margin must be finite and nonnegative")
        if self.articulated_contact and (
            self.touch_height_mm is None or not math.isfinite(self.touch_height_mm)
            or self.touch_height_mm <= 0 or self.margin_mm or self.head_reach_mm is not None
        ):
            raise ValueError("Articulated taste needs a positive liquid height with strict surface contact")
        if self.sugar_rate_source:
            self.provenance = Provenance(
                "measured",
                f"local contact -> {self.sugar_hz:g} Hz sugar and {self.bitter_hz:g} Hz bitter; "
                "sugar uses one representative sensillum across the mapped cells. Bitter rate is assumed",
                self.sugar_rate_source,
            )
        if self.head_reach_mm is not None:
            if not (math.isfinite(self.head_reach_mm) and self.head_reach_mm >= 0):
                raise ValueError("head_reach_mm must be finite and nonnegative")
            if not 0.0 <= self.reach_min_extension <= 1.0:
                raise ValueError("reach_min_extension must be in [0, 1]")
            self.provenance = Provenance(
                "measured",
                "labellum (FlyGym c_haustellum) inside the food patch, or the proboscis extended "
                f"(>= {self.reach_min_extension:g}) with the head centre within "
                f"{self.head_reach_mm:g} mm of the patch edge -> labellar sugar/bitter receptor "
                "neurons at 50/40 Hz (bitter rate UNVERIFIED)",
                "Corrales-Carvajal et al. 2016 eLife 5:e19920 (feeding reach); Charlu et al. "
                "2013 (sugar rate order)",
            )

    def physical_contact(self, body, food, *, lobes=None) -> tuple[bool, float, float]:
        tip = labellum_mm(body)
        distance = math.hypot(tip[0] - food.x_mm, tip[1] - food.y_mm)
        height = float(tip[2])
        if self.articulated_contact:
            if lobes is None:
                lobes = body.labellar_contact_geometry()
            return (
                labellar_surface_wet(lobes, (food.x_mm, food.y_mm), food.radius_mm, self.touch_height_mm),
                distance, height,
            )
        inside = distance <= food.radius_mm + self.margin_mm
        if self.touch_height_mm is not None and getattr(body, "proboscis", False):
            inside = inside and height <= self.touch_height_mm
        return inside, distance, height

    def contact(self, ctx: StepContext) -> bool:
        self.contact_geometry_mm = ctx.body.labellar_contact_geometry() if self.articulated_contact else None
        inside, self.distance_mm, self.tip_height_mm = self.physical_contact(
            ctx.body, ctx.food, lobes=self.contact_geometry_mm,
        )
        movable = getattr(ctx.body, "proboscis", False)
        self.head_distance_mm = math.nan
        if self.head_reach_mm is not None and movable:
            head = ctx.body.head_centre_mm()
            self.head_distance_mm = float(
                math.hypot(head[0] - ctx.food.x_mm, head[1] - ctx.food.y_mm)
            )
            extended = ctx.body.proboscis_extension >= self.reach_min_extension
            near = self.head_distance_mm <= ctx.food.radius_mm + self.head_reach_mm
            inside = inside or (extended and near)
        return inside

    def stimulus(self, ctx: StepContext) -> dict:
        self.on = self.contact(ctx) and ctx.extra.get("food_available", True)
        ctx.extra["labellum_on_food"] = self.on
        if not self.on:
            return {}
        what = tastant(ctx.food, self.tastant)
        rates = {}
        if what in ("sugar", "both"):
            rates.update(dict.fromkeys(self.sugar_ids, self.sugar_hz))
        if what in ("bitter", "both"):
            rates.update(dict.fromkeys(self.bitter_ids, self.bitter_hz))
        return rates

    def row(self) -> dict:
        row = {"labellum_on_food": self.on, "labellum_distance_mm": round(self.distance_mm, 3)}
        if self.touch_height_mm is not None:  # movable proboscis: keep old rows unchanged
            row["labellum_height_mm"] = round(self.tip_height_mm, 3)
        if self.head_reach_mm is not None and math.isfinite(self.head_distance_mm):
            row["head_distance_mm"] = round(self.head_distance_mm, 3)
        return row

    def reset(self) -> None:
        self.on = False
        self.contact_geometry_mm = None


@dataclass
class FeedingReadout:
    """Eat decision: at least ``threshold`` spikes of the feeding neurons within ``window_s``.

    The decision is held for ``hold_s`` after the last time it was met (hand-made, the loop's
    ``eat_s``). ``threshold`` is fixed by calibration rule R4 (one more than the most spikes
    in any such window without sugar), not tuned on closed-loop success. Needs the ids in the
    brain's readout list and ``ctx.extra['spike_counts']``.
    """

    ids: list
    threshold: int
    window_s: float = 0.2
    hold_s: float = 0.4
    spikes: int = 0
    eating: bool = False
    name: str = "feeding"
    motor_group: str = "proboscis motor group"
    _recent: deque = field(default_factory=deque, repr=False)
    _until: float = field(default=-math.inf, repr=False)

    def __post_init__(self):
        if self.threshold < 1 or not self.ids:
            raise ValueError("feeding readout needs neuron IDs and a threshold of at least 1")
        if not (self.window_s > 0 and self.hold_s >= 0):
            raise ValueError("window_s must be positive and hold_s nonnegative")

    @property
    def readout_ids(self) -> list:
        return list(self.ids)

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "brain",
            f"eat when {self.motor_group} fires >= {self.threshold} spikes in {self.window_s:g} s; "
            f"additional readout hold {self.hold_s:g} s",
        )

    def read(self, rates, ctx) -> dict:
        # pipeline.ReadoutContext in the loop; a StepContext with extra counts in old scripts.
        counts = getattr(ctx, "spike_counts", None)
        if counts is None:
            counts = ctx.extra.get("spike_counts", {})
        self._recent.append(sum(counts.get(i, 0) for i in self.ids))
        size = max(1, round(self.window_s / ctx.dt))
        while len(self._recent) > size:
            self._recent.popleft()
        self.spikes = sum(self._recent)
        if self.spikes >= self.threshold:
            self._until = ctx.t + self.hold_s
        self.eating = ctx.t < self._until + 1e-9 and self._until > -math.inf
        return {"eat": self.eating}

    def row(self) -> dict:
        return {"feeding_window_spikes": self.spikes, "eat_signal": self.eating}

    def reset(self) -> None:
        self._recent.clear()
        self._until = -math.inf
        self.spikes, self.eating = 0, False


@dataclass
class StopStandIn:
    """Stop walking exactly while the eating decision is on. A stand-in: the brain data hold
    no stop signal that the calibration confirmed (nerve-cord brake neurons are absent)."""

    name: str = "stop"
    stop: bool = False
    provenance: Provenance = field(
        default=Provenance(
            "stand-in",
            "walking stops while the brain's eating decision is on (nerve-cord halting "
            "neurons are absent from the brain data)",
            "Sapkal et al. 2024 Nature 634:191",
        ),
        init=False,
    )
    readout_ids: list = field(default_factory=list)

    def read(self, rates, ctx: StepContext) -> dict:
        self.stop = bool(ctx.eating)
        return {"stop": self.stop}

    def row(self) -> dict:
        return {"stop": self.stop}

    def reset(self) -> None:
        self.stop = False


@dataclass
class LegSugarBrake:
    """A foot standing on sugar slows walking to ``factor`` of its drive, until ``hold_s`` after
    the last foot leaves the food. Stand-in: leg sweet neurons that project to the nerve cord
    suppress walking on sugar (Thoma et al. 2016 Nat Commun 7:10678); the nerve cord is absent
    from the brain data, so the brain cannot do it. ``factor`` and ``hold_s`` are hand-made.
    ``any_food`` (control only): brake on any food, so sugar, bitter and plain get equal time
    under the mouth and only the brain tells them apart.
    ``turn_factor`` (optional): walking and turning slowed separately, as measured in real flies
    on sugar (Thoma 2016 Fig 6i-j: speed x0.30, turning about x0.71): the legs' common drive is
    scaled by ``factor`` and their left-right difference by ``turn_factor`` (BehaviourChooser).
    Without it, the walking drive is scaled before the turn is added (the earlier rule)."""

    factor: float
    hold_s: float
    any_food: bool = False
    turn_factor: float | None = None
    # Optional stop length (opt-in, owner decision card "how long to stop on sugar", default A
    # prepared 2026-11-30): each stop ends after a length drawn from the real flies' stops next to
    # sugar (Corrales-Carvajal 2016 tracks, scripts/real_stop_outside_reach.py: stops >= 1 s with
    # the head just out of reach, median 2.84 s, quartiles 1.62-5.8 s -> log-normal, sigma 0.95,
    # at least 1 s). After that the fly walks normally until every foot has left the sugar, then
    # the stop can start again (re-arming rule hand-made). None: the stop lasts while a foot is on.
    stop_s: dict | None = None
    seed: int = 0
    until: float = -math.inf
    active: bool = False
    started: float | None = None
    limit_s: float = math.inf
    spent: bool = False
    name: str = "leg_sugar_brake"

    def __post_init__(self):
        if not (0.0 <= self.factor <= 1.0 and math.isfinite(self.hold_s) and self.hold_s >= 0):
            raise ValueError("brake factor must be in [0, 1] and hold_s finite and nonnegative")
        if self.turn_factor is not None and not (0.0 <= self.turn_factor <= 3.0):
            raise ValueError("brake turn_factor must be in [0, 3]")
        if self.stop_s is not None:
            if set(self.stop_s) != {"median", "sigma", "min"}:
                raise ValueError("brake stop_s = {median, sigma, min}")
            if not all(math.isfinite(v) and v >= 0 for v in self.stop_s.values()):
                raise ValueError("brake stop_s values must be finite and nonnegative")
        self._rng = np.random.default_rng(self.seed)

    @property
    def provenance(self) -> Provenance:
        what = "any food" if self.any_food else "sugar"
        turn = "" if self.turn_factor is None else f" and its turning x{self.turn_factor:g}"
        return Provenance(
            "stand-in",
            f"a foot on {what} slows walking to x{self.factor:g}{turn} until {self.hold_s:g} s "
            "after the last foot leaves (leg sweet neurons -> nerve cord, absent from the brain "
            "data)",
            "Thoma et al. 2016 Nat Commun 7:10678",
        )

    def feel(self, t: float, feet_on: list, what: str) -> None:
        """``feet_on``: feet standing on the food; ``what``: its tastant (see ``tastant``)."""
        on = bool(feet_on) and (self.any_food or what in ("sugar", "both"))
        if self.stop_s is not None:
            if not on and t >= self.until - 1e-9:
                self.spent, self.started = False, None  # every foot off: the stop re-arms
            if self.spent:
                self.active = False
                return
        if on:
            self.until = t + self.hold_s
        self.active = on or t < self.until - 1e-9
        if self.stop_s is not None and self.active:
            if self.started is None:
                self.started = t
                s = self.stop_s
                self.limit_s = max(
                    s["min"], float(s["median"] * np.exp(s["sigma"] * self._rng.normal()))
                )
            if t - self.started >= self.limit_s - 1e-9:
                self.spent, self.active = True, False

    def row(self) -> dict:
        row = {"leg_brake": self.active}
        if self.stop_s is not None:
            row["leg_brake_limit_s"] = round(self.limit_s, 3) if self.started is not None else None
        return row

    def reset(self) -> None:
        self.until, self.active = -math.inf, False
        self.started, self.limit_s, self.spent = None, math.inf, False


@dataclass
class TarsalFeedingApproach:
    """Experimental bridge from a tarsal sugar sample to a mouth contact.

    The waypoint is the average of positions that actually tasted sugar. The fly
    uses its own pose to express the waypoint relative to its heading. Only the
    compass model receives the bearing. The descending-neuron readout still turns
    the body. Forward drive tapers as the lowered mouth approaches the waypoint.
    A separate stance hold gives the neural feeding response time to follow touch.
    """

    name = "tarsal_feeding_approach"
    reach_mm = 0.59  # thorax to fully extended tip along the body axis when lowered
    search_s = 5.0
    hold_s = 0.8
    rearm_s = 0.50
    provenance = Provenance(
        "stand-in",
        "remember where the feet tasted sugar using ideal self-motion; steer to that "
        "sample through PFL3 and descending neurons; hold stance at labellar sugar touch",
    )

    waypoint: np.ndarray | None = None
    samples: int = 0
    deadline: float = -math.inf
    last_foot_s: float = -math.inf
    hold_until: float = -math.inf
    bearing: float | None = None
    forward: float = 0.0

    def feel(self, t, position, yaw, contacts, sweet):
        self.bearing = None
        self.forward = 0.0
        if t - self.last_foot_s >= self.rearm_s and t >= self.deadline:
            self.waypoint, self.samples = None, 0
        if len(contacts) and sweet:
            self.last_foot_s = t
            if self.waypoint is None:
                self.deadline = t + self.search_s
                self.waypoint = np.mean(contacts, axis=0)
                self.samples = len(contacts)
            elif t < self.deadline and not self.holding(t):
                self.samples += len(contacts)
                self.waypoint += (
                    np.sum(contacts, axis=0) - len(contacts) * self.waypoint
                ) / self.samples
        if self.waypoint is None or t >= self.deadline or self.holding(t):
            return
        dx, dy = self.waypoint - position[:2]
        self.bearing = math.remainder(math.atan2(dy, dx) - yaw, math.tau)
        alignment = max(0.0, math.cos(self.bearing)) ** 4
        distance = math.hypot(dx, dy)
        self.forward = min(0.27, max(0.0, (distance - self.reach_mm) * 0.55)) * alignment

    def taste(self, t, sweet_contact):
        if sweet_contact:
            self.hold_until = t + self.hold_s

    def holding(self, t):
        return t < self.hold_until - 1e-9

    def row(self, t):
        return {
            "tarsal_feeding_bearing_rad": self.bearing,
            "tarsal_feeding_forward": self.forward,
            "tarsal_feeding_samples": self.samples,
            "tarsal_feeding_target_mm": None if self.waypoint is None else self.waypoint.tolist(),
            "labellum_stance_hold": self.holding(t),
        }

    def reset(self):
        self.waypoint, self.samples = None, 0
        self.deadline = self.last_foot_s = self.hold_until = -math.inf
        self.bearing, self.forward = None, 0.0


@dataclass
class StopReadout:
    """Stop when the GABAergic walk-OFF candidates' mean rate exceeds ``threshold_hz`` (low-pass
    filtered over ``tau_s``). Use only if calibration rule R2 carries."""

    ids: list
    threshold_hz: float
    tau_s: float = 0.1
    filtered: float = 0.0
    stop: bool = False
    name: str = "stop"

    def __post_init__(self):
        if not self.ids or not (math.isfinite(self.threshold_hz) and self.threshold_hz > 0):
            raise ValueError("stop readout needs IDs and a positive threshold")

    @property
    def readout_ids(self) -> list:
        return list(self.ids)

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "brain", f"stop when walk-OFF candidate rate > {self.threshold_hz:g} Hz (calibrated)"
        )

    def read(self, rates, ctx: StepContext) -> dict:
        mean = sum(rates[i] for i in self.ids) / len(self.ids)
        self.filtered += -math.expm1(-ctx.dt / self.tau_s) * (mean - self.filtered)
        self.stop = self.filtered > self.threshold_hz
        return {"stop": self.stop}

    def row(self) -> dict:
        return {"walk_off_hz": round(self.filtered, 2), "stop": self.stop}

    def reset(self) -> None:
        self.filtered, self.stop = 0.0, False


@dataclass
class SpeedReadout:
    """Forward drive = ``clip(mean_rate / rest_hz, floor, ceiling)`` of walking descending
    neurons. ``rest_hz`` is their rate under the walking-state drive with no smell (calibration
    rule R3). Use only if R3 carries; otherwise keep the fixed forward drive."""

    ids: list
    rest_hz: float
    floor: float = 0.3
    ceiling: float = 1.5
    tau_s: float = 0.1
    filtered: float = 0.0
    forward: float = 1.0
    name: str = "speed"

    def __post_init__(self):
        if not self.ids or not (math.isfinite(self.rest_hz) and self.rest_hz > 0):
            raise ValueError("speed readout needs IDs and a positive rest rate")
        if not 0 <= self.floor <= self.ceiling:
            raise ValueError("floor must lie between 0 and ceiling")

    @property
    def readout_ids(self) -> list:
        return list(self.ids)

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "brain",
            f"forward drive = walking neurons' rate / {self.rest_hz:g} Hz (rest, calibrated), "
            "clipped",
            "Alvarez-Salvado et al. 2018 (speed rises in odor, direction only)",
        )

    def read(self, rates, ctx: StepContext) -> dict:
        mean = sum(rates[i] for i in self.ids) / len(self.ids)
        self.filtered += -math.expm1(-ctx.dt / self.tau_s) * (mean - self.filtered)
        self.forward = min(self.ceiling, max(self.floor, self.filtered / self.rest_hz))
        return {"forward": self.forward}

    def row(self) -> dict:
        return {"forward_drive": round(self.forward, 3)}

    def reset(self) -> None:
        self.filtered, self.forward = 0.0, 1.0


def make_feeding_parts(manifest: dict | None = None) -> dict:
    """The parts the calibration supports, ready for the loop: the labellum taste sense, the
    eat readout on all proboscis motor neurons (threshold from rule R4) and the stop stand-in.
    There is no speed readout: rule R3 failed, so the loop keeps its fixed forward drive."""
    m = manifest or load_manifest()
    return {
        "sense": LabellumTasteSense(m["sugar_ids"], m["bitter_ids"]),
        "eat": FeedingReadout(m["proboscis_motor_ids"], PROBOSCIS_THRESHOLD),
        "stop": StopStandIn(),
    }
