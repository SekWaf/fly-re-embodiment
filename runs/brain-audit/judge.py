"""All recording lines of gate v4 for one brain file in out/v6 (the burst line is checked at the end by check6.sh). Reads what v_gate.py and s2_score.py just wrote. usage: judge.py NAME BRAIN   e.g. judge.py q1_34 34"""
import json, sys
n, d = sys.argv[1:3]; O = "runs/brain-audit/out/"; NEED = {"turn cells": 5, "memory output": 6, "memory cells": 3, "wind cells": 6, "first smell relay": 8, "lateral horn": 38, "steering": 5, "fan-shaped body": 4}
g = json.load(open(O + f"v_gate_v6_{n[:-len(d)]}.json"))[d]["ok"]; rows = json.load(open(O + "s2_Z.json"))["Z" + n]; miss = [k for k, v in g.items() if not v]
for s, need in NEED.items():
    k = sum(bool(r["ok"]) for r in rows if r["stage"] == s)
    if k < need: miss.append(f"{s} {k}/{need}")
print(d, "PASS" if not miss else "FAIL", n, "misses:", miss)
