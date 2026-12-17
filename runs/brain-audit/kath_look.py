"""Look at the structure of the Kathman 2026 imaging files (no peak-direction analysis). usage: kath_look.py DIR"""
import sys, glob, os, numpy as np, scipy.io as sio
for i, f in enumerate(sorted(glob.glob(sys.argv[1] + "/*.mat"))):
    s = sio.loadmat(f, squeeze_me=True, struct_as_record=False); k = [a for a in s if a[0] != "_"]; S = np.atleast_1d(s[k[0]])
    g = lambda t, a: getattr(t, a, None)
    if i == 0:
        t = S[0]
        for a in t._fieldnames: v = getattr(t, a); print("  ", a, type(v).__name__, getattr(v, "shape", v), (np.round(np.ravel(v)[:4].astype(float), 3) if isinstance(v, np.ndarray) and v.dtype.kind in "fiu" and v.size else ""))
    on = lambda a: "".join(str(int(np.any(g(t, a)))) if g(t, a) is not None else "?" for t in S)
    print(os.path.basename(f)[:-15], k, "trials", len(S), "roi", sorted({np.shape(g(t, "dff_green"))[0] for t in S if np.ndim(g(t, "dff_green")) == 2}), "sec", sorted({int(round(np.ptp(np.ravel(g(t, "calc_ts"))[np.isfinite(np.ravel(g(t, "calc_ts")))]))) for t in S if np.size(g(t, "calc_ts"))})[:6], "wind", on("wind_on"), "odor", on("odor_on"), "closed", on("closed_loop"), "plume", "".join("1" if np.size(g(t, "plume_valve")) and np.any(np.nan_to_num(np.ravel(g(t, "plume_valve")).astype(float))) else "0" for t in S), flush=True)
