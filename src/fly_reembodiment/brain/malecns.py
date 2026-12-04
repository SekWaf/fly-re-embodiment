"""MaleCNS v1.0 whole-CNS signed-count model and its identified sensory/motor groups."""

from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa

from .data import sha256_file
from .fast import FastBrain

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


def model(dataset: Path, table: pd.DataFrame, readout_ids, *, seed: int) -> FastBrain:
    """Use every annotated endpoint with a known fast transmitter sign."""
    from ..slots import acquire_brain_slot

    acquire_brain_slot("MaleCNS v1.0")
    transmitters = pd.read_feather(
        checked_file(dataset, TRANSMITTERS), columns=["body", "consensus_nt"]
    )
    transmitters.body = transmitters.body.astype(str)
    signs = transmitters.set_index("body").consensus_nt.reindex(table.index).map(SIGNS)
    signs = signs.fillna(0).to_numpy(dtype=np.int8)
    index = pd.Index(table.index.astype(np.int64))
    pre, post, signed = [], [], []
    unspecified = 0
    with pa.memory_map(str(checked_file(dataset, CONNECTIONS)), "r") as handle:
        reader = pa.ipc.open_file(handle)
        for number in range(reader.num_record_batches):
            batch = reader.get_batch(number)
            a = index.get_indexer(batch.column("body_pre").to_numpy())
            b = index.get_indexer(batch.column("body_post").to_numpy())
            annotated = (a >= 0) & (b >= 0)
            known = signs[np.maximum(a, 0)] != 0
            unspecified += int(np.count_nonzero(annotated & ~known))
            keep = annotated & known
            pre.append(a[keep].astype(np.int32))
            post.append(b[keep].astype(np.int32))
            signed.append(batch.column("weight").to_numpy()[keep] * signs[a[keep]])
    provenance = {
        "kind": "published_malecns_v1.0_signed_model",
        "source": SOURCE,
        "files_sha256": FILES,
        "transmitter_signs": SIGNS,
        "omitted_annotated_edges_without_fast_sign": unspecified,
        "license": "CC BY 4.0",
    }
    return FastBrain.from_signed_counts(
        dataset,
        table.index,
        readout_ids,
        np.concatenate(pre),
        np.concatenate(post),
        np.concatenate(signed).astype(float),
        provenance,
        seed=seed,
    )
