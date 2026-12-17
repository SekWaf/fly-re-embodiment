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
    mirror_repair: bool = False,
    mirror_missing: bool = False,
    mirror_extra: tuple[str, ...] = (),
    mirror_antenna_wind: bool = False,
    mirror_left_orns: bool = False,
    mirror_all_orns: str | None = None,
) -> FastBrain:
    """Use every annotated endpoint with a known fast transmitter sign.

    ``mirror_repair`` replaces the inputs of under-traced oral motor neurons with their
    contralateral twins' inputs, mirrored (see ``mirror_repair_edges``).
    ``mirror_extra`` opts specific additional types into the missing-twin diagnostic.
    """
    from ..slots import acquire_brain_slot

    if not np.isfinite(al_gap_total) or al_gap_total < 0:
        raise ValueError("al_gap_total must be finite and nonnegative")

    requested = set(mirror_extra)
    if requested - set(EXTRA_MISSING_TWINS) or len(requested) != len(mirror_extra):
        raise ValueError(f"mirror_extra must list unique types from {EXTRA_MISSING_TWINS}")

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
    if mirror_repair:
        presynaptic, postsynaptic, counts, repaired = mirror_repair_edges(
            table, presynaptic, postsynaptic, counts
        )
        provenance["mirror_repair"] = {
            "rule": (
                f"oral motor neurons ({', '.join(ORAL_MOTOR_TYPES)}) with total input below "
                f"{MIRROR_REPAIR_RATIO:g} x the mean of their contralateral same-type twins get "
                "the twins' inputs, each presynaptic cell replaced by its own contralateral "
                "same-group cells (kept when it has none), weights averaged over twins"
            ),
            "repaired": repaired,
        }
    if mirror_missing or mirror_extra:
        types = (MISSING_TWINS if mirror_missing else ()) + tuple(mirror_extra)
        table, presynaptic, postsynaptic, counts, added = mirror_missing_cells(
            table, presynaptic, postsynaptic, counts, types=types
        )
    if mirror_missing:
        provenance["mirror_missing"] = {
            "rule": (
                f"cell types ({', '.join(MISSING_TWINS)}) present on one side only get a new "
                "contralateral cell whose inputs and outputs mirror the existing cell's: each "
                "partner replaced by its contralateral same-group cells (same type when it has "
                "no group; kept when it has none), synapses split evenly over the counterparts, so "
                "per-cell differences among a partner's counterparts are averaged (owner 2026-12-06)"
            ),
            "added": [item for item in added if item["type"] in MISSING_TWINS],
        }
    if mirror_extra:
        provenance["mirror_extra"] = {
            "types": list(mirror_extra),
            "added": [item for item in added if item["type"] in mirror_extra],
        }
    if mirror_antenna_wind:  # [PROPOSED] D-FLY-6 unanswered; exploratory only
        table, presynaptic, postsynaptic, counts, report = mirror_antenna_wind_cells(
            table, presynaptic, postsynaptic, counts
        )
        provenance["mirror_antenna_wind"] = {
            "status": "[PROPOSED] exploratory, owner decision D-FLY-6 unanswered",
            "rule": "mirrored copies of the left antenna's JO zone C/E cells on the right (mirror_antenna_wind_cells)",
            **report,
        }
    if mirror_left_orns:
        table, presynaptic, postsynaptic, counts, report = _mirror_left_orns(
            table, presynaptic, postsynaptic, counts
        )
        provenance["mirror_left_orns"] = {
            "rule": (
                "Mirror surplus right ORNs onto the left by evenly spaced output-synapse ranks, "
                "with signed counts split over contralateral partners (owner D-FLY-11 A, 2026-12-10)"
            ),
            **report,
        }
    if mirror_all_orns is not None:  # diagnostic only (lean trace, 2026-12-10)
        if mirror_left_orns:
            raise ValueError("mirror_all_orns and mirror_left_orns cannot be combined")
        table, presynaptic, postsynaptic, counts, report = mirror_all_orns_cells(
            table, presynaptic, postsynaptic, counts, mirror_all_orns
        )
        provenance["mirror_all_orns"] = {
            "status": "diagnostic only (docs/tracks/lean-trace-PLAN.md), not a model change",
            **report,
        }
    brain = FastBrain.from_signed_counts(
        dataset, table.index, readout_ids, presynaptic, postsynaptic, counts, provenance, seed=seed
    )
    if mirror_left_orns or mirror_all_orns is not None:
        brain.mirrored_orn_annotations = table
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


ORAL_MOTOR_TYPES = (
    "MN4a", "MN4b", "MN5", "MN6", "MN7", "MN8", "MN9", "MN10", "MN11D", "MN11V", "MN12D", "MN13",
    "MNx02",
)
MIRROR_REPAIR_RATIO = 0.5


def _side(table: pd.DataFrame) -> np.ndarray:
    side = table.somaSide.where(table.somaSide.isin(("L", "R")), table.rootSide)
    return side.where(side.isin(("L", "R"))).to_numpy(dtype=object)


def mirror_repair_edges(table, pre, post, counts, types=ORAL_MOTOR_TYPES, ratio=MIRROR_REPAIR_RATIO):
    """MaleCNS v1.0 traces several oral motor neurons on one side only partly (statusLabel
    "RT Hard to trace" / "Prelim Roughly traced"; e.g. right MN7 560 and 717 input synapses
    against 4,308 and 4,131 on the left, while FlyWire v783 has 5,688/6,468 vs 3,927/3,990).
    For each cell of ``types`` whose total input is below ``ratio`` x the mean of its
    contralateral twins (same type, other side), drop its incoming edges and give it the twins'
    incoming edges mirrored: each presynaptic cell becomes its contralateral same-group
    cells (weight split evenly), or stays itself when it has none (midline or unpaired)."""
    side = _side(table)
    group = table.group.to_numpy(dtype=float)
    n = len(table)
    totals = np.bincount(post, weights=np.abs(counts), minlength=n)
    kind = table.type.to_numpy(dtype=object)
    members: dict[tuple[float, str], list[int]] = {}
    for i in np.flatnonzero(np.isfinite(group) & (side != None)):  # noqa: E711
        members.setdefault((group[i], side[i]), []).append(int(i))
    other = {"L": "R", "R": "L"}

    def mirror(cell: int) -> list[int]:
        if not np.isfinite(group[cell]) or side[cell] is None:
            return [cell]
        return members.get((group[cell], other[side[cell]]), [cell])

    targets, report = {}, []
    for cell in np.flatnonzero(np.isin(kind, types)):
        if side[cell] is None:
            continue
        twins = [
            int(t) for t in np.flatnonzero(kind == kind[cell]) if side[t] == other[side[cell]]
        ]
        if not twins:
            continue
        reference = float(totals[twins].mean())
        if totals[cell] < ratio * reference:
            targets[int(cell)] = twins
            report.append(
                {
                    "cell": str(table.index[cell]),
                    "type": str(kind[cell]),
                    "side": side[cell],
                    "status": str(table.statusLabel.iat[cell]),
                    "input_before": float(totals[cell]),
                    "twins": [str(table.index[t]) for t in twins],
                    "twin_mean_input": reference,
                }
            )
    if not targets:
        return pre, post, counts, report
    twin_cells = np.array(sorted({t for twins in targets.values() for t in twins}))
    rows = np.flatnonzero(np.isin(post, twin_cells))
    incoming: dict[int, list[tuple[int, float]]] = {}
    for p, q, w in zip(pre[rows], post[rows], counts[rows]):
        incoming.setdefault(int(q), []).append((int(p), float(w)))
    added: dict[tuple[int, int], float] = {}
    for cell, twins in targets.items():
        for twin in twins:
            for p, w in incoming.get(twin, ()):
                sources = mirror(p)
                for s in sources:
                    key = (s, cell)
                    added[key] = added.get(key, 0.0) + w / (len(sources) * len(twins))
    keep = ~np.isin(post, np.array(list(targets)))
    new_pre = np.fromiter((k[0] for k in added), dtype=pre.dtype, count=len(added))
    new_post = np.fromiter((k[1] for k in added), dtype=post.dtype, count=len(added))
    new_counts = np.fromiter(added.values(), dtype=counts.dtype, count=len(added))
    for entry in report:
        cell = int(table.index.get_loc(entry["cell"]))
        entry["input_after"] = float(np.abs(new_counts[new_post == cell]).sum())
    return (
        np.concatenate([pre[keep], new_pre]),
        np.concatenate([post[keep], new_post]),
        np.concatenate([counts[keep], new_counts]),
        report,
    )


# Cell types that MaleCNS v1.0 has on one side only while FlyWire v783 has them on both
# (CB0683: left body 527409 only; FlyWire 720575940613258221 left, 720575940631538028 right,
# 112 / 109 synapses onto their own-side LAL011). docs/tracks/missing-cb0683-PLAN.md.
MISSING_TWINS = ("CB0683",)
EXTRA_MISSING_TWINS = ("AN05B007", "AVLP030")
MIRROR_ID_OFFSET = 9_000_000_000
_FLIP = {"L": "R", "R": "L", "left": "right", "right": "left"}


def _counterparts(table: pd.DataFrame):
    """cell index -> its contralateral counterparts: same group on the other side, else same
    type on the other side (e.g. receptor neurons, which have no group), else itself."""
    side = np.array([x if x in ("L", "R") else None for x in _side(table)], dtype=object)
    group = table.group.to_numpy(dtype=float)
    kind = table.type.fillna("").to_numpy(dtype=object)
    by_group: dict[tuple[float, str], list[int]] = {}
    by_type: dict[tuple[str, str], list[int]] = {}
    for i in np.flatnonzero(side != None):  # noqa: E711
        if np.isfinite(group[i]):
            by_group.setdefault((group[i], side[i]), []).append(int(i))
        if kind[i]:
            by_type.setdefault((kind[i], side[i]), []).append(int(i))

    def mirror(cell: int) -> list[int]:
        if side[cell] is None:
            return [cell]
        other = _FLIP[side[cell]]
        if np.isfinite(group[cell]) and (group[cell], other) in by_group:
            return by_group[(group[cell], other)]
        if kind[cell] and (kind[cell], other) in by_type:
            return by_type[(kind[cell], other)]
        return [cell]

    return mirror


def mirror_missing_cells(table, pre, post, counts, types=MISSING_TWINS):
    """Add the missing contralateral cell for each type in ``types`` that exists on one side
    only. The new cell (id MIRROR_ID_OFFSET + original id) gets the original's inputs and
    outputs mirrored (``_counterparts``), synapse counts split evenly over counterparts;
    connections to or from the original itself become connections to or from the new cell.
    Returns the extended table, the extended edge arrays and a report."""
    side = np.array([x if x in ("L", "R") else None for x in _side(table)], dtype=object)
    kind = table.type.fillna("").to_numpy(dtype=object)
    mirror = _counterparts(table)
    n = len(table)
    rows, report = [], []
    added: dict[tuple[int, int], float] = {}
    for t in types:
        cells = np.flatnonzero(kind == t)
        sides = {side[c] for c in cells}
        if not len(cells) or None in sides or len(sides) != 1:
            continue
        for cell in cells:
            new = n + len(rows)
            original = str(table.index[cell])
            row = table.iloc[cell].copy()
            for column in ("somaSide", "rootSide", "side"):
                if isinstance(row[column], str) and row[column] in _FLIP:
                    row[column] = _FLIP[row[column]]
            if isinstance(row["instance"], str):
                row["instance"] = f"{row['instance'].rsplit('_', 1)[0]}_{_FLIP[side[cell]]}_mirrored"
            row["statusLabel"] = f"mirrored from {original} (owner 2026-12-06)"
            row.name = str(MIRROR_ID_OFFSET + int(original))
            rows.append(row)

            def swap(c):
                return [new] if c == cell else mirror(c)

            for p, w in zip(pre[post == cell], counts[post == cell]):
                sources = swap(int(p))
                for s in sources:
                    added[(s, new)] = added.get((s, new), 0.0) + w / len(sources)
            for q, w in zip(post[pre == cell], counts[pre == cell]):
                if q == cell:
                    continue  # autapse already added as an input
                targets = swap(int(q))
                for r in targets:
                    added[(new, r)] = added.get((new, r), 0.0) + w / len(targets)
            report.append({
                "type": t, "from": original, "new": row.name, "new_side": row["side"],
                "input_synapses": float(np.abs(counts[post == cell]).sum()),
                "output_synapses": float(np.abs(counts[pre == cell]).sum()),
            })
    if not rows:
        return table, pre, post, counts, report
    extended = pd.concat([table, pd.DataFrame(rows)])
    added_pre = np.array([k[0] for k in added], dtype=pre.dtype)
    added_post = np.array([k[1] for k in added], dtype=post.dtype)
    added_counts = np.array(list(added.values()), dtype=counts.dtype)
    for entry, cell in zip(report, range(n, n + len(rows))):
        entry["input_after"] = float(np.abs(added_counts[added_post == cell]).sum())
        entry["output_after"] = float(np.abs(added_counts[added_pre == cell]).sum())
    return (
        extended,
        np.concatenate([pre, added_pre]),
        np.concatenate([post, added_post]),
        np.concatenate([counts, added_counts]),
        report,
    )


def mirror_antenna_wind_cells(table, pre, post, counts, from_side="L"):
    """[PROPOSED, D-FLY-6 unanswered; off by default] Add a mirrored copy, on the other side, of every
    Johnston's organ zone C/E (wind) cell on ``from_side``. Each copy (id MIRROR_ID_OFFSET + original id)
    gets the original's inputs and outputs with every partner replaced by its contralateral counterparts
    (``_counterparts``: same group, else same type, else kept), synapses split evenly. The traced cells of
    the other antenna stay in the brain unchanged; only the wind input decides which set is driven.
    Returns the extended table, edge arrays and a report (per-copy synapses, and synapses whose partner
    had no counterpart and was kept on the original side)."""
    from ..senses import JO_WIND_ZONES

    side = np.array([x if x in ("L", "R") else None for x in _side(table)], dtype=object)
    kind = table.type.fillna("").to_numpy(dtype=object)
    wind_types = {t for types in JO_WIND_ZONES.values() for t in types}
    cells = np.flatnonzero(np.isin(kind, list(wind_types)) & (side == from_side))
    mirror = _counterparts(table)
    n = len(table)
    by_post = pd.Series(np.arange(len(post))).groupby(post).indices
    by_pre = pd.Series(np.arange(len(pre))).groupby(pre).indices
    new_of = {int(c): n + k for k, c in enumerate(cells)}
    rows, added, kept = [], {}, 0.0
    for cell in cells:
        cell = int(cell)
        new = new_of[cell]
        original = str(table.index[cell])
        row = table.iloc[cell].copy()
        for column in ("somaSide", "rootSide", "side"):
            if isinstance(row.get(column), str) and row[column] in _FLIP:
                row[column] = _FLIP[row[column]]
        if isinstance(row.get("instance"), str):
            row["instance"] = f"{row['instance'].rsplit('_', 1)[0]}_{_FLIP[from_side]}_mirrored"
        row["statusLabel"] = f"mirrored from {original} (exploratory, D-FLY-6)"
        row.name = str(MIRROR_ID_OFFSET + int(original))
        rows.append(row)

        def swap(c):
            if c in new_of:  # another wind cell of the copied antenna: its own copy
                return [new_of[c]]
            m = mirror(c)
            return m

        for e in by_post.get(cell, ()):
            if int(pre[e]) in new_of and int(pre[e]) != cell:
                continue  # edge between two copied cells: added once, from the sender's outputs
            sources = swap(int(pre[e]))
            if sources == [int(pre[e])] and side[pre[e]] is not None:
                kept += abs(float(counts[e]))
            for src in sources:
                added[(src, new)] = added.get((src, new), 0.0) + counts[e] / len(sources)
        for e in by_pre.get(cell, ()):
            q = int(post[e])
            if q == cell:
                continue
            targets = swap(q)
            if targets == [q] and side[q] is not None:
                kept += abs(float(counts[e]))
            for r in targets:
                added[(new, r)] = added.get((new, r), 0.0) + counts[e] / len(targets)
    report = {"from_side": from_side, "copies": len(rows),
              "synapses_added": float(np.abs(np.fromiter(added.values(), float)).sum()) if added else 0.0,
              "synapses_partner_kept_same_side": kept}
    if not rows:
        return table, pre, post, counts, report
    extended = pd.concat([table, pd.DataFrame(rows)])
    return (
        extended,
        np.concatenate([pre, np.array([k[0] for k in added], dtype=pre.dtype)]),
        np.concatenate([post, np.array([k[1] for k in added], dtype=post.dtype)]),
        np.concatenate([counts, np.array(list(added.values()), dtype=counts.dtype)]),
        report,
    )


def mirror_left_orns(table, pre, post, counts):
    """Balance each right-heavy ORN type by copying representative right cells.

    Count each copied edge once, attributing it to the copied sender if both
    endpoints were copied. As in the wind mirror, unsided partners stay in
    place but do not count as partners kept on the same side.
    """
    kind = table.type.to_numpy()
    sided = table.side.isin(("left", "right")).to_numpy()
    orn = table.type.str.startswith("ORN_", na=False).to_numpy(dtype=bool)
    left = table.side.eq("left").to_numpy()
    right = table.side.eq("right").to_numpy()
    totals = np.zeros(len(table))
    for start in range(0, len(pre), EDGE_BLOCK_ROWS):
        stop = start + EDGE_BLOCK_ROWS
        sources = pre[start:stop]
        rows = orn[sources] & right[sources]
        np.add.at(totals, sources[rows], np.abs(counts[start:stop][rows]))

    originals, by_type = [], {}
    for type_name in sorted(set(kind[orn])):
        cells = kind == type_name
        n_left = int(np.count_nonzero(cells & left))
        candidates = np.flatnonzero(cells & right)
        n_right = len(candidates)
        surplus = max(n_right - n_left, 0)
        by_type[type_name] = {
            "nL_before": n_left, "nL_after": n_left + surplus, "nR": n_right,
            "synapses_added": 0.0, "synapses_partner_kept_same_side": 0.0,
        }
        ranked = sorted(candidates, key=lambda cell: (totals[cell], int(table.index[cell])))
        originals.extend(
            ranked[round((i + 0.5) * n_right / surplus - 0.5)] for i in range(surplus)
        )

    report = {
        "copies": len(originals), "types": by_type,
        "synapses_added": 0.0, "synapses_partner_kept_same_side": 0.0,
    }
    if not originals:
        return table, pre, post, counts, report

    copies = table.iloc[originals].copy()
    copies.loc[:, "side"] = "left"
    copies.loc[:, "rootSide"] = "L"
    copies.loc[:, "somaSide"] = copies.somaSide.replace(_FLIP)
    copies.loc[:, "instance"] = copies.instance.str.rsplit("_", n=1).str[0] + "_L_mirrored"
    copies.loc[:, "statusLabel"] = [
        f"mirrored from {cell} (owner D-FLY-11 A, 2026-12-10)" for cell in copies.index
    ]
    copies.index = pd.Index(
        [str(MIRROR_ID_OFFSET + int(cell)) for cell in copies.index], name=table.index.name
    )
    extended = pd.concat([table, copies], verify_integrity=True)
    new_of = dict(zip(originals, range(len(table), len(extended)), strict=True))
    selected = np.zeros(len(table), dtype=bool)
    selected[originals] = True
    mirror = _counterparts(table)
    added: dict[tuple[int, int], float] = {}

    def counterparts(cell):
        return [new_of[cell]] if cell in new_of else mirror(cell)

    for start in range(0, len(pre), EDGE_BLOCK_ROWS):
        stop = start + EDGE_BLOCK_ROWS
        sources, targets = pre[start:stop], post[start:stop]
        rows = np.flatnonzero(selected[sources] | selected[targets])
        for p, q, weight in zip(sources[rows], targets[rows], counts[start:stop][rows], strict=True):
            if p in new_of:
                owner, partner = p, q
                partners = counterparts(q)
                edges = [(new_of[p], dst) for dst in partners]
            else:
                owner, partner = q, p
                partners = counterparts(p)
                edges = [(src, new_of[q]) for src in partners]
            if partners == [partner] and sided[partner]:
                by_type[kind[owner]]["synapses_partner_kept_same_side"] += abs(float(weight))
            for edge in edges:
                added[edge] = added.get(edge, 0.0) + weight / len(partners)

    new_pre = np.fromiter((p for p, _ in added), dtype=pre.dtype, count=len(added))
    new_post = np.fromiter((q for _, q in added), dtype=post.dtype, count=len(added))
    new_counts = np.fromiter(added.values(), dtype=counts.dtype, count=len(added))
    for p, q, weight in zip(new_pre, new_post, new_counts, strict=True):
        owner = p if p >= len(table) else q
        by_type[kind[originals[owner - len(table)]]]["synapses_added"] += abs(float(weight))
    report["synapses_added"] = float(np.abs(new_counts).sum())
    report["synapses_partner_kept_same_side"] = sum(
        row["synapses_partner_kept_same_side"] for row in by_type.values()
    )
    return (
        extended,
        np.concatenate([pre, new_pre]),
        np.concatenate([post, new_post]),
        np.concatenate([counts, new_counts]),
        report,
    )


_mirror_left_orns = mirror_left_orns  # the model's opt-in keyword has the same public name


def mirror_all_orns(table, pre, post, counts, onto):
    """Diagnostic (lean trace, owner 2026-12-10 "Trace the lean"): give the ``onto`` antenna
    ("left" or "right") a mirrored copy of every receptor cell of the other antenna and silence
    the onto side's own receptor cells (outputs zeroed, side cleared so no stimulus drives them).
    Same copy rule as ``mirror_left_orns``. Not a model change."""
    if onto not in ("left", "right"):
        raise ValueError("onto must be 'left' or 'right'")
    source = _FLIP[onto]
    orn = table.type.str.startswith("ORN_", na=False).to_numpy(dtype=bool)
    originals = list(np.flatnonzero(orn & table.side.eq(source).to_numpy()))
    silenced = orn & table.side.eq(onto).to_numpy()
    kind = table.type.to_numpy()
    by_type = {}
    for cell in originals:
        row = by_type.setdefault(kind[cell], {"copies": 0, "synapses_added": 0.0})
        row["copies"] += 1

    copies = table.iloc[originals].copy()
    copies.loc[:, "side"] = onto
    copies.loc[:, "rootSide"] = onto[0].upper()
    copies.loc[:, "somaSide"] = copies.somaSide.replace(_FLIP)
    copies.loc[:, "instance"] = (
        copies.instance.str.rsplit("_", n=1).str[0] + f"_{onto[0].upper()}_mirrored"
    )
    copies.loc[:, "statusLabel"] = [
        f"lean-trace diagnostic copy of {cell}" for cell in copies.index
    ]
    copies.index = pd.Index(
        [str(MIRROR_ID_OFFSET + int(cell)) for cell in copies.index], name=table.index.name
    )
    base = table.copy()
    base.loc[base.index[silenced], "side"] = ""
    base.loc[base.index[silenced], "statusLabel"] = "lean-trace diagnostic: silenced"
    extended = pd.concat([base, copies], verify_integrity=True)
    new_of = dict(zip(originals, range(len(table), len(extended)), strict=True))
    selected = np.zeros(len(table), dtype=bool)
    selected[originals] = True
    mirror = _counterparts(table)
    added: dict[tuple[int, int], float] = {}

    def counterparts(cell):
        return [new_of[cell]] if cell in new_of else mirror(cell)

    for start in range(0, len(pre), EDGE_BLOCK_ROWS):
        stop = start + EDGE_BLOCK_ROWS
        sources, targets = pre[start:stop], post[start:stop]
        rows = np.flatnonzero(selected[sources] | selected[targets])
        for p, q, weight in zip(sources[rows], targets[rows], counts[start:stop][rows], strict=True):
            if p in new_of:
                partners = counterparts(q)
                edges = [(new_of[p], dst) for dst in partners]
            else:
                partners = counterparts(p)
                edges = [(src, new_of[q]) for src in partners]
            for edge in edges:
                added[edge] = added.get(edge, 0.0) + weight / len(partners)

    new_pre = np.fromiter((p for p, _ in added), dtype=pre.dtype, count=len(added))
    new_post = np.fromiter((q for _, q in added), dtype=post.dtype, count=len(added))
    new_counts = np.fromiter(added.values(), dtype=counts.dtype, count=len(added))
    for p, q, weight in zip(new_pre, new_post, new_counts, strict=True):
        owner = p if p >= len(table) else q
        by_type[kind[originals[owner - len(table)]]]["synapses_added"] += abs(float(weight))
    kept = counts.copy()
    kept[silenced[pre]] = 0
    report = {
        "onto": onto, "copies": len(originals), "silenced": int(silenced.sum()),
        "synapses_silenced": float(np.abs(counts[silenced[pre]]).sum()),
        "synapses_added": float(np.abs(new_counts).sum()), "types": by_type,
    }
    return (
        extended,
        np.concatenate([pre, new_pre]),
        np.concatenate([post, new_post]),
        np.concatenate([kept, new_counts]),
        report,
    )


mirror_all_orns_cells = mirror_all_orns  # the model keyword of the same name shadows it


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
    sensor = table.cell_type.str.startswith(antennal_lobe.ANTENNA_SENSOR_PREFIXES, na=False).to_numpy(dtype=bool)
    local_or_relay = table.cell_class.isin(antennal_lobe.AL_LOCAL_CLASSES).to_numpy()
    relevant_blocks = []
    for start in range(0, len(pre), EDGE_BLOCK_ROWS):
        stop = start + EDGE_BLOCK_ROWS
        left, right = pre[start:stop], post[start:stop]
        relevant = (receptor[left] | sensor[right] | (local_or_relay[left] & local_or_relay[right]))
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
