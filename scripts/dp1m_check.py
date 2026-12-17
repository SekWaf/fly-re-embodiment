"""Post-hoc observation: DP1m receptor cells per side; firing and synapses onto CB0683."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd, pyarrow.feather as pf
from fly_reembodiment.brain import malecns as m
DATASET = Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0")
folder = Path(sys.argv[1])
rows = json.loads((folder / "trials.json").read_text(encoding="utf-8"))["rows"]
z = np.load(folder / "all_counts.npz"); counts = z["counts"].astype(float); ids = z["neuron_ids"].astype(str)
seeds = sorted({r["seed"] for r in rows}); idx = {(r["seed"], r["arm"]): i for i, r in enumerate(rows)}
arm = {a: counts[[idx[(s, a)] for s in seeds]].mean(0) for a in ("none", "left", "right")}
pos = pd.Series(np.arange(len(ids)), index=ids)
t = m.annotations(DATASET)
w = pd.read_feather(m.checked_file(DATASET, m.CONNECTIONS))
w = w[w.body_post == 527409]; w = w.assign(pre=w.body_pre.astype(str)).set_index("pre").weight
for typ in ("ORN_DP1m", "ORN_DM1", "ORN_VA2", "ORN_DM4"):
    for sd, a in (("left", "left"), ("right", "right")):
        cells = [c for c in t.index[(t.type == typ) & (t.side == sd)] if c in pos.index]
        ev = arm[a][pos[cells]] - arm["none"][pos[cells]]
        base = arm["none"][pos[cells]]
        syn = w.reindex(cells).fillna(0).to_numpy()
        wmean = (ev * syn).sum() / syn.sum() if syn.sum() else float("nan")
        inside = t.loc[cells, "rootSide"].value_counts().to_dict() if "rootSide" in t else {}
        print(f"{typ:9s} {sd:5s} n={len(cells):3d} evoked/cell {ev.mean():6.1f} (min {ev.min():5.1f} max {ev.max():5.1f}) "
              f"rest {base.mean():5.1f}  syn->leftCB0683 {syn.sum():4.0f} on {int((syn>0).sum())} cells, syn-weighted evoked {wmean:6.1f}  rootSide {inside}")
