"""Measured olfactory receptor input: every receptor-neuron type, with adaptation.

``OrnSense`` replaces the hand-made single-curve ``parts.SmellSense`` (config
``orn_model = "measured"``). What it does, per antenna and per receptor-neuron (ORN) type:

1. Strength: the type's steady response to apple cider vinegar (ACV) at the reference
   concentration comes from ``configs/circuits/orn_responses_acv_v783.json``, built by
   ``scripts/build_orn_responses.py`` from DoOR (merged published recordings, Hallem & Carlson
   2006 among them) for the mixture's components (ethyl acetate, acetoin, acetic acid).
   Component responses add and are capped at the receptor's strongest known response.
2. Time: the odor intensity at the antenna is low-pass filtered (measured: the odor-to-ORN
   filter of an ab3A neuron is about 100 ms wide, Martelli et al. 2013; odor-to-field-potential
   filter half-width 105 ms, Nagel & Wilson 2011), then divided by one plus its own slower
   average (divisive gain control; measured: gain falls with the mean stimulus with exponent
   about -1, Gorur-Shandilya et al. 2017), then a Hill function (n = 1, Gorur-Shandilya et
   al. 2017), then a slow subtractive adaptation of the response that gives the undershoot
   (silent period) after the odor stops (Nagel & Wilson 2011: adaptation outlasts the response
   by seconds; Martelli et al. 2013: silent periods after stimulus offset).
3. Rest: every ORN fires ``orn_spontaneous_hz`` (8 Hz measured mean) with the response added
   and the slow adaptation subtracted (never below zero).

Measured: the response sizes (DoOR), the filter width, the gain-control exponent, n = 1, the
~0.5 peak-to-500 ms adaptation (Martelli et al. 2013, fast odorants). Hand-set (no
measurement for these numbers): the concentration at which the Hill function is half-maximal
(``orn_k``, in units of the food-centre intensity), the divisive and subtractive time
constants and gains (chosen so the step response adapts about 50% in 500 ms at moderate
intensity and goes silent for a few seconds after the odor stops), the glomerulus-to-odor
sensitivity being equal for all types, and two response sizes marked ``hand_set`` in the table.
"""

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .pipeline import Provenance, StepContext

DEFAULT_TABLE = Path("configs/circuits/orn_responses_acv_v783.json")


def type_responses(table: dict) -> dict:
    """Glomerulus -> steady response (Hz) to ACV at the reference concentration."""
    out = {}
    for glom, entries in table["glomeruli"].items():
        best = 0.0
        for entry in entries:
            total = sum(
                c["response_hz"]
                for c in entry["components"].values()
                if c.get("response_hz") is not None and c["response_hz"] > 0
            )
            rmax = entry.get("rmax_hz")
            if rmax is not None and not math.isnan(rmax):
                total = min(total, rmax)
            best = max(best, total)
        out[glom] = best
    return out


@dataclass
class OrnDynamics:
    """The time course of one antenna's receptor types (vectorised over types).

    ``step(c, dt)`` takes the odor intensity and returns each type's response in Hz above
    rest (negative values are the slow adaptation's undershoot, before the floor at zero).
    """

    strength_hz: np.ndarray
    k: float = 0.1
    hill: float = 1.0
    lp_tau_s: float = 0.1
    adapt_tau_s: float = 0.5
    adapt_ka: float = 0.03
    sub_gain: float = 0.4
    sub_tau_s: float = 3.0
    x: np.ndarray = field(init=False)
    a: np.ndarray = field(init=False)
    s: np.ndarray = field(init=False)

    def __post_init__(self):
        for name in ("k", "hill", "lp_tau_s", "adapt_tau_s", "adapt_ka", "sub_tau_s"):
            if not (math.isfinite(getattr(self, name)) and getattr(self, name) > 0):
                raise ValueError(f"{name} must be finite and positive")
        if not (math.isfinite(self.sub_gain) and 0 <= self.sub_gain < 1):
            raise ValueError("sub_gain must be in [0, 1)")
        n = len(self.strength_hz)
        self.x, self.a, self.s = np.zeros(n), np.zeros(n), np.zeros(n)

    def step(self, intensity: float, dt: float) -> np.ndarray:
        if not math.isfinite(intensity) or intensity < 0:
            raise ValueError("Odor intensity must be finite and nonnegative")
        self.x += -math.expm1(-dt / self.lp_tau_s) * (intensity - self.x)
        self.a += -math.expm1(-dt / self.adapt_tau_s) * (self.x - self.a)
        y = self.x / (1.0 + self.a / self.adapt_ka)
        frac = y**self.hill / (y**self.hill + self.k**self.hill)
        response = self.strength_hz * frac
        self.s += -math.expm1(-dt / self.sub_tau_s) * (response - self.s)
        return response - self.sub_gain * self.s


@dataclass
class OrnSense:
    """Odor intensity at each antenna -> every ORN type's measured response with adaptation."""

    table_path: Path = DEFAULT_TABLE
    spontaneous_hz: float = 8.0
    dataset: Path | None = None
    params: dict = field(default_factory=dict)
    name: str = "smell"
    groups: dict = field(default_factory=dict)
    dynamics: dict = field(default_factory=dict)
    rate_hz: dict = field(default_factory=lambda: {"left": {}, "right": {}})
    stimulus_hz: list = field(default_factory=lambda: [0.0, 0.0])
    watch: str = "DM1"
    annotation_loader: object = field(default=None, repr=False)

    def __post_init__(self):
        if not (math.isfinite(self.spontaneous_hz) and self.spontaneous_hz >= 0):
            raise ValueError("orn_spontaneous_hz must be finite and nonnegative")
        table = json.loads(Path(self.table_path).read_text(encoding="utf-8"))
        self.response = type_responses(table)

    def attach(self, brain, body) -> None:
        from .brain import antennal_lobe

        ann = getattr(brain, "mirrored_orn_annotations", None)
        if ann is None:
            ann = (self.annotation_loader or antennal_lobe.load_annotations)(self.dataset)
        simulated = set(brain.neuron_ids)
        types = ann.cell_type.fillna("")
        self.types = sorted({t[4:] for t in types if t.startswith("ORN_")})
        strength = np.array([self.response.get(t, 0.0) for t in self.types])
        for side in ("left", "right"):
            self.dynamics[side] = OrnDynamics(strength, **self.params)
            self.groups[side] = [
                np.array(
                    [
                        i
                        for i in ann.index[(types == f"ORN_{t}") & (ann.side == side)]
                        if i in simulated
                    ],
                    dtype=object,
                )
                for t in self.types
            ]

    @property
    def provenance(self) -> Provenance:
        return Provenance(
            "measured",
            "odor -> every receptor type's response to ACV components (DoOR), with filter, "
            "divisive and subtractive adaptation, resting rate "
            f"{self.spontaneous_hz:g} Hz; half-maximal concentration and adaptation time "
            "constants hand-set",
            "DoOR 2.0 (Muench & Galizia 2016); Nagel & Wilson 2011; Gorur-Shandilya et al. 2017; "
            "Martelli et al. 2013; Faucher et al. 2013 for the components",
        )

    @property
    def ids(self) -> set:
        return {i for g in self.groups.values() for ids in g for i in ids}

    def stimulus(self, ctx: StepContext) -> dict:
        rates = {}
        for side, c in zip(("left", "right"), ctx.odor, strict=True):
            delta = self.dynamics[side].step(c, ctx.dt)
            total = np.maximum(0.0, self.spontaneous_hz + delta)
            self.rate_hz[side] = dict(zip(self.types, total.tolist(), strict=True))
            for hz, ids in zip(total, self.groups[side], strict=True):
                if hz > 0:
                    rates.update(dict.fromkeys(ids, float(hz)))
        self.stimulus_hz = [self.rate_hz["left"][self.watch], self.rate_hz["right"][self.watch]]
        return rates

    def row(self) -> dict:
        return {"stimulus_rate_hz": self.stimulus_hz}

    def reset(self) -> None:
        pass  # adaptation is physical state; it carries across foods


@dataclass
class BrainActivityMonitor:
    """Records, each step, the whole brain's mean firing rate and the rates of the vinegar
    relay neurons, the excitatory local neurons and FB5AB (config ``activity_monitor``).
    Measures only: it sends no input and no readout uses it. Used to see runaway (seizure-like)
    activity."""

    dataset: Path | None = None
    name: str = "brain_activity"
    brain: object = None
    groups: dict = field(default_factory=dict)
    last: dict = field(default_factory=dict)
    provenance: Provenance = field(
        default_factory=lambda: Provenance("measured", "records brain-wide and antennal-lobe rates")
    )

    def attach(self, brain, body) -> None:
        from .brain import antennal_lobe

        table = antennal_lobe.load_annotations(self.dataset)
        pos = {x: i for i, x in enumerate(brain.neuron_ids)}
        ct = table.cell_type.fillna("")
        vinegar = ("DM1", "DM4", "DP1m", "DM2", "VA2", "VM2")
        masks = {
            "pn_vinegar": (table.cell_class == "ALPN")
            & ct.str.match("^(" + "|".join(vinegar) + ")_"),
            "alln_excitatory": (table.cell_class == "ALLN")
            & table.top_nt.isin(["acetylcholine", "dopamine", "serotonin", "octopamine"]),
            "fb5ab": ct == "FB5AB",
        }
        self.brain = brain
        self.groups = {
            g: np.array([pos[i] for i in table.index[m] if i in pos]) for g, m in masks.items()
        }

    def __getstate__(self):
        state = dict(self.__dict__)
        state["brain"] = None  # reconnected on attach
        return state

    def stimulus(self, ctx: StepContext) -> dict:
        counts = getattr(self.brain, "last_all_counts", None)
        if counts is not None and ctx.dt > 0:
            self.last = {"brain_mean_hz": float(counts.mean() / ctx.dt)}
            for g, idx in self.groups.items():
                self.last[f"{g}_hz"] = float(counts[idx].mean() / ctx.dt) if len(idx) else 0.0
        return {}

    def row(self) -> dict:
        return dict(self.last)

    def reset(self) -> None:
        pass
