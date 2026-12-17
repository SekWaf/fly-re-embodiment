"""Positive control (observation): goal cells (FC2) held by hand at a direction off the heading; does the steering output turn that way, and how much? Vinegar on both antennae, no wind, walking legs, heading peak in.
Arms per brain: goal 45, -45, 90, -90 deg off the heading, at 8 headings. Same turn measure as step 3 / 4. usage: goal_push.py FILE..."""
import sys; LIST = sys.argv[1:]; sys.argv = ["s3_swap.py", "", "", "x"]
import re
src = open("runs/brain-audit/s3_swap.py").read(); exec(src[:src.index("G = 0\n")].replace('SRC, HOST, NAME = sys.argv[1].split(","), sys.argv[2].split(","), sys.argv[3]; sys.argv', "sys.argv"))
ins = w.table.instance.fillna("").to_numpy(str); fc = np.flatnonzero(np.char.startswith(ty, "FC2") & (kl == "CX")); fph = np.array([((5.5 - 2 * int(re.search(r"_C(\d+)", ins[i])[1])) % 16) * 2 * np.pi / 16 for i in fc])
C = [(h, g) for h in H for g in ANG]; e = np.asarray(epg); hold = (torch.as_tensor(np.r_[e, fc]), np.concatenate([np.stack([50 * np.maximum(0, np.cos(ph - h)) for h, g in C], 1), np.stack([2 + 30 * np.maximum(0, np.cos(fph - h - math.radians(g))) for h, g in C], 1)]).astype(np.float32))
for f in LIST:
    m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)); net = Batch(m, p, 32, hold); net.step(np.tile(p.frame()[:, None], (1, 32)), 80); R = 0
    for j in range(60):
        x = p.frame((.135, .135), None, leg_hz=dict(zip(p.mech_pos, legs[j + 50]))); r = net.step(np.tile(x[:, None], (1, 32))); R = R + r / 40 if j >= 20 else R
    lr = lambda t: R[(ty == t) & (sd == "left")].mean(0) - R[(ty == t) & (sd == "right")].mean(0)
    g4 = lambda v: v.reshape(8, 4).mean(0).round(1).tolist(); y = 4 * lr("DNa02") + lr("DNa01"); z = y.reshape(8, 4).mean(0)
    print(f[-6:], "goal at 45 -45 90 -90: turn (+ = left)", g4(y), "toward the goal", round(float((z[0] - z[1] + z[2] - z[3]) / 4), 1), "deg/s | PFL3 L-R", g4(lr("PFL3")), "| DNa02 L-R", g4(lr("DNa02")), flush=True)
