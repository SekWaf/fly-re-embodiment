"""Round-two confirmation. Not check4, not a development command."""

from runtime import HERE, Ports, build, load_wiring

# isort: split
import hashlib
import json
import sys
from types import SimpleNamespace

import numpy as np
from fleet import run
from held import digest
from probe import assay
from rapid import state
from score import audit, measure, require
from walk import ARM

DONORS = (31, 32, 33, 34)
BEARINGS = (None, 55, -55, 105, -105)
ANGLES = (83, -83, 97, -97, 11, -11, 171, -171)
FOLDER = HERE / "confirmation"
PREFIX = "final"


def stats(values):
    x = np.asarray(values, dtype=float)
    if x.shape != (4,) or not np.isfinite(x).all():
        raise ValueError("Expected four independent parents")
    return {"values": x.tolist(), "mean": float(x.mean()), "sd": float(x.std(ddof=1)), "n": len(x)}


def positive(s):
    return s["mean"] > s["sd"]


def gate(data):
    t = [tuple(x) for x in data["trials"]]
    # Average over 0.4-1.2 s; four 400-ms bins recorded for diagnosis.
    a, b = data["summary"][1:3]

    def get(arm, k):
        return (a["hz"][k][t.index(arm)] + b["hz"][k][t.index(arm)]) / 2

    def lean(arm):
        return get(arm, "DNa02_left") - get(arm, "DNa02_right")

    for window in data["summary"]:
        counts = window["counts"]
        for j, (angle, kind) in enumerate(t):
            for s in ("left", "right"):
                if (counts["orn_" + s][j] > counts["orn_" + s][0] + 0.01) != (kind != "air"):
                    raise ValueError("smell clamp")
                if counts["legs_" + s][j] <= 0:
                    raise ValueError("no leg signal")
                for z in "CE":
                    toward = (angle or 0) * (1 if s == "left" else -1) > 0
                    expected = angle is not None and ((z == "C") == toward)
                    if (counts[z + "_" + s][j] > 0) != expected:
                        raise ValueError("direction")
                sweet = kind in ("oral", "both")
                if (counts["mouth_" + s][j] > 0) != sweet:
                    raise ValueError("mouth")
                if (counts["taste_" + s][j] > 0) != (kind in ("both", "foot" + s[0].upper())):
                    raise ValueError("leg taste")
        for strong, weak in [("left", "right"), ("right", "left")]:
            j = t.index((None, strong))
            if counts["orn_" + strong][j] <= counts["orn_" + weak][j]:
                raise ValueError("wrong stronger side")
    vals = {}
    ok = True
    for angle in BEARINGS[1:]:
        sign = 1 if angle > 0 else -1
        clean = sign * (get((angle, "air"), "yaw") - get((None, "air"), "yaw"))
        ok &= clean < 12
        for stim in ("dynamic", "static"):
            cond = (angle, stim)
            off = (None, stim)
            key = f"{angle}_{stim}"
            yaw = sign * (get(cond, "yaw") - get(off, "yaw"))
            vals[key + "_yaw"] = yaw
            vals[key + "_odor_effect"] = yaw - clean
            vals[key + "_lean"] = sign * (lean(cond) - lean(off))
            ok &= (
                yaw >= 12
                and yaw - clean >= 8
                and vals[key + "_lean"] >= 2
                and abs(get(off, "yaw")) < 5
            )
    side = {
        s: sign * (lean((None, s)) - lean((None, "equal")))
        for sign, s in [(1, "left"), (-1, "right")]
    }
    pump = {s: get((None, s), "pump") for s in ["static", "footL", "footR", "oral", "both"]}
    fed = (
        all(pump[s] < 15 for s in ["static", "footL", "footR"])
        and min(pump["oral"], pump["both"]) >= 15
    )
    return {"metrics": vals, "side": side, "pump": pump, "ok": bool(ok), "fed": bool(fed)}


def held(level=0.065, **options):
    FOLDER.mkdir(parents=True, exist_ok=True)
    specification = json.loads(
        json.dumps({"level": level, "bearings": BEARINGS, "options": options})
    )
    hashes = {str(d): digest(HERE / f"{PREFIX}{d}.pt") for d in DONORS}
    m, p = build("cuda", 15.0, compact=True)
    reports = []
    for seed in DONORS:
        name = f"{PREFIX}{seed}"
        path = FOLDER / (name.split("/")[-1] + ".probe.json")
        if not path.exists():
            m.load_state_dict(state(name))
            data = assay(m, p, name, BEARINGS, level=level, novel=True, **options)
            data["specification"] = specification
            data["sha"] = hashes[str(seed)]
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, allow_nan=False))
            tmp.replace(path)
        data = json.loads(path.read_text())
        if options or "/" in name:
            require(data.get("specification") == specification, "stale probe configuration")
        require(data["name"] == name and data["sha"] == hashes[str(seed)], "stale probe checkpoint")
        reports.append(gate(data))
    nav = {k: stats([r["metrics"][k] for r in reports]) for k in reports[0]["metrics"]}
    sides = {k: stats([r["side"][k] for r in reports]) for k in ("left", "right")}
    feeds = {
        k: stats([r["pump"][k] - r["pump"]["static"] for r in reports]) for k in ("oral", "both")
    }
    retained = []
    for seed in DONORS:
        recording = json.loads((HERE / f"{PREFIX}{seed}.retain.json").read_text())
        weights = state(f"{PREFIX}{seed}")
        require(
            recording["sha"]
            == hashlib.sha256(
                b"".join(weights[k].numpy().tobytes() for k in sorted(weights))
            ).hexdigest(),
            "retention checkpoint",
        )
        d = recording["losses"]
        retained.append(
            all(
                d[k] <= v
                for k, v in {
                    "olsen": 2.5,
                    "ray": 0.6,
                    "gaudry": 0.12,
                    "rest": 0.15,
                    "lh": 0.85,
                    "mbon": 0.6,
                    "kc_rest": 1.8,
                    "dna02_rest": 0.5,
                    "sat": 2,
                }.items()
            )
        )
    resp = sum(r["ok"] for r in reports) >= 3 and all(map(positive, nav.values()))
    feed = sum(r["fed"] for r in reports) >= 3 and all(map(positive, feeds.values()))
    walk_gate = resp and sum(r["ok"] and ok for r, ok in zip(reports, retained)) >= 3
    result = {
        "hashes": hashes,
        "donors": DONORS,
        "per_parent": reports,
        "wind": nav,
        "side": sides,
        "pump": feeds,
        "wind_gate": resp,
        "feeding_gate": feed,
        "retained": retained,
        "walk_gate": walk_gate,
    }
    (FOLDER / "held.json").write_text(json.dumps(result, indent=1, allow_nan=False))
    print("wind", resp, "feeding", feed, "retention", retained, "walk allowed", walk_gate)


def walk():
    gate = json.loads((FOLDER / "held.json").read_text())
    if not gate["walk_gate"]:
        raise SystemExit("No walking: gate failed")
    for d in DONORS:
        name = f"{PREFIX}{d}"
        assert digest(HERE / (name + ".pt")) == gate["hashes"][str(d)]
        run(
            SimpleNamespace(
                name=[name], seeds=[88200 + d], deg=ANGLES, n=200, dist=10, batch=5, arms=ARM
            )
        )


def stopped_meal(trial):
    """Additional endpoint, not a new definition of a meal or motor rule."""
    rows = trial["rows"]
    for j in range(10, len(rows)):
        if not rows[j]["meal"]:
            continue
        xy = np.asarray([r["xy"] for r in rows[j - 10 : j + 1]])
        if np.max(np.linalg.norm(xy - xy[0], axis=1)) <= 0.2:
            return 1
    return 0


def score(*, trace_root=None, seed_base=88200, lateral_angles=(83, 97), tilt=0):
    gates = json.loads((FOLDER / "held.json").read_text())
    require(gates["walk_gate"], "gate")
    p = Ports(load_wiring("left_orns+even"), 15.0)
    metrics = {}
    inputs = {}
    for d in DONORS:
        seed = seed_base + d
        name = f"{PREFIX}{d}"
        st = state(name)
        require(digest(HERE / (name + ".pt")) == gates["hashes"][str(d)], "fit changed")
        sha = hashlib.sha256(b"".join(st[k].numpy().tobytes() for k in sorted(st))).hexdigest()
        init = None
        for angle in ANGLES:
            for arm in ARM:
                if trace_root is None:
                    path = HERE / "fleet" / f"{name}-{seed}-10-{angle}-200-{arm}.json"
                else:
                    path = (
                        trace_root
                        / f"{name.split('/')[-1]}-{seed}-10-{angle}-200-{tilt}-{arm}.json"
                    )
                trial = json.loads(path.read_text())
                require(trial.get("tilt", 0) == tilt, "plume tilt")
                require(
                    [trial[k] for k in ("model", "sha", "seed", "layout", "arm")]
                    == [name, sha, seed, angle, arm],
                    "identity",
                )
                init = init or trial["initial"]
                require(init == trial["initial"], "pose")
                inputs[d, angle, arm] = audit(trial, p, windows=200, distance=10)
                if trace_root is not None:
                    for i, side in enumerate(("left", "right")):
                        inputs[d, angle, arm]["raw_start_" + side] = trial["rows"][0]["ambient"][i]
                metrics[d, angle, arm] = measure(trial, 10) | {"stopped": stopped_meal(trial)}

    def table(src):
        return {
            a: {
                deg: {k: stats([src[d, deg, a][k] for d in DONORS]) for k in src[DONORS[0], deg, a]}
                for deg in ANGLES
            }
            for a in ARM
        }

    odor = {
        str(deg) + side: stats(
            [
                inputs[d, deg, "active"]["orn_" + side] - inputs[d, deg, "blind"]["orn_" + side]
                for d in DONORS
            ]
        )
        for side in ("left", "right")
        for deg in ANGLES
    }
    require(all(map(positive, odor.values())), "odor exposure")

    def mean(d, k, a, angles=ANGLES):
        return np.mean([metrics[d, deg, a][k] for deg in angles])

    def change(k, a):
        return stats([mean(d, k, "active") - (mean(d, k, a) if a else 0.0) for d in DONORS])

    nav = {
        f"progress_minus_{a}": change("progress", a) for a in (None, "blind", "no_wind", "no_yaw")
    }
    for sign in [-1, 1]:
        nav[f"yaw_{sign}"] = stats(
            [
                sign * mean(d, "yaw", "active", [sign * deg for deg in lateral_angles])
                for d in DONORS
            ]
        )
    meal = {a: change("meal", a) for a in ARM if a != "active"}
    count = {a: sum(metrics[d, deg, a]["meal"] for d in DONORS for deg in ANGLES) for a in ARM}
    stationary = {
        a: sum(metrics[d, deg, a]["stopped"] for d in DONORS for deg in ANGLES) for a in ARM
    }
    lateral = all(
        any(metrics[d, sign * deg, "active"]["stopped"] for d in DONORS for deg in lateral_angles)
        for sign in (-1, 1)
    )
    coverage = sum(mean(d, "stopped", "active") > 0 for d in DONORS)
    navigation = all(map(positive, nav.values()))
    joint = sum(
        r["ok"] and r["fed"] and ok for r, ok in zip(gates["per_parent"], gates["retained"])
    )
    success = bool(
        navigation
        and gates["feeding_gate"]
        and joint >= 3
        and lateral
        and stationary["active"] >= 16
        and not count["no_taste"]
        and coverage >= 3
        and all(map(positive, meal.values()))
    )
    data = {
        "inputs": table(inputs),
        "odor": odor,
        "metrics": table(metrics),
        "nav": nav,
        "meal": meal,
        "count": count,
        "stationary": stationary,
        "navigation": navigation,
        "success": success,
    }
    (FOLDER / "score.json").write_text(json.dumps(data, indent=1, allow_nan=False))
    print(count, "nav", navigation, "success", success)


if __name__ == "__main__":
    if sys.argv[2:] == ["--fast"]:
        FOLDER = FOLDER / "fast"
        PREFIX = "fast"
    elif sys.argv[2:]:
        raise SystemExit("Unexpected option")
    {"held": held, "walk": walk, "score": score}[sys.argv[1]]()
