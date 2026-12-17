"""Summaries of all four spent donors; no confirmation writer or final checkpoint access."""

import json
import math
import statistics
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE / "dev3"


def read(path):
    return json.loads(path.read_text())


def column(x):
    assert len(x) == 4 and all(math.isfinite(v) for v in x)
    return {"values": x, "mean": statistics.mean(x), "sd": statistics.stdev(x), "n": 4}


def summarize(rows):
    return {k: column([r[k] for r in rows]) for k in rows[0]}


def diagnostic(d):
    out = {}
    files = [read(ROOT / f"{prefix}fast{d}.reset.json") for prefix in ("", "cap")]
    assert files[0]["inputs"] == files[1]["inputs"]
    for prefix, data in zip(["base", "cap"], files, strict=True):
        t = data["transient"]
        assert t[6]["i"] == 160 and t[-1]["i"] == 239
        for j, k in enumerate(("air", "odor")):
            out[f"{prefix}_{k}_factor"] = (t[-1]["norm"][j] / t[6]["norm"][j]) ** (1 / 79)
            for s, m in zip(("leg", "mirrored_leg"), (0, 2), strict=True):
                out[f"{prefix}_{k}_{s}_yaw"] = t[-1]["yaw"][j + m]
        out[f"{prefix}_odor_abs"] = abs(out[f"{prefix}_odor_leg_yaw"])
    out["gain_reduction"] = out["base_odor_factor"] - out["cap_odor_factor"]
    out["abs_yaw_reduction"] = out["base_odor_abs"] - out["cap_odor_abs"]
    for angle in (55, 105):
        r = read(ROOT / f"fast{d}.{angle}.relay.json")
        counts = r["inputs"]
        for j in (0, 1):
            for side, m in (("left", 2), ("right", 4)):
                require = counts[m + j]
                assert require["C_" + side] > 0 and not require["E_" + side]
                assert require["orn_" + side] > 0
        for key, v in r["yaw"].items():
            for i, label in enumerate(("air", "odor")):
                for sign, k in ((1, i), (-1, i + 2)):
                    name = f"{sign * angle}_{key}_{label}"
                    out[name] = sign * v[k]
                    out[name + "_change"] = sign * (v[k] - r["yaw"]["intact"][k])
    return out


def main(tag):
    donors = range(31, 35)
    output = {
        "development_only": True,
        "donors": list(donors),
        "mode_and_cuts": summarize([diagnostic(d) for d in donors]),
    }
    for key in ["final", "fast", "dev3/mbfast", "dev3/softfast", "dev3/morea", "dev3/" + tag]:
        output[key + "_train"] = summarize(
            [read(BASE / f"{key}{d}.retain.json")["losses"] for d in donors]
        )
    for key in ["morea", tag]:
        folder = ROOT / key
        h = read(folder / "held.json")
        extra = []
        for d in donors:
            probe = read(folder / f"{key}{d}.probe.json")
            row = {}
            for i, (angle, stim) in enumerate(probe["trials"]):
                for g in ["yaw", "DNa02_left", "DNa02_right", "pump"]:
                    row[f"{angle}_{stim}_{g}"] = statistics.mean(
                        s["hz"][g][i] for s in probe["summary"][1:3]
                    )
                for k in probe["summary"][0]["counts"]:
                    row[f"{angle}_{stim}_{k}"] = sum(
                        s["counts"][k][i] for s in probe["summary"][1:3]
                    )
            extra.append(row)
        h["held_columns"] = summarize(extra)
        output[key] = h
    (ROOT / "diagnostics.json").write_text(json.dumps(output, allow_nan=False))
    for k in [
        "base_odor_factor",
        "cap_odor_factor",
        "base_odor_abs",
        "cap_odor_abs",
        "gain_reduction",
        "abs_yaw_reduction",
    ]:
        print(k, output["mode_and_cuts"][k])
    print("gates", h["wind_gate"], h["feeding_gate"], h["retained"], h["walk_gate"])


if __name__ == "__main__":
    main(sys.argv[1])
