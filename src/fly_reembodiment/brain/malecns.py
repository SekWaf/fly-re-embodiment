"""MaleCNS v1.0 whole-CNS signed-count model and its identified sensory/motor groups."""

from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa

from . import antennal_lobe
from .data import sha256_file
from .fast import EDGE_BLOCK_ROWS, FastBrain

SOURCE = "https://storage.googleapis.com/flyem-male-cns/v1.0/connectome-data/flat-connectome/"
FILES = {
    "body-annotations-male-cns-v1.0-minconf-0.5.feather": "2177e246113e4cfbf1e7772ec37c6da1955ff22e8063d0b1f833101f99a9a3b2",
    "body-neurotransmitters-male-cns-v1.0.feather": "95c9289220663abeb3409f3ad9e5a7f8a53f8093f5139d15502cd08da8879621",
    "connectome-weights-male-cns-v1.0-minconf-0.5.feather": "e35da783d1c686b2b58b3b87cd6a403ae43bfcfba8bff28e08ef752c1a56afc1",
}
ANNOTATIONS, TRANSMITTERS, CONNECTIONS = FILES
SIGNS = {"acetylcholine": 1, "gaba": -1, "glutamate": -1, "histamine": -1}
SIDES = {"L": "left", "R": "right"}


def checked_file(dataset: Path, name: str) -> Path:
    path = Path(dataset) / name
    if sha256_file(path) != FILES[name]:
        raise ValueError(f"MaleCNS v1.0 SHA256 mismatch: {path}")
    return path


def annotations(dataset: Path) -> pd.DataFrame:
    """All 166,700 annotated neurons; use sensory root side and motor soma side."""
    table = pd.read_feather(checked_file(dataset, ANNOTATIONS))
    table = table.loc[table.superclass.notna()].sort_values("bodyId").set_index("bodyId")
    table.index = table.index.astype(str)
    table["side"] = table.rootSide.map(SIDES).fillna(table.somaSide.map(SIDES))
    table["cell_type"] = table.type.where(table.flywireType != "CB0257", "CB0257")
    table["hemibrain_type"] = table.hemibrainType
    return table


def circuit(table: pd.DataFrame) -> dict:
    """Bindings by published cell identity, including pharyngeal pump motor neurons."""
    steering = {
        side: list(table.index[table.type.isin(("DNa01", "DNa02")) & (table.side == side)])
        for side in SIDES.values()
    }
    # The local Gr64f-like and ascending Gr61a-like leg sweet pathways both sample sucrose.
    tarsi = table[table.type.isin(("LgLG4", "LgAG2"))]
    leg_sugar = {
        prefix + leg: list(tarsi.index[(tarsi.rootSide == side) & (tarsi.entryNerve == nerve)])
        for prefix, side in (("l", "L"), ("r", "R"))
        for leg, nerve in (("f", "ProLN"), ("m", "MesoLN"), ("h", "MetaLN"))
    }
    result = {
        "steering_ids": steering,
        "readout_ids": [*steering["left"], *steering["right"]],
        "sugar_ids": list(table.index[table.type.isin(("LB3b", "LB3c"))]),
        "bitter_ids": list(table.index[table.type.isin(("LB1a", "LB1b", "LB1c", "LB1d"))]),
        "proboscis_motor_ids": list(table.index[table.type.isin(("MN9", "MN4a", "MN6"))]),
        "pump_motor_ids": list(table.index[table.type.isin(("MN11D", "MN11V"))]),
        "leg_sugar_ids": leg_sugar,
    }
    if not all(result.values()) or not all(steering.values()) or not all(leg_sugar.values()):
        raise ValueError("MaleCNS sensory or motor group is missing")
    return result


def pharyngeal_fill_ids(table: pd.DataFrame) -> tuple[str, ...]:
    """Bind atlas-labeled MN12D and the published leading MN12V match."""
    leading = "10047"  # Sui et al., doi:10.1038/s41593-026-02412-y, Supplementary Fig. 5b
    if (
        leading not in table.index
        or table.at[leading, "flywireType"] != "CB0904"
        or table.at[leading, "exitNerve"] != "PhN"
    ):
        raise ValueError("Published MN12V match is absent from the pinned MaleCNS annotations")
    dorsal = tuple(table.index[table.type.eq("MN12D")])
    if not dorsal:
        raise ValueError("MN12D is absent from the pinned MaleCNS annotations")
    return (*dorsal, leading)


def labellar_abductor_ids(table: pd.DataFrame) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Return the ipsilateral labellar abductor motor cells in left/right order."""
    motors = table.loc[table.type.eq("MN7") & table.flywireType.eq("CB0762") & table.exitNerve.eq("MxLbN")]
    left = tuple(motors.index[motors.somaSide.eq("L")])
    right = tuple(motors.index[motors.somaSide.eq("R")])
    if len(left) != 2 or len(right) != 2:
        raise ValueError("The pinned MaleCNS dataset must identify two MN7 abductor cells per side")
    return left, right


def model(
    dataset: Path,
    table: pd.DataFrame,
    readout_ids,
    *,
    seed: int,
    antennal_lobe_variant: str = "source",
    receptor_factor: float = 1.0,
    al_feedback_scale: float = 1.0,
    al_gap_total: float = 0.0,
) -> FastBrain:
    """Use every annotated endpoint with a known fast transmitter sign."""
    from ..slots import acquire_brain_slot

    if not np.isfinite(al_gap_total) or al_gap_total < 0:
        raise ValueError("al_gap_total must be finite and nonnegative")

    acquire_brain_slot("MaleCNS v1.0")
    transmitters = pd.read_feather(
        checked_file(dataset, TRANSMITTERS), columns=["body", "consensus_nt"]
    )
    transmitters.body = transmitters.body.astype(str)
    signs = transmitters.set_index("body").consensus_nt.reindex(table.index).map(SIGNS)
    signs = signs.fillna(0).to_numpy(dtype=np.int8)
    index = pd.Index(table.index.astype(np.int64))
    with pa.memory_map(str(checked_file(dataset, CONNECTIONS)), "r") as handle:
        presynaptic, postsynaptic, counts, unspecified = _signed_connections(
            pa.ipc.open_file(handle),
            index,
            signs,
        )
    provenance = {
        "kind": "published_malecns_v1.0_signed_model",
        "source": SOURCE,
        "files_sha256": FILES,
        "transmitter_signs": SIGNS,
        "omitted_annotated_edges_without_fast_sign": unspecified,
        "license": "CC BY 4.0",
    }
    brain = FastBrain.from_signed_counts(
        dataset, table.index, readout_ids, presynaptic, postsynaptic, counts, provenance, seed=seed
    )
    if (antennal_lobe_variant, receptor_factor, al_feedback_scale, al_gap_total) != (
        "source",
        1.0,
        1.0,
        0.0,
    ):
        _configure_antennal_lobe(
            brain,
            table,
            presynaptic,
            postsynaptic,
            counts,
            variant=antennal_lobe_variant,
            receptor_factor=receptor_factor,
            feedback_scale=al_feedback_scale,
            gap_total=al_gap_total,
        )
    return brain


def _signed_connections(reader, index, signs):
    """Fill the final graph in source order without retaining duplicate full-size arrays."""

    def mapped_rows(batch):
        pre = index.get_indexer(batch.column("body_pre").to_numpy())
        post = index.get_indexer(batch.column("body_post").to_numpy())
        annotated = (pre >= 0) & (post >= 0)
        known = signs[np.maximum(pre, 0)] != 0
        return pre, post, annotated, known

    sizes = []
    unspecified = 0
    for number in range(reader.num_record_batches):
        _, _, annotated, known = mapped_rows(reader.get_batch(number))
        sizes.append(int(np.count_nonzero(annotated & known)))
        unspecified += int(np.count_nonzero(annotated & ~known))

    total = sum(sizes)
    presynaptic = np.empty(total, dtype=np.int32)
    postsynaptic = np.empty(total, dtype=np.int32)
    counts = np.empty(total, dtype=float)
    offset = 0
    for number, size in enumerate(sizes):
        if not size:
            continue
        batch = reader.get_batch(number)
        pre, post, annotated, known = mapped_rows(batch)
        keep = annotated & known
        destination = slice(offset, offset + size)
        presynaptic[destination] = pre[keep]
        postsynaptic[destination] = post[keep]
        counts[destination] = batch.column("weight").to_numpy()[keep] * signs[pre[keep]]
        offset += size
    return presynaptic, postsynaptic, counts, unspecified


def _configure_antennal_lobe(
    brain, table, pre, post, counts, *, variant, receptor_factor, feedback_scale, gap_total
):
    table = table.rename(columns={"class": "cell_class"})
    receptor = table.cell_type.str.startswith("ORN_", na=False).to_numpy(dtype=bool)
    local_or_relay = table.cell_class.isin(antennal_lobe.AL_LOCAL_CLASSES).to_numpy()
    relevant_blocks = []
    for start in range(0, len(pre), EDGE_BLOCK_ROWS):
        stop = start + EDGE_BLOCK_ROWS
        left, right = pre[start:stop], post[start:stop]
        relevant = receptor[left] | receptor[right] | (local_or_relay[left] & local_or_relay[right])
        relevant_blocks.append(start + np.flatnonzero(relevant))
    relevant = np.concatenate(relevant_blocks)
    ids = table.index.to_numpy()
    rows = pd.DataFrame(
        {
            "pre": ids[pre[relevant]],
            "post": ids[post[relevant]],
            "excitatory": counts[relevant] > 0,
            "synapses": np.abs(counts[relevant]),
        }
    )
    factors, _ = antennal_lobe.variant_factors(
        rows, table, variant, receptor_factor, feedback_scale
    )
    if (variant, receptor_factor, feedback_scale) != ("source", 1.0, 1.0):
        brain.scale_weight_rows(
            relevant, factors,
            label=(
                f"MaleCNS antennal lobe {variant}, receptor output x{receptor_factor:g}, "
                f"remaining feedback x{feedback_scale:g}"
            ),
        )
    if gap_total:
        pairs, strengths = antennal_lobe.gap_junction_strengths(rows, table, gap_total)
        brain.add_gap_junctions(
            pairs, strengths, label=f"MaleCNS eLN-PN gap junctions, total {gap_total:g}"
        )
