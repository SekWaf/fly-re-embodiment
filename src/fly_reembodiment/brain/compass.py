"""Heading phase of the compass neurons (EPG), recovered from FlyWire connectivity alone.

The annotation table has no protocerebral-bridge glomerulus or ellipsoid-body wedge column,
so the heading each compass neuron stands for is inferred from wiring (docs/tracks/nav.md):

1. Group the EPG by what they synapse onto inside the bridge (PEN, PEG, Delta7, PFL, PFN,
   PFG neurons), average-linkage clustering on cosine distance, ``n_groups`` = 16 (one per
   bridge glomerulus/ellipsoid-body wedge pair; the profile similarity matrix has 16 large
   eigenvalues and then a gap).
2. Link groups by the loop EPG -> PEN -> EPG (+ EPG -> EPG): a PEN neuron reads a glomerulus
   and writes the neighbouring wedge, so linked groups are neighbouring headings.
3. Embed the 16 groups on a ring: the two lowest nonzero eigenvectors of the normalised graph
   Laplacian give an angle per group; ``phase`` = rank on that ring x 22.5 degrees.

The ring's rotation and direction are arbitrary (nothing in the wiring says which group faces
north or whether phase runs clockwise); callers calibrate those separately and say so.
Checks (``ring_checks``): PFL3/PFL1/PEN neurons read neighbouring groups, so the circular
concentration of each neuron's EPG input phase is high for the true ring and low for random
orderings.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

N_GROUPS = 16
PB_TARGET_TYPES = (
    "Delta7",
    "PEN_a(PEN1)",
    "PEN_b(PEN2)",
    "PEG",
    "PFL3",
    "PFL2",
    "PFL1",
    "PFNd",
    "PFNa",
    "PFNp",
    "PFNv",
    "PFNm",
    "PFGs",
)


def _matrix(rows: pd.DataFrame, src: list, dst: list) -> np.ndarray:
    sub = rows[rows.pre.isin(src) & rows.post.isin(dst)]
    pivot = sub.pivot_table(index="pre", columns="post", values="synapses", aggfunc="sum")
    return pivot.reindex(index=src, columns=dst).fillna(0.0).to_numpy()


def _cluster(features: np.ndarray, k: int) -> np.ndarray:
    from scipy.cluster.hierarchy import fcluster, linkage

    unit = features / np.linalg.norm(features, axis=1, keepdims=True).clip(1e-9)
    return fcluster(linkage(unit, "average", metric="cosine"), k, "maxclust") - 1


def _ring_order(group_graph: np.ndarray) -> list[int]:
    """Group indices in ring order from a symmetric weight matrix (diagonal ignored)."""
    w = group_graph + group_graph.T
    np.fill_diagonal(w, 0.0)
    degree = w.sum(1).clip(1e-9)
    lap = np.eye(len(w)) - w / np.sqrt(np.outer(degree, degree))
    _, vec = np.linalg.eigh(lap)
    angle = np.arctan2(vec[:, 2], vec[:, 1])
    return [int(i) for i in np.argsort(angle)]


@dataclass
class CompassMap:
    """EPG heading groups. ``group[id]`` is the ring position 0..15; ``phase_rad[k]`` its angle."""

    epg_ids: list
    group: dict
    members: list  # members[k] = EPG ids at ring position k
    order: list  # order[k] = clustering label sitting at ring position k
    phase_rad: np.ndarray
    group_sizes: list

    def bump(self, heading_rad: float, peak_hz: float = 100.0, half_width: float = np.pi / 2):
        """EPG rates for a heading bump: ``peak_hz * cos`` inside +-``half_width``, else 0."""
        out = {}
        for k, ids in enumerate(self.members):
            d = np.angle(np.exp(1j * (self.phase_rad[k] - heading_rad)))
            rate = (
                peak_hz * float(np.cos(d * (np.pi / 2) / half_width))
                if abs(d) < half_width
                else 0.0
            )
            out.update(dict.fromkeys(ids, max(rate, 0.0)))
        return {k: v for k, v in out.items() if v > 0}

    def nearest_group(self, heading_rad: float) -> int:
        d = np.abs(np.angle(np.exp(1j * (self.phase_rad - heading_rad))))
        return int(np.argmin(d))


def build_compass_map(table: pd.DataFrame, rows: pd.DataFrame, n_groups: int = N_GROUPS):
    """Return a CompassMap from the annotation table and connection rows (pre, post, synapses)."""
    ct = table.cell_type.fillna("")
    epg = sorted(table.index[ct == "EPG"])
    if len(epg) < n_groups:
        raise ValueError(f"only {len(epg)} EPG neurons, need at least {n_groups}")
    pb = sorted(table.index[ct.isin(PB_TARGET_TYPES)])
    label = _cluster(_matrix(rows, epg, pb), n_groups)
    pen = sorted(table.index[ct.isin(["PEN_a(PEN1)", "PEN_b(PEN2)"])])
    cell_graph = _matrix(rows, epg, pen) @ _matrix(rows, pen, epg) + _matrix(rows, epg, epg)
    member = np.zeros((n_groups, len(epg)))
    for c in range(n_groups):
        member[c, label == c] = 1.0
    order = _ring_order(member @ cell_graph @ member.T)
    position = {c: k for k, c in enumerate(order)}
    ids_by_pos = [[] for _ in range(n_groups)]
    for i, c in zip(epg, label, strict=True):
        ids_by_pos[position[int(c)]].append(i)
    group = {i: k for k, ids in enumerate(ids_by_pos) for i in ids}
    return CompassMap(
        epg_ids=epg,
        group=group,
        members=ids_by_pos,
        order=order,
        phase_rad=2 * np.pi * np.arange(n_groups) / n_groups,
        group_sizes=[len(x) for x in ids_by_pos],
    )


def input_phase(cmap: CompassMap, rows: pd.DataFrame, targets: list):
    """Per target neuron: (mean EPG phase it reads, concentration 0..1, EPG synapses)."""
    w = _matrix(rows, cmap.epg_ids, targets)
    ph = np.array([cmap.phase_rad[cmap.group[i]] for i in cmap.epg_ids])
    z = (w * np.exp(1j * ph)[:, None]).sum(0)
    total = w.sum(0)
    return np.angle(z), np.abs(z) / total.clip(1e-9), total


def ring_checks(cmap: CompassMap, table, rows, n_null: int = 500, seed: int = 0) -> dict:
    """Mean concentration of PFL3, PFL1, PEN input phases: true ring vs random orderings."""
    ct = table.cell_type.fillna("")
    out = {}
    rng = np.random.default_rng(seed)
    for name, types in (
        ("PFL3", ["PFL3"]),
        ("PFL1", ["PFL1"]),
        ("PEN", ["PEN_a(PEN1)", "PEN_b(PEN2)"]),
    ):
        tg = sorted(table.index[ct.isin(types)])
        w = _matrix(rows, cmap.epg_ids, tg)
        keep = w.sum(0) > 0
        if not keep.any():
            continue
        w = w[:, keep]
        gid = np.array([cmap.group[i] for i in cmap.epg_ids])

        def conc(perm, w=w, gid=gid):
            ph = 2 * np.pi * perm[gid] / len(perm)
            z = (w * np.exp(1j * ph)[:, None]).sum(0)
            return float((np.abs(z) / w.sum(0).clip(1e-9)).mean())

        true = conc(np.arange(len(cmap.members)))
        null = [conc(rng.permutation(len(cmap.members))) for _ in range(n_null)]
        out[name] = {
            "neurons": int(keep.sum()),
            "true": round(true, 3),
            "null_mean": round(float(np.mean(null)), 3),
            "null_max": round(float(np.max(null)), 3),
            "p": float((np.sum(np.array(null) >= true) + 1) / (n_null + 1)),
        }
    return out


GOAL_TYPES = ("hDeltaA", "hDeltaI", "hDeltaM", "hDeltaH", "FC2A", "FC2B", "FC2C")


def _wrap(a) -> float:
    return float(np.angle(np.exp(1j * a)))


def pfl3_columns(cmap: CompassMap, table, rows, goal_types=GOAL_TYPES):
    """Pair each left PFL3 with the right PFL3 that shares its fan-shaped-body inputs.

    Pairs are the best one-to-one match (Hungarian) of the neurons' input profiles from
    ``goal_types`` (cosine similarity); the match does not use the compass map. Real PFL3
    pairs read heading copies shifted by -67.5 and +67.5 degrees (Westeinde et al. 2024), so
    the right neuron's EPG input phase should lead the left's by about 135 degrees: that is
    the independent check of the map. Returns ({neuron id: column goal phase, radians},
    right-minus-left phase gaps in degrees, mean matched cosine). The column's goal phase is
    the midpoint of the pair's two heading phases.
    """
    from scipy.optimize import linear_sum_assignment

    ct = table.cell_type.fillna("")
    left = sorted(table.index[(ct == "PFL3") & (table.side == "left")])
    right = sorted(table.index[(ct == "PFL3") & (table.side == "right")])
    src = sorted(table.index[ct.isin(goal_types)])
    wl = _matrix(rows, src, left)
    wr = _matrix(rows, src, right)
    wl = wl / np.linalg.norm(wl, axis=0).clip(1e-9)
    wr = wr / np.linalg.norm(wr, axis=0).clip(1e-9)
    sim = wl.T @ wr
    r, c = linear_sum_assignment(-sim)
    phase_l = input_phase(cmap, rows, left)[0]
    phase_r = input_phase(cmap, rows, right)[0]
    column, gaps = {}, []
    for i, j in zip(r, c, strict=True):
        gap = (phase_r[j] - phase_l[i]) % (2 * np.pi)
        column[left[i]] = column[right[j]] = _wrap(phase_l[i] + gap / 2)
        gaps.append(float(np.degrees(gap)))
    return column, gaps, float(sim[r, c].mean())


def goal_phases(rows, ids: list, target_phase: dict) -> dict:
    """Phase of each neuron in ``ids``: circular mean of the phases of the targets it feeds
    (``target_phase`` by neuron id), weighted by synapses. Neurons with no such target are
    left out."""
    targets = list(target_phase)
    w = _matrix(rows, ids, targets)
    z = (w * np.exp(1j * np.array([target_phase[t] for t in targets]))[None, :]).sum(1)
    return {i: float(np.angle(zz)) for i, zz, tot in zip(ids, z, w.sum(1), strict=True) if tot > 0}


def phase_bump(phases: dict, centre_rad: float, peak_hz: float, half_width: float = np.pi / 2):
    """Rates for neurons whose phase lies within ``half_width`` of ``centre_rad`` (cosine)."""
    out = {}
    for i, p in phases.items():
        d = _wrap(p - centre_rad)
        if abs(d) < half_width:
            rate = peak_hz * float(np.cos(d * (np.pi / 2) / half_width))
            if rate > 0:
                out[i] = rate
    return out
