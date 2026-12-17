"""confirm-cause-PLAN.md step 4, held still. Per brain: turn of the repaired (Q), unrepaired (U) and scrambled (S) version, heading peak in the compass cells, walking legs replayed, and the firing swap (strengths fixed):
Q's firing of the relay, recorded wind cells and navigation centre forced into U, U's into Q; own firing forced back as a control. Turn measure as in step 3 (8 headings, wind 45, -45, 90, -90, clean / vinegar .135).
Verdict (fixed with the recipe): exact one-sided sign-flip test over the brains. usage (card.sh): step4.py BRAINS NAME"""
import sys; SEEDS, NAME = sys.argv[1].split(","), sys.argv[2]; sys.argv = ["s3_swap.py", "", "", "x"]
import itertools
src = open("runs/brain-audit/s3_swap.py").read(); exec(src[:src.index("G = 0\n")].replace('SRC, HOST, NAME = sys.argv[1].split(","), sys.argv[2].split(","), sys.argv[3]; sys.argv', "sys.argv"))
out = {}
for d in SEEDS:
    R, res = {}, {}
    for v in "QUS": load(v + d); R[v] = run((epg, bump)); res[v] = turns(R[v])
    load("U" + d); res["U with Q firing"] = turns(run((ALL, R["Q"][ALL]))); res["U with own firing"] = turns(run((ALL, R["U"][ALL])))
    load("Q" + d); res["Q with U firing"] = turns(run((ALL, R["U"][ALL]))); res["Q with own firing"] = turns(run((ALL, R["Q"][ALL])))
    out[d] = res; print(d, {k: (round(v["clean"], 1), round(v["smell"], 1), "caused", round(v["smell_caused"], 1)) for k, v in res.items()}, flush=True); (OUT / f"{NAME}.json").write_text(json.dumps(out, indent=1))
def p(x): x = np.asarray(x, float); s = [np.mean(x * f) for f in itertools.product((1, -1), repeat=len(x))]; return float(np.mean(np.array(s) >= x.mean() - 1e-9))
a = lambda k: np.array([out[d][k]["smell_caused"] for d in SEEDS]); sm = np.array([out[d]["Q"]["smell"] for d in SEEDS]); both = np.array([min(out[d]["Q"]["by_wind_correct_way"]) > 0 for d in SEEDS])
print("turns enough (>= 12 with smell, >= 8 caused by it, right way from all 4 winds):", [d for d, x, y, b in zip(SEEDS, sm, a("Q"), both) if x >= 12 and y >= 8 and b])
print("smell-caused: repaired", a("Q").round(1), "unrepaired", a("U").round(1), "scrambled", a("S").round(1)); print("repaired > unrepaired p", p(a("Q") - a("U")), "| repaired > scrambled p", p(a("Q") - a("S")))
gap = (a("Q") - a("U")).mean(); print("swap restores", round(float((a("U with Q firing") - a("U")).mean() / gap), 2), "p", p(a("U with Q firing") - a("U")), "| swap removes", round(float((a("Q") - a("Q with U firing")).mean() / gap), 2), "p", p(a("Q") - a("Q with U firing")), "| own-firing control, largest change", round(float(max(abs(a("U with own firing") - a("U")).max(), abs(a("Q with own firing") - a("Q")).max())), 2))
