"""Closed-loop parts: senses in, brain, readouts out, one behaviour chooser.

Every coupling step (``coupling_s``, normally 20 ms) runs, in order:

    body.observe() -> StepContext -> each Sense.stimulus(ctx) -> merged Poisson rates by
    neuron ID -> brain.step(dt, rates) -> each Readout.read(rates, ctx) -> choose_behaviour()
    -> body command for the NEXT interval (sample-and-hold, ARCHITECTURE.md "Timing").

A Sense turns what the body senses into input rates of identified neurons; it never moves
the body. A Readout turns the brain's firing into a signal (turn, speed, eat, groom, stop);
it never sees the world, only rates, so every behaviour it causes passed through neurons.
The behaviour chooser is the one place that combines readouts into a body command.

Each part states its provenance, so the run manifest lists exactly which steps are the
brain, which are measured, and which are hand-made or stand-ins (stage 4 of the plan
removes hand-made parts one by one and reruns the checks).
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol

KINDS = ("brain", "measured", "hand-made", "stand-in")


@dataclass(frozen=True)
class Provenance:
    """``kind``: brain (computed by the connectome model), measured (a number or rule from
    fly recordings, cited in ``source``), hand-made (our design choice), stand-in (replaces
    a real fly part missing from the model, such as the nerve cord)."""

    kind: str
    what: str
    source: str = ""

    def __post_init__(self):
        if self.kind not in KINDS:
            raise ValueError(f"provenance kind must be one of {KINDS}")
        if not self.what.strip():
            raise ValueError("provenance needs a plain description")


@dataclass
class StepContext:
    """What the senses may use this step. Readouts get it too, but only for time and the
    eating state; a readout that used the world would bypass the brain."""

    t: float
    dt: float
    obs: object  # interfaces.Observation
    body: object  # physics.FlyGymBody: feet_mm(), ommatidia(), sim
    food: object  # foraging.FoodPatch being sought
    odor: tuple[float, float] = (0.0, 0.0)  # left, right antenna intensity
    wind_from_rad: float | None = None
    eating: bool = False
    extra: dict = field(default_factory=dict)  # scene-specific values, recorded by parts


class Sense(Protocol):
    name: str
    provenance: Provenance

    def stimulus(self, ctx: StepContext) -> dict[str, float]:
        """Poisson rates (Hz) by neuron root ID for this step; {} when silent."""

    def row(self) -> dict:
        """Values to record in this step's trace row (JSON-serialisable)."""

    def reset(self) -> None:
        """Called when a new food appears."""


class Readout(Protocol):
    name: str
    provenance: Provenance
    readout_ids: list  # neuron IDs whose rates this readout needs every step

    def read(self, rates: Mapping[str, float], ctx: StepContext) -> dict:
        """This step's signal, for example {"turn": 0.2} or {"eat": True}."""

    def row(self) -> dict: ...

    def reset(self) -> None: ...


def merge_stimuli(parts: list[tuple[str, dict]], exclusive=()) -> dict[str, float]:
    """Combine the senses' rates; a neuron driven by several senses gets the highest rate
    (for example wind and dust both on Johnston's organ). A sense named in ``exclusive``
    must be the only one driving its neurons (smell sets receptor rates exactly)."""
    merged, owner = {}, {}
    for name, rates in parts:
        for neuron, hz in rates.items():
            if neuron in owner and (name in exclusive or owner[neuron] in exclusive):
                raise ValueError(f"Extra sensory input overlaps the {owner[neuron]} neurons")
            owner.setdefault(neuron, name)
            merged[neuron] = max(float(hz), merged.get(neuron, 0.0))
    return merged


def ledger(parts) -> list[dict]:
    """The run manifest's list of parts and where each comes from."""
    return [
        {
            "part": p.name,
            "kind": p.provenance.kind,
            "what": p.provenance.what,
            "source": p.provenance.source,
        }
        for p in parts
    ]
