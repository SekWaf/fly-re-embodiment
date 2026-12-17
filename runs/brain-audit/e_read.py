"""Plan part E reading. Reached = a foot or the mouth on the sugar. One value per brain per arm and heading; matched by plume, side and body."""
import json, glob, re, sys, itertools
import numpy as np, pandas as pd
from scipy import stats
rows = []
for f in glob.glob("runs/brain-audit/out/walk/*-600.json"):
    n = re.match(r".*[\\/](\D+)(\d+)(\D*?)-(front|behind)-(-?\d+)-(\w+)-p(\d)-600", f)
    b, d, tag, h, a, arm, k = n.groups(); t = json.load(open(f)); r = t["rows"]; xy = np.array([v["xy"] for v in r]); D = np.linalg.norm(xy - t["target"], axis=1)
    touch = [i for i, v in enumerate(r) if v["feet"] or v["wet"]]; yaw = np.degrees(np.unwrap([t["initial"]["yaw_rad"]] + [v["yaw"] for v in r]))
    rows.append(dict(brain=b + tag, donor=int(d), head=h, deg=int(a), arm=arm, plume=k, reached=bool(touch), t_reach=touch[0] * .02 if touch else np.nan, ate=any(v["meal"] for v in r), closest=D.min(), end=D[-1],
        turn2=(yaw[100] - yaw[0]) * np.sign(int(a)), up=min(v["upright"] for v in r), smell=np.mean([np.mean(v["ambient"]) for v in r])))
d = pd.DataFrame(rows); d.to_csv("runs/brain-audit/out/e_rows.csv", index=False)
print(d.groupby(["brain", "head", "arm"]).agg(n=("reached", "size"), reached=("reached", "sum"), ate=("ate", "sum"), closest=("closest", "median"), end=("end", "median"), t=("t_reach", "median"), turn2=("turn2", "median"), up=("up", "min")).round(2).to_string())
if d.donor.nunique() > 1:
    q = d.groupby(["brain", "donor", "head", "arm"]).reached.mean().unstack("arm")
    for (b, h), g in q.groupby(level=[0, 2]):
        for c in [x for x in ("nosmell", "nowind") if x in g]:
            x = (g["smell"] - g[c]).dropna().to_numpy(); obs = x.mean(); p = np.mean([np.mean(x * s) >= obs - 1e-12 for s in itertools.product([1, -1], repeat=len(x))])
            print(b, h, "smell -", c, np.round(x, 2), "mean %.2f sd %.2f" % (obs, x.std(ddof=1) if len(x) > 1 else 0), "exact one-sided p %.3f" % p, "t-test p %.3f" % (stats.ttest_1samp(x, 0, alternative="greater").pvalue if x.std() else np.nan))
