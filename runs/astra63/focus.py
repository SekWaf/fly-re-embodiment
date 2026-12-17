"""Select a training subgraph by multi-hop structural flow; no trimming at evaluation."""

from runtime import HERE, ROOT, Ports, load_wiring

# isort: split
import json

import numpy as np
import scipy.sparse as sp
from transfer import GROUPS, groups

from fly_reembodiment.leg_senses import LegSample, encode_window


def graph():
    w = load_wiring("left_orns+even")
    p = Ports(w, 15.0)
    tot = np.asarray(abs(w.W).sum(1)).ravel()
    w.W = (sp.diags(1.0 / np.maximum(tot, 1)) @ w.W).tocsr()
    return w, p


def leg_replay(p, source="active-24208-ahead"):
    file = ROOT.parents[2] / "runs/speed-anchor/results/walk" / source / "trace.jsonl"
    hist = {}
    frames = []
    with file.open() as f:
        for line in f:
            r = json.loads(line)["leg_input"]["samples"]
            rates, hist = encode_window(
                p.legs, {k: LegSample(**v) for k, v in r.items()}, hist, enabled=True
            )
            frames.append([rates.get(i, 0.0) for i in p.mech_pos])
    return np.asarray(frames, dtype=np.float32)


def select(w, p, n=2000):
    targets = groups(p)
    eye = np.eye(6, dtype=np.float32)
    seeds = np.zeros((len(p.typ), 6), dtype=np.float32)
    for (g, s), ii in targets.items():
        k = next(
            i
            for i, G in enumerate(
                [GROUPS[:2], GROUPS[2:6], GROUPS[6:9], GROUPS[9:13], GROUPS[13:15], GROUPS[15:]]
            )
            if g in G
        )
        seeds[ii] = eye[k] / len(ii)
    A = abs(w.W)
    A.data[np.repeat(np.isin(np.arange(len(p.typ)), p.inputs), np.diff(A.indptr))] = 0.0
    # Downstream input sensitivity and upstream receptor reachability.
    backward = seeds.copy()
    for _ in range(6):
        backward = seeds + 0.75 * (A.T @ backward)
    src = np.zeros((len(p.typ), 4), np.float32)
    for i, cells in enumerate(
        [
            np.concatenate(list(p.jo.values())),
            p.orn,
            p.mouth,
            np.concatenate(list(p.taste.values())),
        ]
    ):
        src[cells, i] = 1.0
    forward = src.copy()
    for _ in range(6):
        forward = src + 0.85 * (A @ forward)

    def pick(score, k):
        score = score.copy()
        score[p.inputs] = 0
        return np.argsort(-score)[:k]

    keep = list(np.where(seeds.sum(1) > 0)[0])
    for i, j, fraction in [
        (0, 0, 0.24),
        (1, 0, 0.09),
        (0, 1, 0.13),
        (0, 2, 0.07),
        (1, 2, 0.07),
        (2, 4, 0.13),
        (3, 3, 0.14),
        (2, 3, 0.07),
        (3, 2, 0.06),
    ]:
        keep.extend(pick(backward[:, j] * forward[:, i], round(fraction * n)))
    ix = np.unique(np.r_[keep, w.twin[keep]])
    print(
        "cells",
        len(ix),
        "types",
        len(np.unique(w.type_index[ix])),
        "nnz",
        w.W[ix][:, ix].nnz,
        flush=True,
    )
    print("JO-DN", p.typ[pick(backward[:, 0] * forward[:, 0], 24)], flush=True)
    return ix


def training(p, wide=False, perturb=False):
    data = leg_replay(p)
    # load average walking feedback in training too, mirror at leg level for shared clamp
    values = dict(zip(p.mech_pos, data[50:].mean(0)))
    legs = {}
    for side in "lr":
        for pos in "fmh":
            for typ, ids in p.legs[side + pos].items():
                both = [i for s in "lr" for i in p.legs[s + pos][typ]]
                if both:
                    legs.update(dict.fromkeys(ids, np.mean([values[i] for i in both])))
    trials = {"rest": p.frame(), "fictive": p.frame(fictive="left")}
    for mech in [False, True]:
        for deg in (60, 120):
            for level in (0.0, 0.16, 0.36):
                trials["wind", mech, deg, level] = p.frame(
                    (level,) * 2, np.deg2rad(deg), leg_hz=legs if mech else None
                )
    for level in (0.0, 0.16):
        for key, feet, mouth in [
            ("leg", ("lf",), False),
            ("feet", ("lf", "rf"), False),
            ("oral", (), True),
            ("both", ("lf", "rf"), True),
        ]:
            trials[key, level] = p.frame((level,) * 2, feet=feet, mouth=mouth, leg_hz=legs)
    if wide:
        for deg in (20, 40, 75, 140, -60, -120):
            for level in (0.0, 0.10, 0.22):
                trials["angle", deg, level] = p.frame((level,) * 2, np.deg2rad(deg), leg_hz=legs)
        for deg in (20, -20):
            for key, feet, mouth in [
                ("leg", ("lf",), False),
                ("feet", ("lf", "rf"), False),
                ("oral", (), True),
                ("both", ("lf", "rf"), True),
            ]:
                trials["contact", deg, key] = p.frame(
                    (0.15,) * 2, np.deg2rad(deg), feet, mouth, leg_hz=legs
                )
    if perturb:
        assert wide
        for j in (50, 67, 91):
            for level in (0.0, 0.16):
                trials["jo_off", j, level] = p.frame(
                    (level,) * 2, leg_hz=dict(zip(p.mech_pos, data[j]))
                )
    return trials


if __name__ == "__main__":
    w, p = graph()
    print("train", len(training(p)), flush=True)
    np.save(HERE / "selected.npy", select(w, p))
