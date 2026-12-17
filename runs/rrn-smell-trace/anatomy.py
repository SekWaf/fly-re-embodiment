"""Freeze the relay and inhibitory cell screen from published MaleCNS v1.0 wiring."""

import argparse
import os
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
from run import COMMAND, MANIFEST, RESULTS, ROOT, RRN, load_json, write_json

from fly_reembodiment.brain import malecns

EDGE_MIN = 5


def collect_edges(ids, pre, post, counts, mask):
    edges = defaultdict(int)
    for p, q, count in zip(pre[mask], post[mask], counts[mask], strict=True):
        edges[ids[p], ids[q]] += int(count)
    return edges


def enumerate_anatomy(table, transmitters, pre, post, counts, simulated_table):
    ids = table.index.to_numpy()

    def describe(cell):
        row = table.loc[cell]
        return {
            "id": cell,
            "type": row.type if pd.notna(row.type) else None,
            "side": row.side if pd.notna(row.side) else None,
            "transmitter": transmitters[cell] if pd.notna(transmitters[cell]) else None,
        }

    rrn = set(RRN.values())
    command = {cell for pair in COMMAND.values() for cell in pair.values()}
    outgoing = collect_edges(
        ids, pre, post, counts, (counts > 0) & np.isin(pre, table.index.get_indexer(list(rrn)))
    )
    incoming = collect_edges(
        ids, pre, post, counts, (counts > 0) & np.isin(post, table.index.get_indexer(list(command)))
    )
    endings = defaultdict(list)
    for (source, target), count in incoming.items():
        if count >= EDGE_MIN:
            endings[source].append((target, count))
    relays = defaultdict(list)
    direct = []
    for (source, middle), count in outgoing.items():
        if middle == source or count < EDGE_MIN:
            continue
        if middle in command:
            direct.append({"RRN": source, "command": middle, "synapses": count})
        for target, next_count in endings[middle]:
            if target != middle and target != source:
                relays[middle].append(
                    {
                        "RRN": source,
                        "command": target,
                        "synapses": [count, next_count],
                    }
                )

    target_mask = np.isin(post, table.index.get_indexer(list(command | relays.keys())))
    inhibitory_edges = collect_edges(ids, pre, post, counts, (counts < 0) & target_mask)
    inhibitory_targets = defaultdict(dict)
    for (source, target), count in inhibitory_edges.items():
        inhibitory_targets[source][target] = -count
    inhibitory = [
        describe(cell)
        | {
            "total_target_synapses": sum(targets.values()),
            "synapses_by_target": dict(sorted(targets.items(), key=lambda item: int(item[0]))),
        }
        for cell, targets in inhibitory_targets.items()
        if max(targets.values()) >= EDGE_MIN
    ]
    inhibitory.sort(key=lambda row: (-row["total_target_synapses"], int(row["id"])))
    types = sorted({row["type"] for row in inhibitory if row["type"] is not None})
    type_cells = {}
    for kind in types:
        sides = simulated_table.loc[simulated_table.type.eq(kind), "side"]
        type_cells[kind] = {
            "left": sorted(sides.index[sides.eq("left")], key=int),
            "right": sorted(sides.index[sides.eq("right")], key=int),
            "unknown": sorted(sides.index[~sides.isin(("left", "right"))], key=int),
        }

    return {
        "graph": "Published MaleCNS v1.0 signed synapse counts before simulation weight changes or mirror repairs",
        "files_sha256": malecns.FILES,
        "transmitter_signs": malecns.SIGNS,
        "minimum_edge_synapses": EDGE_MIN,
        "RRN": RRN,
        "command_cells": [describe(cell) for pair in COMMAND.values() for cell in pair.values()],
        "direct_paths": sorted(direct, key=lambda path: (int(path["RRN"]), int(path["command"]))),
        "relays": [
            describe(cell)
            | {
                "strongest_path_min_edge": max(min(p["synapses"]) for p in paths),
                "paths": sorted(paths, key=lambda p: (int(p["RRN"]), int(p["command"]))),
            }
            for cell, paths in sorted(
                relays.items(),
                key=lambda item: (-max(min(p["synapses"]) for p in item[1]), int(item[0])),
            )
        ],
        "inhibitory_cells": inhibitory,
        "simulated_cells_by_candidate_type_and_side": type_cells,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULTS / "anatomy.json")
    args = parser.parse_args(argv)
    output = args.output.resolve()
    os.chdir(ROOT)
    config = load_json(MANIFEST)["config"]
    dataset = Path(config["dataset_path"])
    table = malecns.annotations(dataset)
    for kind, pair in (COMMAND | {"CB0257": RRN}).items():
        for side, cell in pair.items():
            if (table.at[cell, "cell_type"], table.at[cell, "side"]) != (kind, side):
                raise ValueError(f"MaleCNS identity mismatch for {kind} {side}")
    tx = pd.read_feather(
        malecns.checked_file(dataset, malecns.TRANSMITTERS), columns=["body", "consensus_nt"]
    )
    tx.body = tx.body.astype(str)
    transmitters = tx.set_index("body").consensus_nt.reindex(table.index)
    signs = transmitters.map(malecns.SIGNS).fillna(0).to_numpy(dtype=np.int8)
    with pa.memory_map(str(malecns.checked_file(dataset, malecns.CONNECTIONS)), "r") as handle:
        pre, post, counts, _ = malecns._signed_connections(
            pa.ipc.open_file(handle),
            pd.Index(table.index.astype(np.int64)),
            signs,
        )
    # Use the manifest's existing mirror roster for silencing identities only.
    if config.get("malecns_mirror_antenna_wind", False):
        raise ValueError("the registered manifest must have wind mirroring off")
    mirrored_types = (
        malecns.MISSING_TWINS if config.get("malecns_mirror_missing", True) else ()
    ) + tuple(config.get("malecns_mirror_extra", ()))
    simulated_table, *_ = malecns.mirror_missing_cells(
        table,
        np.array([], dtype=pre.dtype),
        np.array([], dtype=post.dtype),
        np.array([], dtype=counts.dtype),
        types=mirrored_types,
    )
    anatomy = enumerate_anatomy(table, transmitters, pre, post, counts, simulated_table)
    write_json(output, anatomy)
    print(
        f"{len(anatomy['relays'])} relays, {len(anatomy['inhibitory_cells'])} inhibitory cells: {output}"
    )


if __name__ == "__main__":
    main()
