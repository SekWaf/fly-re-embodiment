"""Compare raw synapse counts in the two annotated maps without running a brain."""

import argparse
from collections import Counter
from itertools import product
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc

from fly_reembodiment.brain import antennal_lobe, malecns

MALE = Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0")
FEMALE = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
LOOP = (
    "PS234", "PS047_a", "PS047_b", "PS196", "PS261", "PS099_b", "WEDPN16_d",
    "LAL156_a", "LAL138", "PS292", "CB3746",
)
TYPES = ("AMMC012", *LOOP, "PS322", "PS019", "PS059", "DNa02")
MALE_PS196 = ("PS196_a", "PS196_b")
FEMALE_PS196 = ("PS196a", "PS196b")
CHAIN = (("PS322", "PS019"), ("PS019", "PS059"), ("PS059", "DNa02"))
ORIENTATIONS = (("LR", "RL"), ("LL", "RR"))
SCOPE = (
    *product((*LOOP, "PS059"), repeat=2),
    *product(("AMMC012",), LOOP),
    *CHAIN,
)


def annotations():
    male = malecns.annotations(MALE)
    female = antennal_lobe.load_annotations(FEMALE)
    return (
        male.assign(map_side=malecns._side(male)),
        female.assign(map_side=female.side.map({"left": "L", "right": "R"})),
    )


def labels(series):
    return tuple(sorted(set(series.dropna()) - {""}))


def match_cells(male, female):
    """Select rows by male circuit label, pooling families with ambiguous subtypes."""
    matches = {}
    for name in TYPES:
        men = male[male.type.isin(MALE_PS196 if name == "PS196" else (name,))]
        flywire = labels(men.flywireType)
        hemibrain = labels(men.hemibrain_type)
        if name in ("PS196", "PS261"):
            # Both male PS196 subtypes share one cross-reference. PS261 names two types.
            women = female[female.hemibrain_type.isin(hemibrain)]
        elif name == "WEDPN16_d":
            # CB3648a/b and the exact match CB3540 share supertype 16210 across maps.
            supertype = female.supertype.isin(labels(men.supertype.astype("string")))
            aliases = female.cell_type.isin((*flywire, "CB3648"))
            women = female[supertype & aliases]
        else:
            women = female[female.cell_type.isin(flywire)]
            if women.empty:
                women = female[female.hemibrain_type.isin(hemibrain)]
        matches[name] = (men, women)
    return matches


def endpoints(matches, atlas, split_ps196=False):
    result = {}
    for name, pair in matches.items():
        rows = pair[atlas]
        for cell_id, row in rows.iterrows():
            if row.map_side not in ("L", "R") or cell_id in result:
                raise ValueError(f"Unknown side or overlapping match for {name}, cell {cell_id}")
            label = name
            if split_ps196 and name == "PS196":
                label = row["type" if atlas == 0 else "cell_type"]
            result[cell_id] = (label, row.map_side)
    return result


def male_edges(ids):
    selected = pa.array(list(map(int, ids)), type=pa.int64())
    path = malecns.checked_file(MALE, malecns.CONNECTIONS)
    with pa.memory_map(str(path), "r") as handle:
        reader = pa.ipc.open_file(handle)
        for index in range(reader.num_record_batches):
            batch = reader.get_batch(index)
            keep = pc.and_(pc.is_in(batch["body_pre"], selected), pc.is_in(batch["body_post"], selected))
            for row in batch.filter(keep).to_pylist():
                yield str(row["body_pre"]), str(row["body_post"]), row["weight"]


def female_edges(ids):
    rows = antennal_lobe.load_rows(FEMALE)
    return rows.loc[rows.pre.isin(ids) & rows.post.isin(ids), ["pre", "post", "synapses"]].itertuples(
        index=False, name=None
    )


def count_edges(edges, ids):
    counts = Counter()
    for pre, post, weight in edges:
        source, source_side = ids[pre]
        target, target_side = ids[post]
        counts[source, target, source_side + target_side] += weight
    return counts


def counts_for(counts, source, target, orientation):
    return tuple(counts[source, target, sides] for sides in orientation)


def unbalanced(pair):
    """Strictly larger/smaller > 1.30, invariant under exchanging L/R."""
    return max(pair) * 10 > min(pair) * 13


def report_mapping(matches):
    print("| Male type | Male flywireType | Male hemibrain_type | Female cell_type | Cells/side M:F |")
    print("|---|---|---|---|---|")
    for name, (men, women) in matches.items():
        male_name = "PS196_a/b" if name == "PS196" else name
        flywire = ", ".join(labels(men.flywireType)) or "-"
        hemibrain = ", ".join(labels(men.hemibrain_type)) or "-"
        female_name = ", ".join(labels(women.cell_type)) or "unmatched"
        for rows in (men, women):
            if rows.map_side.eq("L").sum() != rows.map_side.eq("R").sum():
                raise ValueError(f"Unequal cell counts for {name}")
        print(f"| {male_name} | {flywire} | {hemibrain} | {female_name} | {len(men)//2}:{len(women)//2} |")


def report_wiring(male, female, female_ids, scope=SCOPE):
    print("| Source | Crossing targets (LR/RL) | Same-side targets (LL/RR) |")
    print("|---|---|---|")
    female_labels = {name for name, _ in female_ids.values()}
    for source in dict.fromkeys(pre for pre, _ in scope):
        columns = []
        for orientation in ORIENTATIONS:
            entries = []
            for pre, target in scope:
                if source != pre:
                    continue
                m = counts_for(male, source, target, orientation)
                f = counts_for(female, source, target, orientation)
                if not any((*m, *f)):
                    continue
                comparable = source in female_labels and target in female_labels
                flag = ""
                if comparable and any(m) and any(f) and unbalanced(m) != unbalanced(f):
                    flag = "[M]" if unbalanced(m) else "[F]"
                female_pair = f"{f[0]}/{f[1]}" if comparable else "NA"
                entries.append(f"`{target}={m[0]}/{m[1]}:{female_pair}{flag}`")
            columns.append(", ".join(entries) or "-")
        if columns != ["-", "-"]:
            print(f"| {source} | {' | '.join(columns)} |")


def report_ps196(male_rows, female_rows, matches):
    male_ids = endpoints(matches, 0, split_ps196=True)
    female_ids = endpoints(matches, 1, split_ps196=True)
    # Display same-letter candidates together; the annotations identify only the family.
    aliases = dict(zip(FEMALE_PS196, MALE_PS196, strict=True))
    female_ids = {cell_id: (aliases.get(name, name), side) for cell_id, (name, side) in female_ids.items()}
    scope = tuple(
        pair
        for pre, post in SCOPE
        if "PS196" in (pre, post)
        for pair in product(MALE_PS196 if pre == "PS196" else (pre,), MALE_PS196 if post == "PS196" else (post,))
    )
    report_wiring(count_edges(male_rows, male_ids), count_edges(female_rows, female_ids), female_ids, scope)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ps196-details", action="store_true", help="also compare same-letter PS196 candidates")
    args = parser.parse_args()
    matches = match_cells(*annotations())
    male_ids = endpoints(matches, 0)
    female_ids = endpoints(matches, 1)
    male_rows = list(male_edges(male_ids))
    female_rows = list(female_edges(female_ids))
    report_mapping(matches)
    print()
    report_wiring(count_edges(male_rows, male_ids), count_edges(female_rows, female_ids), female_ids)
    if args.ps196_details:
        print("\nProvisional same-letter PS196 candidates (PS196_a / PS196a, PS196_b / PS196b)\n")
        report_ps196(male_rows, female_rows, matches)


if __name__ == "__main__":
    main()
