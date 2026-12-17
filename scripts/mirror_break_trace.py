"""Observation (saved counts, runs/walkmode-mirror): where does mirror symmetry break between the left antenna's E
cells and their mirrored right copies? Per bilateral cell type: response of its same-side (ipsi) cells and of its
opposite-side (contra) cells to E_left alone vs to E_right (mirrored) alone, spikes minus wind off, mean over 12 seeds.
Mirror-symmetric wiring predicts ipsi(E_left on L cells) == ipsi(E_right on R cells)."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from fly_reembodiment.brain import malecns

rows, C = [], []
for w in ("w1", "w2"):
    d = json.loads(Path(f"runs/walkmode-mirror/{w}/trials.json").read_text()); rows += d["rows"]
    z = np.load(f"runs/walkmode-mirror/{w}/all_counts.npz"); C.append(z["counts"]); ids = z["neuron_ids"].astype(str)
C = np.concatenate(C).astype(float)
t = malecns.annotations(Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0")); t.index = t.index.astype(str)
ty = t["type"].fillna("").reindex(ids).fillna("").astype(str).to_numpy()
sd = pd.Series(malecns._side(t), index=t.index).reindex(ids).fillna("").to_numpy()
arm = np.array([r["arm"] for r in rows])
mean = {a: C[arm == a].mean(0) for a in ("off", "E_left", "E_right")}
keep = (ty != "") & np.isin(sd, ["L", "R"]) & ~pd.Series(ty).str.startswith("JO").to_numpy()
df = pd.DataFrame({"type": ty[keep], "side": sd[keep], "dEL": (mean["E_left"] - mean["off"])[keep],
                   "dER": (mean["E_right"] - mean["off"])[keep]})
g = df.groupby(["type", "side"])[["dEL", "dER"]].sum().unstack(fill_value=0)
g = g[(g["dEL"].abs().sum(1) + g["dER"].abs().sum(1)) > 20]
out = pd.DataFrame({"ipsi_EL(L cells)": g[("dEL", "L")], "ipsi_ER(R cells)": g[("dER", "R")],
                    "contra_EL(R cells)": g[("dEL", "R")], "contra_ER(L cells)": g[("dER", "L")]})
out["ipsi_gap"] = out["ipsi_EL(L cells)"] - out["ipsi_ER(R cells)"]
out["contra_gap"] = out["contra_EL(R cells)"] - out["contra_ER(L cells)"]
pd.set_option("display.width", 220)
show = ["WED004", "AMMC", "APN2", "APN3", "WPN", "GNG316", "DNpe023", "MDN", "GNG562", "LAL046", "PS059", "DNa02",
        "DNae005", "DNa03", "PS049", "DNg22", "DNge027"]
print(out.reindex([s for s in show if s in out.index]).round(0).to_string())
print("\nlargest ipsi gaps:\n" + out.reindex(out.ipsi_gap.abs().sort_values(ascending=False).index[:20]).round(0).to_string())
out.to_csv("runs/walkmode-mirror/mirror_break.csv")
