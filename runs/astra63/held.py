"""Sealed post-transfer assays. Independent of v4/check4. Run once, not for tuning."""

import argparse
import hashlib
import json
import math

from runtime import HERE, build, checkpoint, restore, torch

# isort: split
import numpy as np
from transfer import groups

from fly_reembodiment.rate_loop import SIDES

SEEDS = tuple(range(30, 35))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summary(x):
    x = np.array(x, dtype=float)
    if x.shape != (len(SEEDS),) or not np.isfinite(x).all():
        raise ValueError("Incomplete sample")
    return {"n": len(x), "values": x.tolist(), "mean": float(x.mean()), "sd": float(x.std(ddof=1))}


def beats(x):
    return x["mean"] > x["sd"]


def arms():
    trials = {}
    for direction, deg in [
        ("still", None),
        ("front", 0),
        ("rear", 180),
        ("left", 90),
        ("right", -90),
    ]:
        for s in (0, 0.12, 0.75):
            trials[f"{direction}_{s}"] = (s, s, deg, (), False)
    for name, l, r in [("L", 1, 0.5), ("R", 0.5, 1), ("Lonly", 1, 0), ("Ronly", 0, 1)]:
        trials[name] = l, r, None, (), False
    for name, feet, oral in [
        ("LF", ("lf",), False),
        ("RF", ("rf",), False),
        ("oral", (), True),
        ("combined", ("lf", "rf"), True),
    ]:
        trials[name] = 0.12, 0.12, 0, feet, oral
    return trials


def verify(p, counts, arm):
    l, r, deg, feet, oral = arm
    zones = {
        None: (),
        0: ("E_left", "E_right"),
        180: ("C_left", "C_right"),
        90: ("C_left", "E_right"),
        -90: ("E_left", "C_right"),
    }
    expected = {}
    for s, level in zip(SIDES, (l, r)):
        idx = p.side[p.orn] == s
        expected["orn_" + s] = (p.rest[idx] + p.pattern[idx] * level).sum()
        for z in "CE":
            name = z + "_" + s
            expected[name] = 15 / math.sqrt(2) * len(p.groups[name]) if name in zones[deg] else 0
        expected["legs_" + s] = 0
        expected["mouth_" + s] = 80 * len(p.groups["mouth_" + s]) * oral
        expected["taste_" + s] = sum(120 * len(p.taste[f]) for f in feet if f[0] == s[0])
    for k, value in expected.items():
        if not np.isclose(counts[k], value * 0.2, rtol=5e-5, atol=1e-5):
            raise ValueError((k, arm, counts[k], value * 0.2))


@torch.no_grad()
def assay(m, p):
    ids = groups(p)
    trials = arms()
    dev = m.bias.device
    idx = torch.as_tensor(p.inputs, device=dev)
    out = {}
    items = list(trials.items())
    for start in range(0, len(items), 6):
        chunk = items[start : start + 6]
        b = len(chunk)
        zero = torch.zeros(m.n, b, device=dev)
        clean = np.tile(p.frame()[:, None], (1, b))

        def run(x, v, steps, zero=zero):
            r, _, v = m(
                zero,
                steps,
                clamp=(idx, torch.as_tensor(x, device=dev)),
                avg_last=40,
                voltage=v,
                return_voltage=True,
            )
            return r.cpu().numpy(), v

        base, v = run(clean, None, 80)
        for j in range(b):
            verify(p, p.audit(base[:, j], clean[:, j], 0.2), trials["still_0"])
        x = np.stack(
            [
                p.frame((l, r), None if deg is None else math.radians(deg), feet, oral)
                for k, (l, r, deg, feet, oral) in chunk
            ],
            1,
        )
        first, v = run(x, v, 40)
        late, v = run(x, v, 80)
        for j, (name, arm) in enumerate(chunk):
            row = {}
            for when, A in (("early", first), ("late", late)):
                counts = p.audit(A[:, j], x[:, j], 0.2)
                verify(p, counts, arm)
                hz = {t + "_" + s: float(A[i, j].mean()) for (t, s), i in ids.items()}
                hz["pump"] = float(A[p.positions(p.circuit["pump_motor_ids"]), j].sum())
                row[when] = {"inputs": counts, "hz": hz}
            out[name] = row
    return out


def contrasts(out):
    r = {k: v["late"]["hz"] for k, v in out.items()}

    def d(k, g="DNa02"):
        return r[k][g + "_left"] - r[k][g + "_right"]

    def lean(k):
        return d(k) - d("still_0")

    nav = {"L": lean("L"), "R": -lean("R")}
    ok = min(nav.values()) >= 3
    for s in (0, 0.12, 0.75):
        for w in ("still", "front", "rear"):
            ok &= abs(d(f"{w}_{s}")) < 0.1
    for w, sign in [("left", 1), ("right", -1)]:
        ok &= sign * lean(w + "_0") < 3
        for level in (0.12, 0.75):
            key = f"{w}_{level}"
            nav[key] = sign * lean(key)
            nav[key + "_interaction"] = sign * (d(key) - d(w + "_0"))
            nav[key + "_yaw"] = sign * (4 * d(key) + d(key, "DNa01"))
            ok &= nav[key] >= 3 and nav[key + "_interaction"] >= 1 and nav[key + "_yaw"] > 0
    feed = {k: r[k]["pump"] - r["front_0.12"]["pump"] for k in ("oral", "combined")}
    pump_ok = all(r[k]["pump"] >= 15 for k in feed) and all(
        r[k]["pump"] < 15 for k in ("front_0.12", "LF", "RF")
    )
    return {"nav": nav, "feed": feed, "nav_ok": bool(ok), "pump_ok": pump_ok}


def summarise(assays):
    data = [contrasts(a) for a in assays]
    verdict = {}
    for label, flag, key in [("nav", "nav_ok", "walk_gate"), ("feed", "pump_ok", "feeding_gate")]:
        stats = {k: summary([d[label][k] for d in data]) for k in data[0][label]}
        verdict[label] = stats
        verdict[flag] = [d[flag] for d in data]
        verdict[key] = sum(verdict[flag]) >= 4 and all(map(beats, stats.values()))
    verdict["statistics"] = {
        a: {
            time: {
                group: {k: summary([trial[a][time][group][k] for trial in assays]) for k in values}
                for group, values in sample.items()
            }
            for time, sample in example.items()
        }
        for a, example in assays[0].items()
    }
    return verdict


def check(variant):
    directory = HERE / variant
    hashes = {str(s): digest(checkpoint(variant, s)) for s in SEEDS}
    m, p = build("cuda", 15.0)
    assays = []
    for seed in SEEDS:
        if (HERE / "STOP").exists():
            raise SystemExit("Paused between parent checkpoints")
        path = directory / f"held{seed}.json"
        if not path.exists():
            restore(m, variant, seed)
            result = {
                "variant": variant,
                "seed": seed,
                "sha256": hashes[str(seed)],
                "data": assay(m, p),
            }
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(result, allow_nan=False))
            tmp.replace(path)
        result = json.loads(path.read_text())
        if (result["variant"], result["seed"], result["sha256"]) != (
            variant,
            seed,
            hashes[str(seed)],
        ):
            raise ValueError("Changed fit")
        assays.append(result["data"])
    verdict = summarise(assays)
    verdict.update(variant=variant, hashes=hashes)
    (directory / "held.json").write_text(json.dumps(verdict, indent=1, allow_nan=False))
    print({k: v for k, v in verdict.items() if k.endswith(("_gate", "_ok"))})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("variant", choices=("N", "B", "BF"))
    parser.add_argument("--experimental", required=True, action="store_true")
    check(parser.parse_args().variant)
