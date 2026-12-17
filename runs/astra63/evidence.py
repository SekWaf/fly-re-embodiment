"""Condense the unversioned observations. No development-trajectory selection."""

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COHORTS = {
    "r3": (100, (60, -60, 15, -15)),
    "r7": (100, (60, -60, 15, -15)),
    "r8": (150, (15, -15)),
    "r10": (150, (60, -60, 15, -15)),
    "r11": (150, (60, -60)),
}


def read(path):
    return json.loads(path.read_text())


def write(name, rows):
    with (ROOT / name).open("w", newline="") as f:
        table = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        table.writeheader()
        table.writerows(rows)


def walks():
    rows = []
    for name, (n, angles) in COHORTS.items():
        episodes = read(ROOT / (name + ".episodes.json"))
        for angle in angles:
            arms = ["active", "blind", "no_wind"]
            if name == "r10" and abs(angle) == 60:
                arms += ["no_yaw", "no_taste"]
            for arm in arms:
                key = f"{name}-81101-6-{angle}-{n}-{arm}"
                path = ROOT / "fleet" / (key + ".json")
                desc = episodes[key]
                measurements = desc["metrics"]
                data = read(path)
                assert data["sha"] == desc["sha"] and len(data["rows"]) == n
                first = {
                    k: next((round(v["t"], 3) for v in data["rows"] if v[k]), "")
                    for k in ("feet", "wet", "meal")
                }
                row = {
                    "id": key,
                    "donor": 30,
                    "body": 81101,
                    "mm": 6,
                    "deg": angle,
                    "s": n * 0.02,
                    "arm": arm,
                }
                row.update({k: round(v, 3) for k, v in desc["counts"].items()})
                for key2 in (
                    "yaw",
                    "closest",
                    "end",
                    "foot",
                    "mouth",
                    "extension",
                    "pump",
                    "windows",
                ):
                    row[key2] = measurements[key2]
                row.update(
                    {
                        "first_foot_s": first["feet"],
                        "first_mouth_s": first["wet"],
                        "first_meal_s": first["meal"],
                        "stopped_meal": desc["stopped"],
                        "eating_without_complete_contact_windows": desc["off_contact_pump"],
                        "replay_max_error": desc["command_max_error"],
                        "state_sha256": data["sha"],
                        "trace_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    }
                )
                rows.append(row)
    write("development-walks.csv", rows)
    print(len(rows), "episodes; max replay discrepancy", max(r["replay_max_error"] for r in rows))


def recordings():
    rows = []
    for name in ("30", "r8", "r10", "r11"):
        d = read(ROOT / (name + ".retain.json"))
        assert len(d["names"]) == 30
        row = {"fit": name, "state_sha256": d["sha"], **d["losses"]}
        for k, v in d["DNI"].items():
            row[k + "_rest"] = v[0]
            row[k + "_delta_fictive_L"] = v[-2] - v[0]
        for k, v in d["MBI"].items():
            row[k + "_rest"] = v[0]
            row[k + "_odor_mean"] = sum(v[24:28]) / 4
        rows.append(row)
    write("development-recordings.csv", rows)


def pulses():
    rows = []
    for name in ("r8", "r10", "r11"):
        for label in (".pulse", ".still.pulse"):
            d = read(ROOT / (name + label + ".probe.json"))
            for r in d["summary"]:
                for i, (angle, stim) in enumerate(d["trials"]):
                    row = {
                        "fit": name,
                        "legs": int(d["legs"]),
                        "s": round(r["start"] * 0.02, 3),
                        "wind_deg": angle,
                        "stimulus": stim,
                    }
                    row.update({k: round(v[i], 3) for k, v in r["counts"].items()})
                    row.update(
                        {
                            k: round(v[i], 4)
                            for k, v in r["hz"].items()
                            if k.startswith(
                                (
                                    "yaw",
                                    "speed",
                                    "DNa02",
                                    "DNa01",
                                    "LAL138",
                                    "ER1",
                                    "ER3a",
                                    "PFNa",
                                    "PFL3",
                                    "EPG",
                                    "FC2",
                                    "saturated",
                                )
                            )
                        }
                    )
                    rows.append(row)
    write("development-pulses.csv", rows)


if __name__ == "__main__":
    recordings()
    pulses()
    walks()
