"""Turn gain from a two-cell DNa02 recording (Rayshubskiy et al., eLife 102230; Dataverse file 11634640,
180501_gfp_3G_ss730_dual_13). Spikes as in dna02_rest_rate.py. Yaw regressed on the rate difference A - B in walking
bins (mean forward > 3 mm/s), bins within 3 s of a stimulus dropped. Several bin widths and yaw lags.
Run with python -I (untrusted data, read only)."""
import json
import sys

import numpy as np
import scipy.io as sio
from scipy.signal import butter, find_peaks, sosfiltfilt

m = sio.loadmat(sys.argv[1], squeeze_me=True)
sr, bsr = int(m["ephys_SR"]), int(m["ball_SR"])
sos = butter(3, [50, 1500], btype="band", fs=sr, output="sos")
peaks = {}
for ch in ("A", "B"):
    hp = sosfiltfilt(sos, m[f"ephys_{ch}"])
    sigma = np.median(np.abs(hp)) / 0.6745
    thr = max(2.0, 6 * sigma)
    peaks[ch] = find_peaks(hp, height=thr, distance=int(0.003 * sr))[0]
    print(ch, "threshold", round(thr, 2), "spikes", len(peaks[ch]), "mean Hz", round(len(peaks[ch]) / (len(hp) / sr), 2))
out = {}
for bw in (0.1, 0.25, 0.5, 1.0):
    for lag in (0.0, 0.1, 0.2):
        n = int(min(len(m["ephys_A"]) / sr, len(m["fwd"]) / bsr) / bw) - 2
        r = {ch: np.bincount((peaks[ch] / sr / bw).astype(int), minlength=n + 5)[:n] / bw for ch in peaks}
        bb = int(round(bw * bsr)); lb = int(round(lag * bsr))
        fwd = m["fwd"][: n * bb].reshape(n, bb).mean(1)
        yaw = m["yaw"][lb: lb + n * bb].reshape(n, bb).mean(1)
        stim = np.zeros(n, bool); idx = (np.flatnonzero(m["stim"]) / sr / bw).astype(int); stim[idx[idx < n]] = True
        near = np.convolve(stim, np.ones(2 * int(3 / bw) + 1), mode="same") > 0
        walk = (fwd > 3) & ~near
        d = r["A"][walk] - r["B"][walk]; y = yaw[walk]
        slope, icpt = np.polyfit(d, y, 1); c = np.corrcoef(d, y)[0, 1]
        sA = np.polyfit(r["A"][walk], y, 1)[0]; sB = np.polyfit(r["B"][walk], y, 1)[0]
        key = f"bin {bw}s lag {lag}s"
        out[key] = dict(n=int(walk.sum()), slope_diff=float(slope), r=float(c), slope_A=float(sA), slope_B=float(sB),
                        rateA=float(r["A"][walk].mean()), rateB=float(r["B"][walk].mean()))
        print(key, {k: round(v, 2) if isinstance(v, float) else v for k, v in out[key].items()})
json.dump(out, open("runs/dna02-dual/gain.json", "w"), indent=1)
