"""Closed-loop parts: senses in, brain, readouts out, one behaviour chooser.

Every coupling step (``coupling_s``, normally 20 ms) runs, in order:

    body.observe() -> chooser decides eating (world contact or last step's signals)
    -> StepContext -> each Sense.stimulus(ctx) -> merged Poisson rates by neuron ID
    -> brain.step(dt, rates) -> each Readout.read(rates, ReadoutContext) -> signals
    -> chooser turns signals into the body command for the NEXT interval (sample-and-hold,
    ARCHITECTURE.md "Timing").

A Sense turns what the body senses into input rates of identified neurons; it never moves
the body. A Readout turns the brain's firing into a named signal ("turn", "forward",
"eat", "stop", "groom", ...); it gets only rates, spike counts, time and the eating state,
never the world, so every behaviour it causes passed through neurons. Two readouts may not
emit the same signal. The behaviour chooser (foraging.BehaviourChooser) is the one place
that combines signals into a body command.

Lifecycle: parts are built from the configuration alone (so the brain can be built with
every readout's neurons), then ``attach(brain, body)`` is called once both exist, then
``reset()`` when a new food appears, and ``close()`` at the end (always, also on errors).
Parts are pickled into save points; a part holding a process or handle must drop it in
``__getstate__`` and reconnect in ``attach``/on first use.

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
    """What the senses may use this step."""

    t: float
    dt: float
    obs: object  # interfaces.Observation
    body: object  # physics.FlyGymBody: feet_mm(), ommatidia(), sim
    food: object  # foraging.FoodPatch being sought
    odor: tuple[float, float] = (0.0, 0.0)  # left, right antenna intensity
    wind_from_rad: float | None = None
    eating: bool = False
    extra: dict = field(default_factory=dict)  # scene values (e.g. feet_on_food)


@dataclass(frozen=True)
class ReadoutContext:
    """All a readout may know besides the rates: no world, no body."""

    t: float
    dt: float
    eating: bool
    spike_counts: Mapping[str, int]
    spike_times_s: Mapping[str, tuple[float, ...]] = field(default_factory=dict)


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
    readout_ids: list  # neuron IDs whose rates this readout needs; the brain records them

    def read(self, rates: Mapping[str, float], ctx: ReadoutContext) -> dict:
        """This step's signals, for example {"turn": 0.2} or {"eat": True}."""

    def row(self) -> dict: ...

    def reset(self) -> None: ...


def attach(part, brain, body) -> None:
    hook = getattr(part, "attach", None)
    if hook is not None:
        hook(brain, body)


def close(part) -> None:
    hook = getattr(part, "close", None)
    if hook is not None:
        hook()


def merge_stimuli(parts: list[tuple[str, dict]], exclusive=()) -> dict[str, float]:
    """Combine the senses' rates; a neuron driven by several senses gets the highest rate
    (for example wind and dust both on Johnston's organ). A sense named in ``exclusive``
    must be the only one driving its neurons (smell sets receptor rates exactly)."""
    merged, owners = {}, {}
    for name, rates in parts:
        for neuron, hz in rates.items():
            before = owners.setdefault(neuron, [])
            if before and (name in exclusive or any(o in exclusive for o in before)):
                raise ValueError(
                    f"Extra sensory input overlaps the smell neurons: {neuron} is driven by "
                    f"{', '.join(before)} and {name}"
                )
            before.append(name)
            merged[neuron] = max(float(hz), merged.get(neuron, 0.0))
    return merged


def collect_signals(readouts, rates, ctx: ReadoutContext) -> dict:
    """Every readout's signals; two readouts emitting the same signal is a wiring error."""
    signals, source = {}, {}
    for readout in readouts:
        for key, value in readout.read(rates, ctx).items():
            if key in source:
                raise ValueError(f"readouts {source[key]} and {readout.name} both emit {key!r}")
            source[key] = readout.name
            signals[key] = value
    return signals


def check_readouts(readouts, brain_readout_ids) -> None:
    """Fail at startup, not mid-run, if a readout needs a neuron the brain does not record."""
    recorded = set(brain_readout_ids)
    for readout in readouts:
        missing = [i for i in readout.readout_ids if i not in recorded]
        if missing:
            raise ValueError(f"{readout.name} needs unrecorded neurons {missing[:3]}")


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
