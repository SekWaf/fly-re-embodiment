"""Observation, not a test: in the frozen practice brains, held still, heading peak in, where does the wind + smell direction get lost? Per cell group: right-minus-left wind difference, and the direction its population peak points to relative to the wind.
usage (card.sh): where_lost.py FILE..."""
import sys; LIST = sys.argv[1:]; sys.argv = ["s3_swap.py", "", "", "x"]
import re
src = open("runs/brain-audit/s3_swap.py").read(); exec(src[:src.index("G = 0\n")].replace('SRC, HOST, NAME = sys.argv[1].split(","), sys.argv[2].split(","), sys.argv[3]; sys.argv', "sys.argv"))
ins = w.table.instance.fillna("").to_numpy(str); fc = np.flatnonzero(np.char.startswith(ty, "FC2") & (kl == "CX")); fph = np.array([((5.5 - 2 * int(re.search(r"_C(\d+)", ins[i])[1])) % 16) * 2 * np.pi / 16 for i in fc]); S = lambda t, s: (ty == t) & (sd == s)
for f in LIST:
    m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)); R = run((epg, bump)); print(f[-8:], {k: (np.round(v, 2).tolist() if isinstance(v, list) else round(v, 2)) for k, v in turns(R).items()})
    orn = np.flatnonzero(np.char.startswith(ty, "ORN_") & (np.isin(np.arange(len(ty)), p.inputs))); q = lambda x: R[x].mean(0).reshape(8, 2, 4).mean(0).round(1).tolist()
    print("  input check: smell cells clean/smell L", q(orn[sd[orn] == "left"]), "R", q(orn[sd[orn] == "right"]))
    for t in ("LAL138", "PFNa", "PFL3", "PFL2", "DNa02", "DNa01"): print("  ", t, "left minus right, rows clean/smell, wind 45 -45 90 -90:", (R[S(t, "left")].mean(0) - R[S(t, "right")].mean(0)).reshape(8, 2, 4).mean(0).round(2).tolist(), "size of L-R over headings", round(float((R[S(t, "left")].mean(0) - R[S(t, "right")].mean(0)).reshape(8, 2, 4).std(0).mean()), 2))
    z = (R[fc] * np.exp(1j * fph)[:, None]).sum(0); a = np.abs(z) / R[fc].sum(0); ang = np.degrees(np.angle(z * np.exp(-1j * np.array([h for h, _, _ in FULL])))).reshape(8, 2, 4); zz = np.exp(1j * np.radians(ang)).mean(0)
    print("   goal cells FC2: peak minus heading, deg, rows clean/smell, wind 45 -45 90 -90 (wind goal would be the wind angle):", np.degrees(np.angle(zz)).round().tolist(), "agreement", np.abs(zz).round(2).tolist(), "sharpness", a.reshape(8, 2, 4).mean(0).round(2).tolist(), "mean Hz", R[fc].mean(0).reshape(8, 2, 4).mean(0).round(1).tolist(), flush=True)
