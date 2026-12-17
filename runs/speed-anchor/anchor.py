"""Validate Stages A and B and freeze their mechanically computed speed anchor."""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

from body_curve import DRIVES, DT, DURATION, SEEDS, SETTLE, extend_curve, sources as body_sources
from support import (COMMAND, HERE, HOLD_SEEDS, HUNGRY_MANIFEST, LEG_MANIFEST, PLAN, PROVENANCE,
                     RESULTS, ROOT, RRN, SIDES, fingerprint, load_json, model_source, stats, write_json)

TARGET = 7.0
BASE_DRIVE = 0.43
HOLD_DURATION = 2.0
HOLD_HZ = 11.8
HOLD_GATE = (9.4, 14.2)


def hold_sources():
    return [fingerprint(path) for path in (ROOT / "runs/rrn-rest/run.py", HUNGRY_MANIFEST,
                                           HERE / "anchor_hold.py")]


def decoder_config(curve, c_anchor):
    from fly_reembodiment.motor import validate_forward_curve

    validate_forward_curve(curve)
    end_drive, end_speed = curve["actuator_drive"][-1], curve["speed_mm_s"][-1]
    if end_speed < TARGET:
        raise ValueError(f"Stage A S_end = {end_speed:.9g} mm/s, below {TARGET:g} mm/s")
    if not math.isfinite(c_anchor) or c_anchor <= 0:
        raise ValueError("Stage B C_anchor must be positive and finite")
    return {"speed_span_hz": (end_speed / end_drive) * BASE_DRIVE * c_anchor / TARGET,
            "speed_ceiling": end_drive / BASE_DRIVE, "native_forward_curve": curve}


def body_input(path):
    data = load_json(path)
    if (data["stage"], data["seeds"], data["duration_s"], data["settle_s"], data["coupling_s"]) != (
        "A", list(SEEDS), DURATION, SETTLE, DT
    ):
        raise ValueError("Unexpected Stage A protocol metadata")
    legacy = load_json(LEG_MANIFEST)["config"]
    if legacy["base_drive"] != BASE_DRIVE or data["original_curve"] != legacy["native_forward_curve"]:
        raise ValueError("Stage A legacy inputs disagree with the leg-loop manifest")
    if data["provenance"] != body_sources() or data["model_source_sha256"] != model_source():
        raise ValueError("Stage A source provenance changed")
    measurements = data["measurements"]
    if tuple(row["drive"] for row in measurements) != DRIVES:
        raise ValueError("Stage A drive matrix is incomplete")
    for row in measurements:
        summary = row["speed_mm_s"]
        values = summary["values"]
        if (len(values) != len(SEEDS) or any(not math.isfinite(x) or x < 0 for x in values)
                or stats(values) != summary):
            raise ValueError(f"Invalid Stage A speed summary at drive {row['drive']}")
    if extend_curve(data["original_curve"], measurements) != data["native_forward_curve"]:
        raise ValueError("Stage A curve disagrees with the saved measurements")
    return data


def hold_input(path, seed):
    row = load_json(path)
    if (row["seed"], row["hz"], row["duration_s"], row["smell"], row["odor_level"]) != (
        seed, HOLD_HZ, HOLD_DURATION, "none", 0.0
    ):
        raise ValueError(f"Invalid Stage B trial settings for seed {seed}")
    if row["sources"] != hold_sources() or row["model_source_sha256"] != model_source():
        raise ValueError(f"Stage B source provenance changed for seed {seed}")
    for group, pair in (COMMAND | {"RRN": RRN}).items():
        for side, cell in pair.items():
            count = row["spike_counts"][group][side]
            if row["cells"][group][side] != [cell] or type(count) is not int or count < 0:
                raise ValueError(f"Invalid Stage B {group} {side} for seed {seed}")
    return row


def compute(body_path, hold_dir):
    stage_a = body_input(body_path)
    curve = stage_a["native_forward_curve"]
    decoder_config(curve, 1.0)  # Check the body floor before requiring Stage B results.
    paths = [hold_dir / f"{seed}.json" for seed in HOLD_SEEDS]
    rows = [hold_input(path, seed) for path, seed in zip(paths, HOLD_SEEDS, strict=True)]
    rates = {side: stats(row["spike_counts"]["RRN"][side] / HOLD_DURATION for row in rows) for side in SIDES}
    rrn_gate = {side: rates[side] | {"pass": HOLD_GATE[0] <= rates[side]["mean"] <= HOLD_GATE[1]}
                for side in SIDES}
    if not all(entry["pass"] for entry in rrn_gate.values()):
        raise ValueError(f"Stage B Roadrunner input gate failed: {rrn_gate}")
    per_seed = [sum(row["spike_counts"][group][side] for group in COMMAND for side in SIDES)
                / (len(COMMAND) * len(SIDES) * HOLD_DURATION) for row in rows]
    command = stats(per_seed)
    end_drive, end_speed = curve["actuator_drive"][-1], curve["speed_mm_s"][-1]
    config = decoder_config(curve, command["mean"])
    return {
        "kind": "REGISTERED", "provenance": PROVENANCE, "target_mm_s": TARGET,
        "base_drive": BASE_DRIVE, "C_anchor": command["mean"], "C_anchor_hz_summary": command,
        "D_end": end_drive, "S_end": end_speed, "span_hz": config["speed_span_hz"],
        "speed_ceiling": config["speed_ceiling"], "native_forward_curve": curve,
        "decoder_config": config, "stage_a": stage_a, "stage_b": rows,
        "stage_b_trial_seeds": HOLD_SEEDS, "stage_b_rrn_gate_hz": HOLD_GATE,
        "stage_b_rrn_by_side": rrn_gate,
        "inputs": [fingerprint(path) for path in (body_path, *paths, LEG_MANIFEST, PLAN, Path(__file__))],
    }


def read_frozen(path):
    data = load_json(path)
    pin = path.with_suffix(".sha256").read_text(encoding="ascii").strip()
    if (data.get("kind") != "REGISTERED" or data.get("provenance") != PROVENANCE or
            sha256(path.read_bytes()).hexdigest() != pin):
        raise ValueError("Stage C requires the pinned registered anchor")
    if data["decoder_config"] != decoder_config(data["native_forward_curve"], data["C_anchor"]):
        raise ValueError("Frozen decoder config differs from the registered formula")
    return data


def freeze(output, data):
    # A resume may verify the original bytes, but never replace an existing calibration.
    if output.exists():
        if json.loads(json.dumps(data, allow_nan=False)) != load_json(output):
            raise ValueError(f"Existing anchor differs from the computed inputs: {output}")
    else:
        write_json(output, data)
    digest = sha256(output.read_bytes()).hexdigest()
    pin = output.with_suffix(".sha256")
    if pin.exists() and pin.read_text(encoding="ascii").strip() != digest:
        raise ValueError(f"Existing anchor pin differs: {pin}")
    if not pin.exists():
        pin.write_text(digest + "\n", encoding="ascii")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--body-only", action="store_true", help="check the Stage A floor before running Stage B")
    args = parser.parse_args()
    body_path = RESULTS / "body_curve.json"
    try:
        if args.body_only:
            decoder_config(body_input(body_path)["native_forward_curve"], 1.0)
        else:
            data = compute(body_path, RESULTS / "hold")
            freeze(RESULTS / "anchor.json", data)
            freeze(HERE / "anchor.json", data)  # Plan path, byte-identical to the runner's results path.
    except (OSError, KeyError, TypeError, ValueError) as error:
        print(f"Anchor refused: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
