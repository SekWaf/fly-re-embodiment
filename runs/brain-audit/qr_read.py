"""Summary of qr_push.json / qr_wake.json: mean over the 4 brains with 95% t interval."""
import json, sys
import numpy as np
ci = lambda v: "%.2f (%.2f to %.2f) %s" % (np.mean(v), np.mean(v) - 3.182 * np.std(v, ddof=1) / 2, np.mean(v) + 3.182 * np.std(v, ddof=1) / 2, np.round(v, 2).tolist())
for k in sys.argv[1:]:
    d = json.load(open(f"runs/brain-audit/out/{k}.json")); L = list(d); print("=====", k, L)
    for mod in d[L[0]]:
        print("##", mod, "| level", [{a: round(b, 2) for a, b in d[l][mod]["level"].items()} for l in L])
        for arm in d[L[0]][mod]:
            if arm == "level": continue
            o = [d[l][mod][arm] for l in L]; z = [d[l][mod]["nothing"] for l in L]
            print(f"  {arm:12s} first 333 ms", ci([np.mean(x["0-333 ms"]["caused"]) for x in o]), "| 333-1000", ci([np.mean(x["333-1000 ms"]["caused"]) for x in o]))
            if arm == "nothing":
                for i, a in enumerate((45, 90, 120)): print("     clean wind total", a, ci([x["1-2 s"]["toward"][i] for x in o]), "PFL3", np.round([x["1-2 s"]["pfl3"][i] for x in o], 1).tolist())
            print("     SMP108 change", [round(x["watch"]["SMP108"][0] - y["watch"]["SMP108"][0], 1) for x, y in zip(o, z)], "from", [y["watch"]["SMP108"][0] for y in z], "| largest at one heading", [round(float(np.abs(x["0-333 ms"]["per_heading"]).max()), 1) for x in o])
