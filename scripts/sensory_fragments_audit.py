"""Read-only census of MaleCNS sensory records and outgoing JO partner profiles."""

import argparse
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import re

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
from scipy import sparse


ANNOTATIONS = "body-annotations-male-cns-v1.0-minconf-0.5.feather"
CONNECTIONS = "connectome-weights-male-cns-v1.0-minconf-0.5.feather"
HASHES = {
    ANNOTATIONS: "2177e246113e4cfbf1e7772ec37c6da1955ff22e8063d0b1f833101f99a9a3b2",
    CONNECTIONS: "e35da783d1c686b2b58b3b87cd6a403ae43bfcfba8bff28e08ef752c1a56afc1",
    "flywire": "b214970b55d2fbe0853bba536fdcb9e28730f4eb7ab06f600491df795da683cd",
}
SIDES = {"L": "left", "R": "right"}
ARBOUR = re.compile(r"hemiORN_([LR])|axon only (?:in |on )?(?:the )?([LR]) AL")
BODY_NUMBER = re.compile(r"(?<!\w)\d{4,}(?!\w)")
REFERENCE = re.compile(r"\b(?:merge\w*|see|fragment\w*|same\s+(?:body|receptor|neuron)|join\w*)\b", re.I)


def verified(path, key):
    with path.open("rb") as source:
        actual = file_digest(source, "sha256").hexdigest()
    if actual != HASHES[key]:
        raise ValueError(f"Unexpected SHA-256 for {path}: {actual}")
    return {"path": str(path), "sha256": actual}


def spread(values):
    values = list(values)
    return {
        "n": len(values),
        "min_q25_median_q75_max": np.quantile(values, [0, .25, .5, .75, 1]).tolist()
        if values else [],
    }


def records(frame):
    return json.loads(frame.reset_index().to_json(orient="records"))


def tally(series):
    return {str(k): int(v) for k, v in series.fillna("(empty)").value_counts().items()}


def inspect_records(target, annotations, rooted, text_fields):
    checked = {}
    target_ids = set(target.index)
    all_ids = set(annotations.index)
    for field in text_fields:
        for body, value in annotations[field].dropna().items():
            if body not in target_ids and field not in ("matchingNotes", "synonyms", "instance"):
                continue
            numbers = {int(number) for number in BODY_NUMBER.findall(value)}
            inbound = numbers & target_ids
            if inbound or (body in target_ids and (numbers or REFERENCE.search(value))):
                checked.setdefault(str(body), {})[field] = {
                    "value": value,
                    "standalone_numbers": sorted(numbers),
                    "valid_other_body_ids": sorted((numbers & all_ids) - {body}),
                    "references_to_audited_bodies": sorted(inbound - {body}),
                }
    matches = {}
    for field in ("group", "instance", "vfbId", "mcnsSerial"):
        index = rooted.dropna(subset=[field]).groupby(field).groups
        matches[field] = {
            str(body): index[value].tolist() for body, value in target[field].dropna().items()
            if value in index
        }
    return {
        "coverage": {c: int(target[c].notna().sum()) for c in target},
        "matching_notes_counts": tally(target.matchingNotes),
        "reference_hits": checked,
        "exact_rooted_identifier_matches": matches,
        "records": records(target),
    }


def read_sensory_edges(path, ids):
    chunks = []
    with pa.memory_map(str(path)) as source:
        reader = pa.ipc.open_file(source)
        columns = ["body_pre", "body_post", "weight"]
        if reader.schema.names != columns:
            raise ValueError(f"Unexpected connection columns: {reader.schema}")
        for i in range(reader.num_record_batches):
            batch = reader.get_batch(i)
            keep = pc.is_in(batch.column(0), value_set=ids)
            selected = batch.filter(keep)
            if selected.num_rows:
                chunks.append(selected)
        edges = pa.Table.from_batches(chunks, schema=reader.schema).to_pandas()
    if edges.empty or edges.isna().any().any() or not edges.weight.gt(0).all():
        raise ValueError("Expected nonempty sensory edges with positive contact weights")
    return edges


def arbor_side(note):
    sides = {first or second for first, second in ARBOUR.findall(note)}
    if len(sides) > 1:
        raise ValueError(f"Conflicting arbor labels: {note}")
    return next(iter(sides), "unrecorded")


def flywire_comparison(orn, fragments, flywire):
    male_counts = orn.groupby(["type", "rootSide"]).size()
    female_counts = flywire.groupby(["cell_type", "side"]).size()
    comparisons = {}
    for cell_type, bodies in fragments.groupby("type"):
        match = bodies.flywireType.unique().tolist()
        comparable = (
            match == [cell_type] and
            all((cell_type, side) in female_counts for side in SIDES.values())
        )
        male = {s: int(male_counts.get((cell_type, s), 0)) for s in SIDES}
        female = {s: int(female_counts.get((cell_type, label), 0))
                  for s, label in SIDES.items()} if comparable else None
        gap = {s: female[s] - male[s] for s in SIDES} if comparable else None
        arbor = Counter(bodies.arbor_side)
        comparisons[cell_type] = {
            "glomerulus": cell_type.removeprefix("ORN_"),
            "flywire_type_labels": match,
            "male_rooted": male,
            "flywire_rooted": female,
            "flywire_minus_male": gap,
            "fragment_count": len(bodies),
            "fragment_arbor_counts": dict(arbor),
        }
    compatible = [row for row in comparisons.values() if row["flywire_minus_male"] is not None]
    totals = Counter()
    for row in compatible:
        gap = row["flywire_minus_male"]
        arbor = Counter(row["fragment_arbor_counts"])
        totals["comparable_with_arbor_side"] += arbor["L"] + arbor["R"]
        totals["comparable_without_arbor_side"] += arbor["unrecorded"]
        for side, other in (("L", "R"), ("R", "L")):
            positive_gap = max(gap[side], 0)
            totals[f"positive_shortages_{side}"] += positive_gap
            totals["same_side_shortage_matches"] += arbor[side] * (gap[side] > 0)
            totals["opposite_side_shortage_matches"] += arbor[other] * (gap[side] > 0)
            totals["both_sides_shortage_matches"] += arbor[side] * (min(gap.values()) > 0)
            totals["neither_side_shortage_matches"] += arbor[side] * (max(gap.values()) <= 0)
            totals["larger_positive_gap_same_side"] += arbor[side] * (gap[side] > max(gap[other], 0))
            totals["larger_positive_gap_opposite_side"] += arbor[other] * (gap[side] > max(gap[other], 0))
            totals["equal_positive_gap"] += arbor[side] * (gap[side] == gap[other] and gap[side] > 0)
            totals[f"capped_same_side_{side}"] += min(positive_gap, arbor[side])
            totals[f"capped_opposite_side_{side}"] += min(positive_gap, arbor[other])
    return {
        "by_type": comparisons,
        "totals": dict(totals),
        "missing_exact_bilateral_flywire_matches": len(comparisons) - len(compatible),
        "signed_shortage_spread_by_side": {
            s: spread(r["flywire_minus_male"][s] for r in compatible) for s in SIDES
        },
    }


def jo_profiles(jo, edges, contacts):
    edge_rows = edges[edges.body_pre.isin(jo.index)]
    partners, cols = np.unique(edge_rows.body_post, return_inverse=True)
    rows = jo.index.get_indexer(edge_rows.body_pre)
    raw = sparse.csr_matrix((edge_rows.weight, (rows, cols)), shape=(len(jo), len(partners)),
                            dtype=np.float64)
    norms = np.sqrt(np.asarray(raw.multiply(raw).sum(axis=1)).ravel())
    unit = raw.multiply(np.divide(1, norms, out=np.zeros_like(norms), where=norms > 0)[:, None]).tocsr()
    gram = (unit @ unit.T).toarray()
    partner_counts = raw.getnnz(axis=1)
    profile = {}
    for side in SIDES:
        indices = np.flatnonzero(jo.rootSide.eq(side))
        groups = jo.jo_group.to_numpy(dtype=str)
        training = ~jo.type.str.contains("unclear").to_numpy() & (norms > 0)
        classes = {group: indices[training[indices] & (groups[indices] == group)]
                   for group in sorted(set(groups[indices[training[indices]]]))}
        scores = {}
        for row in indices:
            score = {}
            if norms[row]:
                for group, members in classes.items():
                    # The norm of the sum is computed from the pairwise dot products.
                    peers = members[members != row]
                    if len(peers):
                        score[group] = float(gram[row, peers].sum() /
                                             np.sqrt(gram[np.ix_(peers, peers)].sum()))
            ce = sorted(("C", "E"), key=lambda g: score.get(g, 0), reverse=True)
            top, runner = (score.get(group, 0) for group in ce)
            scores[row] = {
                "bodyId": int(jo.index[row]),
                "type": str(jo.type.iloc[row]),
                "subclass": None if pd.isna(jo.subclass.iloc[row]) else str(jo.subclass.iloc[row]),
                "reference_group": groups[row],
                "outgoing_contacts": int(contacts.iloc[row]),
                "outgoing_partners": int(partner_counts[row]),
                "cosine_by_group": score,
                "ce_winner": ce[0] if top > runner else None,
                "ce_top_cosine": top,
                "ce_margin": top - runner,
                "best_groups": [g for g, v in score.items() if v == max(score.values()) and v > 0],
            }
        held_out = [r for r in scores.values() if r["reference_group"] in ("C", "E")]
        other = [r for row, r in scores.items() if training[row] and
                 r["reference_group"] not in ("C", "E")]
        unclear = [r for r in scores.values() if r["type"] == "JO-unclear"]
        thresholds = {}
        for group in ("C", "E"):
            correct = [r for r in held_out if r["reference_group"] == r["ce_winner"] == group]
            thresholds[group] = {
                "n_correct": len(correct),
                **{key: float(np.median([r[key] for r in correct])) if correct else None
                   for key in ("ce_top_cosine", "ce_margin")},
            }
        for r in scores.values():
            group = r["ce_winner"]
            threshold = thresholds.get(group, {})
            r["passes_inference_rule"] = (
                r["best_groups"] == [group] and threshold.get("ce_top_cosine") is not None and
                all(r[k] >= threshold[k] for k in ("ce_top_cosine", "ce_margin"))
            )
        profile[side] = {
            "n_training_by_group": {g: len(rows) for g, rows in classes.items()},
            "calibration_thresholds": thresholds,
            "identified_ce": summarize_scores(held_out),
            "identified_non_ce_control": summarize_scores(other),
            "jo_unclear": summarize_scores(unclear),
            "jo_unclear_records": unclear,
            "identified_calibration_and_control_records": held_out + other,
        }
    return profile


def summarize_scores(rows):
    passed = [r for r in rows if r["passes_inference_rule"]]
    return {
        "n": len(rows),
        "n_zero_partners": sum(r["outgoing_partners"] == 0 for r in rows),
        "ce_winners": dict(Counter(r["ce_winner"] or "tie_or_no_signal" for r in rows)),
        "all_group_winners": dict(Counter("/".join(r["best_groups"]) or "no_signal" for r in rows)),
        "ce_correct_by_group": dict(Counter(r["ce_winner"] for r in rows
                                            if r["ce_winner"] == r["reference_group"])),
        "passes_by_group": dict(Counter(r["ce_winner"] for r in passed)),
        "accepted_correct": sum(r["ce_winner"] == r["reference_group"] for r in passed),
        "spread": {key: spread(r[key] for r in rows) for key in (
            "ce_top_cosine", "ce_margin", "outgoing_contacts", "outgoing_partners"
        )},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    project = Path(__file__).resolve().parents[3]
    parser.add_argument("--male", type=Path, default=project /
                        "runs/brain-feeding/native-controller-pilot/malecns-v1.0")
    parser.add_argument("--flywire", type=Path, default=Path.home() /
                        ".cache/fly-reembodiment/data/flywire_annotations.tsv")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] /
                        "runs/map-root/fragments.json")
    args = parser.parse_args()

    ann_path, con_path = (args.male / name for name in (ANNOTATIONS, CONNECTIONS))
    sources = {"annotations": verified(ann_path, ANNOTATIONS),
               "connections": verified(con_path, CONNECTIONS),
               "flywire": verified(args.flywire, "flywire")}
    annotation = pd.read_feather(ann_path).set_index("bodyId", verify_integrity=True)
    text_fields = annotation.select_dtypes(include=["str", "category"]).columns
    orn = annotation[annotation.type.str.startswith("ORN_", na=False)].copy()
    orn["arbor_side"] = orn.matchingNotes.fillna("").map(arbor_side)
    fragments = orn[orn.rootSide.eq("unknown")].copy()
    rooted = orn[orn.rootSide.isin(SIDES)]
    jo = annotation[annotation.type.str.startswith("JO-", na=False)].copy()
    jo["jo_group"] = jo.type.str.extract(r"^JO-([A-F]|mz|unclear)", expand=False)
    assert jo.jo_group.notna().all() and jo.rootSide.isin(SIDES).all()
    assert orn.rootSide.isin([*SIDES, "unknown"]).all()
    flywire = pd.read_csv(args.flywire, sep="\t", usecols=["root_id", "cell_type", "side"],
                          dtype={"root_id": str})
    assert flywire.root_id.is_unique
    edges = read_sensory_edges(con_path, pa.array(orn.index.union(jo.index).to_numpy()))
    if not set(fragments.index).issubset(set(edges.body_pre)):
        raise ValueError("Expected observed outgoing contacts for each ORN fragment")
    eligible = annotation.index[annotation.superclass.notna()]
    weight_by_source = edges.groupby("body_pre").weight.sum()
    model_weight_by_source = edges[edges.body_post.isin(eligible)].groupby("body_pre").weight.sum()
    contacts = weight_by_source.reindex(jo.index, fill_value=0)
    jo["outgoing_contacts"] = contacts
    orn["outgoing_contacts"] = weight_by_source.reindex(orn.index, fill_value=0)
    unclear = jo[jo.type.eq("JO-unclear")]
    orn_fields = inspect_records(annotation.loc[fragments.index], annotation, rooted, text_fields)
    jo_fields = {s: inspect_records(annotation.loc[unclear.index[unclear.rootSide.eq(s)]],
                                    annotation, jo[~jo.type.eq("JO-unclear")], text_fields)
                 for s in SIDES}
    # Stop for manual adjudication if a possible link appears in this pinned release.
    if any(part["reference_hits"] or any(part["exact_rooted_identifier_matches"].values())
           for part in [orn_fields, *jo_fields.values()]):
        raise ValueError(f"Review candidate record links: {orn_fields['reference_hits']} "
                         f"{[part['reference_hits'] for part in jo_fields.values()]}")
    named = fragments.type.str.fullmatch(r"ORN_[A-Z]+[0-9]*[a-z]?")
    comparison = flywire_comparison(orn, fragments[named], flywire)
    for row in orn_fields["records"]:
        body_id = row["bodyId"]
        side = fragments.at[body_id, "arbor_side"]
        counts = comparison["by_type"].get(row["type"], {})
        gap = counts.get("flywire_minus_male")
        row["arbor_side"] = side
        row["same_arbor_side_shortage"] = gap[side] > 0 if gap and side in SIDES else None
        row["opposite_arbor_side_shortage"] = gap[{"L": "R", "R": "L"}[side]] > 0 if gap and side in SIDES else None
    result = {
        "sources": sources,
        "annotation_fields": ["bodyId", *annotation.columns],
        "scope": "Observational census of pinned flat tables; no simulation or causal claim",
        "orn": {
            "n": len(orn),
            "root_side": tally(orn.rootSide),
            "eligible": int(orn.index.isin(eligible).sum()),
            "arbor_by_root_side": {s: tally(orn.loc[orn.rootSide.eq(s), "arbor_side"])
                                  for s in [*SIDES, "unknown"]},
            "contacts_by_root_side": {
                s: {"total": int(rows.outgoing_contacts.sum()), **spread(rows.outgoing_contacts)}
                for s, rows in orn.groupby("rootSide")
            },
            "fragment_contacts_to_eligible": int(model_weight_by_source.reindex(fragments.index,
                                                                                fill_value=0).sum()),
            "fragment_entry_nerve": tally(fragments.entryNerve),
            "fragment_status": tally(fragments.status),
            "fragment_status_label": tally(fragments.statusLabel.astype(str)),
            "linkage_count": {"certain_parent": 0, "type_and_glomerulus_only": int(named.sum()),
                              "no_parent_or_type_glomerulus": int((~named).sum())},
            "annotations": orn_fields,
            "flywire_comparison": comparison,
        },
        "jo": {
            "n": len(jo),
            "root_side": tally(jo.rootSide),
            "status_label": tally(jo.statusLabel.astype(str)),
            "by_side_and_subtype": {
                s: {group: {"total_contacts": int(rows.outgoing_contacts.sum()),
                            **spread(rows.outgoing_contacts)}
                    for group, rows in jo[jo.rootSide.eq(s)].groupby("type")}
                for s in SIDES
            },
            "by_side_and_group": {
                s: {group: {"total_contacts": int(rows.outgoing_contacts.sum()),
                            **spread(rows.outgoing_contacts)}
                    for group, rows in jo[jo.rootSide.eq(s)].groupby("jo_group")}
                for s in SIDES
            },
            "contacts_by_root_side": {
                s: {"total": int(rows.outgoing_contacts.sum()), **spread(rows.outgoing_contacts)}
                for s, rows in jo.groupby("rootSide")
            },
            "unclear_subclass": {s: tally(unclear.loc[unclear.rootSide.eq(s), "subclass"]) for s in SIDES},
            "unclear_annotations_by_side": jo_fields,
            "profiles": jo_profiles(jo, edges, contacts),
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, allow_nan=False)
        handle.write("\n")


if __name__ == "__main__":
    main()
