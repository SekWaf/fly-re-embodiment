"""Which of the 8/9/16/18 ROIs are columns? Correlation between ROIs and mean level, for a few flies. usage: kath_roi.py DIR"""
import sys, glob, os, numpy as np, scipy.io as sio
np.set_printoptions(linewidth=200, precision=2, suppress=True); seen = {}
for f in sorted(glob.glob(sys.argv[1] + "/*62617*.mat")):
    S = np.atleast_1d(sio.loadmat(f, squeeze_me=True, struct_as_record=False)["syncstruct"]); X = np.concatenate([t.dff_green for t in S if np.ndim(t.dff_green) == 2], 1); X = X[:, np.isfinite(X).all(0)]; n = len(X)
    c = np.corrcoef(X); allm = np.array([np.corrcoef(X[i], np.delete(X, i, 0).mean(0))[0, 1] for i in range(n)])
    print(os.path.basename(f)[:26], n, "neighbour r", np.diag(c, 1), "first-last", c[0, -1].round(2), "| with mean of the others", allm, "| sd", X.std(1))
    if seen.setdefault(n, 0) < 1: seen[n] += 1; print(c)
S = np.atleast_1d(sio.loadmat(glob.glob(sys.argv[1] + "/*June1024*.mat")[0], squeeze_me=True, struct_as_record=False)["syncstruct"])
for t in S[:8]:
    ts = t.calc_ts; o = np.nan_to_num(t.odor.astype(float)) > .5; w = np.nan_to_num(t.wind.astype(float)) > .5
    print("odor", ts[o][[0, -1]].round(1) if o.any() else None, "wind", ts[w][[0, -1]].round(1) if w.any() else None, "winddir", t.winddir, "windpos range", np.nanpercentile(t.calc_windpos, [0, 5, 50, 95, 100]).round(1), "heading range", np.nanpercentile(t.calc_heading, [0, 50, 100]).round(1), "corr dheading/dwind", np.round(np.nanmean(np.sign(np.diff(t.calc_heading[::50]) * np.sin(np.radians(np.diff(t.calc_windpos[::50]))))), 2), t.filename[:40])
