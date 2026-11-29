"""Ascending-neuron state sense: tell the brain what the body is doing (docs/tracks/ascending.md).

Real flies report walking, resting, turning and proboscis extension to the brain through
ascending neurons (ANs) of the nerve cord (Chen et al. 2023, Nat Neurosci 26:682-695: most ANs
encode walking and resting; some turning, eye grooming and proboscis extension; a turn AN is more
active on the side of the turn). The model's ~2,300 ANs get no input otherwise.

``match_ascending`` picks AN groups from the pinned FlyWire v783 annotation table. The paper gives
no FlyWire (or hemibrain) identities for its driver lines, only the brain neuropils each class
innervates and its laterality in the nerve cord, so every match here is by neuropil name in the
annotation (AN_<neuropil>_<n>) and is LOW confidence; see ``MATCHES`` for the exact rule and
confidence of each group.

``AscendingStateSense`` drives those groups from the body's observed state each step (position and
yaw of ``ctx.obs``, never the commanded drive): walking vs resting from low-passed ground speed,
turn from low-passed yaw rate, proboscis extension from ``ctx.extra["proboscis_extended"]`` (no
body signal exists yet, so it stays off). Chen et al. report calcium imaging only, with no firing
rates, so the active rate is hand-set and labelled.
"""

import math
from dataclasses import dataclass, field

from .pipeline import Provenance, StepContext

SOURCE = "Chen et al. 2023 Nat Neurosci 26:682-695 (PMC10076225), read on PMC"

ASCENDING_KEYS = {
    "active_hz",
    "speed_threshold_mm_s",
    "speed_tau_s",
    "yaw_tau_s",
    "yaw_scale_rad_s",
    "groups",
    "turn_mirror",
}
GROUPS = ("walk", "rest", "turn", "pe")

# How each group is matched. All of them are LOW confidence: neuropil names only.
MATCHES = {
    "rest": {
        "rule": "cell_sub_class == AN_AVLP (axons end mainly in the anterior ventrolateral protocerebrum)",
        "paper": "rest ANs (SS27485) 'almost exclusively target the brain's AVLP'; puff ANs "
        "(SS36112) also end in AVLP, so this set also holds puff neurons",
        "confidence": "low",
    },
    "walk": {
        "rule": "cell_sub_class == AN_GNG (axons end in the gnathal ganglia)",
        "paper": "walk ANs (SS29579) end in the GNG and innervate T2 bilaterally; the paper also "
        "says AVLP is informed of walking and resting, and most ANs encode walking",
        "confidence": "low (many other AN types end in the GNG; PE and eye-groom ANs too)",
    },
    "turn": {
        "rule": "cell_type names WED (AN_GNG_WED, AN_WED_GNG, AN_VES_WED, AN_IPS_WED)",
        "paper": "turn ANs (SS51046) end in GNG and WED, and 'only turn ANs project to WED'; "
        "unilateral in T1/T2; the ipsilateral one is more active in a turn",
        "confidence": "low-medium (the only neuropil unique to one class)",
    },
    "pe": {
        "rule": "cell_type names PRW (AN_GNG_PRW, AN_FLA_PRW, AN_PRW_FLA)",
        "paper": "PE ANs (SS31232) end in the GNG; the PRW (prow, a feeding neuropil) is a guess "
        "of ours, not from the paper",
        "confidence": "very low (UNVERIFIED guess)",
    },
}


def match_ascending(table) -> dict:
    """{group: {"left": [root IDs], "right": [...]}} from the annotation table (see MATCHES)."""
    ct = table.cell_type.fillna("")
    sub = table.cell_sub_class.fillna("")
    is_an = table.super_class.isin(["ascending", "sensory_ascending"]) & (table.cell_class == "AN")
    masks = {
        "rest": is_an & (sub == "AN_AVLP"),
        "walk": is_an & (sub == "AN_GNG"),
        "turn": is_an & ct.str.contains("WED"),
        "pe": is_an & ct.str.contains("PRW"),
    }
    return {
        g: {s: sorted(table.index[m & (table.side == s)]) for s in ("left", "right")}
        for g, m in masks.items()
    }


@dataclass
class AscendingStateSense:
    """Drive AN groups from the body's observed walking, turning and proboscis state.

    walk group at ``active_hz`` while the low-passed ground speed is at least
    ``speed_threshold_mm_s``; rest group at ``active_hz`` otherwise (both hand-set, binary as in
    Chen et al.: walk ANs follow walking epochs, rest ANs follow resting). Turn group: side s gets
    ``active_hz * clip(0.5 + 0.5 * s * tanh(yaw_rate / yaw_scale_rad_s), 0, 1)`` with s = +1 for
    the left side when yaw rate is positive (left turn), so both sides fire at half rate when
    walking straight and the ipsilateral side more in a turn (Chen et al.). ``turn_mirror`` swaps
    the side convention (control). PE group at ``active_hz`` while ``ctx.extra`` says the proboscis
    is extended.
    """

    ids: dict  # group -> {"left": [...], "right": [...]}
    active_hz: float = 100.0
    speed_threshold_mm_s: float = 1.0
    speed_tau_s: float = 0.2
    yaw_tau_s: float = 0.1
    yaw_scale_rad_s: float = 1.5
    turn_mirror: bool = False
    name: str = "ascending_state"
    prev: tuple | None = field(default=None, repr=False)
    speed_mm_s: float = 0.0
    yaw_rate: float = 0.0
    walking: bool = False
    last_hz: dict = field(default_factory=dict)

    def __post_init__(self):
        if not (math.isfinite(self.active_hz) and 0 < self.active_hz <= 10000):
            raise ValueError("active_hz must be finite and in (0, 10000]")
        for value in (self.speed_threshold_mm_s, self.yaw_scale_rad_s):
            if not (math.isfinite(value) and value > 0):
                raise ValueError("speed threshold and yaw scale must be positive")
        if not (self.speed_tau_s >= 0 and self.yaw_tau_s >= 0):
            raise ValueError("time constants must be nonnegative")
        for group, sides in self.ids.items():
            if group not in GROUPS:
                raise ValueError(f"unknown ascending group {group!r}")
            if not any(sides.get(s) for s in ("left", "right")):
                raise ValueError(f"ascending group {group!r} has no neurons")

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "hand-made",
            f"AN groups {sorted(self.ids)} at {self.active_hz:g} Hz (hand-set; no firing rates "
            "published) driven by the body's walking, turning (yaw rate) and proboscis state; "
            "neuron groups matched by neuropil name only (low confidence)",
            SOURCE,
        )

    def _smooth(self, old: float, new: float, tau: float, dt: float) -> float:
        return new if tau == 0 else old - math.expm1(-dt / tau) * (new - old)

    def _body_state(self, ctx: StepContext) -> None:
        obs = ctx.obs
        now = (obs.position_mm[0], obs.position_mm[1], obs.yaw_rad)
        if self.prev is not None and ctx.dt > 0:
            speed = math.hypot(now[0] - self.prev[0], now[1] - self.prev[1]) / ctx.dt
            dyaw = math.atan2(math.sin(now[2] - self.prev[2]), math.cos(now[2] - self.prev[2]))
            self.speed_mm_s = self._smooth(self.speed_mm_s, speed, self.speed_tau_s, ctx.dt)
            self.yaw_rate = self._smooth(self.yaw_rate, dyaw / ctx.dt, self.yaw_tau_s, ctx.dt)
        self.prev = now
        self.walking = self.speed_mm_s >= self.speed_threshold_mm_s

    def stimulus(self, ctx: StepContext) -> dict[str, float]:
        self._body_state(ctx)
        hz = self.active_hz
        out: dict[str, float] = {}

        def drive(group: str, side_rates: dict) -> None:
            for side, rate in side_rates.items():
                if rate > 0:
                    out.update(dict.fromkeys(self.ids[group].get(side, ()), rate))

        if "walk" in self.ids and self.walking:
            drive("walk", {"left": hz, "right": hz})
        if "rest" in self.ids and not self.walking:
            drive("rest", {"left": hz, "right": hz})
        if "turn" in self.ids and self.walking:
            lean = math.tanh(self.yaw_rate / self.yaw_scale_rad_s)
            lean = -lean if self.turn_mirror else lean
            drive(
                "turn",
                {
                    "left": hz * min(1.0, max(0.0, 0.5 + 0.5 * lean)),
                    "right": hz * min(1.0, max(0.0, 0.5 - 0.5 * lean)),
                },
            )
        if "pe" in self.ids and ctx.extra.get("proboscis_extended"):
            drive("pe", {"left": hz, "right": hz})
        self.last_hz = {
            g: max((out.get(i, 0.0) for s in v.values() for i in s), default=0.0)
            for g, v in self.ids.items()
        }
        return out

    def row(self) -> dict:
        return {
            "an_walking": self.walking,
            "an_speed_mm_s": round(self.speed_mm_s, 3),
            "an_yaw_rate_rad_s": round(self.yaw_rate, 3),
            "an_group_hz": {k: round(v, 1) for k, v in self.last_hz.items()},
        }

    def reset(self) -> None:
        self.prev = None
        self.speed_mm_s = 0.0
        self.yaw_rate = 0.0
        self.walking = False


def build_ascending(spec: dict, dataset) -> AscendingStateSense:
    """The sense for ``config["ascending_state"]`` (a dict, keys in ``ASCENDING_KEYS``)."""
    from .brain import antennal_lobe as al

    unknown = set(spec) - ASCENDING_KEYS
    if unknown:
        raise ValueError(f"ascending_state: unknown keys {sorted(unknown)}")
    groups = list(spec.get("groups", ["walk", "rest", "turn"]))
    bad = [g for g in groups if g not in GROUPS]
    if bad:
        raise ValueError(f"ascending_state: unknown groups {bad}; use {GROUPS}")
    matched = match_ascending(al.load_annotations(dataset))
    return AscendingStateSense(
        {g: matched[g] for g in groups},
        float(spec.get("active_hz", 100.0)),
        float(spec.get("speed_threshold_mm_s", 1.0)),
        float(spec.get("speed_tau_s", 0.2)),
        float(spec.get("yaw_tau_s", 0.1)),
        float(spec.get("yaw_scale_rad_s", 1.5)),
        bool(spec.get("turn_mirror", False)),
    )


def factory(config: dict, dataset, circuit) -> list:
    """``extra_parts = ["fly_reembodiment.ascending:factory"]`` plus ``ascending_state = {...}``.
    Without the ``ascending_state`` key it adds nothing. The hand-set ``dn_drive_hz`` stand-in
    stays on unless the config drops it (the test in runs/ascending-walk asks whether it can)."""
    spec = config.get("ascending_state")
    return [build_ascending(spec, dataset)] if spec is not None else []
