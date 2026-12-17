"""Compare the matched pair: motor spikes per cell group, mouth contact, opening, intake."""
import json
import sys
from pathlib import Path

GROUPS = {
    "MN7 opener L": ["16134", "16892"],
    "MN7 opener R": ["17495", "32092"],
    "MN9 extend L": ["10331"],
    "MN9 extend R": ["16949"],
    "MN11D pump L": ["551398"],
    "MN11D pump R": ["11269", "11393"],
    "MN11V L": ["49829"],
    "MN11V R": ["492462351"],
    "MN12D fill L": ["14237", "533967"],
    "MN12D fill R": ["10619", "440899"],
    "MNx02 (MN12V) L": ["10047"],
    "MNx02 R": ["26137"],
    "forward DNg100/DNg97": ["10045", "10056", "13805", "230783"],
}


def summary(folder: Path) -> dict:
    rows = [json.loads(x) for x in (folder / "trace.jsonl").open()]
    out = {}
    for name, ids in GROUPS.items():
        present = [i for i in ids if i in rows[0]["spike_counts"]]
        out[name] = sum(r["spike_counts"].get(i, 0) for r in rows for i in present) if present else "n/a"
    out["labellum_on_food_windows"] = sum(bool(r.get("labellum_on_food")) for r in rows)
    out["mouth_wet_windows"] = sum(bool(r["pharynx"].get("mouth_wet")) for r in rows)
    out["inlet_wet_windows"] = sum(bool(r["pharynx"].get("inlet_wet")) for r in rows)
    out["fill_active_windows"] = sum(bool(r["pharynx"].get("fill_active")) for r in rows)
    out["max_lobe_angle_rad"] = [
        round(max(r["labella"]["angles_rad"][k] for r in rows), 4) for k in (0, 1)
    ]
    out["swallowed"] = round(max(r["pharynx"].get("swallowed", 0.0) for r in rows), 4)
    out["eating_windows"] = sum(bool(r.get("eating")) for r in rows)
    out["food_remaining"] = rows[-1].get("food_remaining_fraction")
    out["path_mm"] = round(
        sum(
            ((a["position_mm"][0] - b["position_mm"][0]) ** 2 + (a["position_mm"][1] - b["position_mm"][1]) ** 2) ** 0.5
            for a, b in zip(rows, rows[1:])
        ),
        2,
    )
    return out


if __name__ == "__main__":
    res = {Path(p).name: summary(Path(p)) for p in sys.argv[1:]}
    print(json.dumps(res, indent=1))
