"""Measured DNa02 firing rate from Rayshubskiy et al. (eLife 102230) single-cell recordings (bins within 3 s of a stimulus dropped).

Spikes: 50-1500 Hz band-pass, peaks above max(2.0 mV-equivalent, 6 x MAD-sigma), 3 ms dead time.
Behaviour from the ball (100 Hz): 1 s bins classified quiet (|fwd| < 1 mm/s and |yaw| < 20 deg/s, the whole bin)
or walking (mean fwd > 3 mm/s). Run with python -I on the downloaded .mat files (untrusted data, read only).
"""
import json
import sys

import numpy as np
import scipy.io as sio
from scipy.signal import butter, find_peaks, sosfiltfilt

out = {}
for path in sys.argv[1:]:
    m = sio.loadmat(path, squeeze_me=True)
    sr, bsr = int(m["ephys_SR"]), int(m["ball_SR"])
    v = m["ephys_A"]
    hp = sosfiltfilt(butter(3, [50, 1500], btype="band", fs=sr, output="sos"), v)
    sigma = np.median(np.abs(hp)) / 0.6745
    thr = max(2.0, 6 * sigma)
    peaks, _ = find_peaks(hp, height=thr, distance=int(0.003 * sr))
    n_bins = min(len(v) // sr, len(m["fwd"]) // bsr)
    spikes = np.bincount(peaks // sr, minlength=n_bins)[:n_bins]
    fwd = m["fwd"][: n_bins * bsr].reshape(n_bins, bsr)
    yaw = m["yaw"][: n_bins * bsr].reshape(n_bins, bsr)
    stim = np.bincount(np.flatnonzero(m["stim"]) // sr, minlength=n_bins)[:n_bins] > 0
    near = np.convolve(stim, np.ones(7), mode="same") > 0  # drop bins within 3 s of any stimulus
    quiet = (np.abs(fwd).max(1) < 1) & (np.abs(yaw).max(1) < 20) & ~near
    walk = (fwd.mean(1) > 3) & ~near
    # left/right turning: DNa02 recorded side unknown here; report rate vs yaw for walking bins
    res = {"duration_s": int(n_bins), "stim_bins": int(stim.sum()), "threshold": float(thr), "noise_sigma": float(sigma),
           "rate_all_hz": float(spikes.mean()),
           "quiet_bins": int(quiet.sum()), "rate_quiet_hz": float(spikes[quiet].mean()) if quiet.any() else None,
           "rate_quiet_sd_bins": float(spikes[quiet].std()) if quiet.any() else None,
           "walk_bins": int(walk.sum()), "rate_walk_hz": float(spikes[walk].mean()) if walk.any() else None,
           "rate_walk_sd_bins": float(spikes[walk].std()) if walk.any() else None,
           "corr_rate_yaw_walking": float(np.corrcoef(spikes[walk], yaw[walk].mean(1))[0, 1]) if walk.sum() > 2 else None}
    out[path.replace("\\", "/").split("/")[-1]] = res
    print(path.split("/")[-1], json.dumps({k: (round(x, 2) if isinstance(x, float) else x) for k, x in res.items()}))
json.dump(out, open(__import__("os").environ.get("RATES_OUT", "runs/dna02-rest/rates.json"), "w"), indent=1)
