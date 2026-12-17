#!/usr/bin/env python3
"""Exercise routing in a six-cell synthetic LIF brain, plus the mechanical scorer."""

import copy
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from fly_reembodiment.motor import MeasuredSteeringReadout
from fly_reembodiment.orn import OrnSense
from fly_reembodiment.parts import WindOnAntennae
from fly_reembodiment.senses import WindSense, jo_wind_ids
from wind_still_run import (
    ACTIVE, BEARINGS, DT, JO_SIZES, MANIFEST, ODORS, SHARDS, SIDES, STEPS, SWEEP,
    run_trial, wind_rates,
)
from wind_still_score import DN_GROUPS, score


def synthetic_delivery():
    from fly_reembodiment.brain.fast import FastBrain

    jo = {(group[0], group[2:]): [group] for group in JO_SIZES}
    orn = {side: [side] for side in SIDES}
    ids = list(JO_SIZES) + list(SIDES)
    brain = FastBrain.from_signed_counts(
        ".", ids, [], np.array([0]), np.array([0]), np.array([0.0]), {"kind": "synthetic"},
    )
    ann = pd.DataFrame({"cell_type": ["ORN_DM1", "ORN_DM1"], "side": SIDES}, index=list(SIDES))
    smell = OrnSense(annotation_loader=lambda _: ann)
    smell.attach(brain, None)
    steering = MeasuredSteeringReadout({side: [] for side in SIDES}, {
        name: {side: [] for side in SIDES} for name in ("DNa01", "DNa02")
    })
    wind = WindOnAntennae(WindSense(jo, 200))
    state, dynamics = brain.get_state(), copy.deepcopy(smell.dynamics)

    def trial(arm, odor):
        rates, _ = wind_rates(wind, 200, arm)
        return run_trial(brain, smell, steering, state, dynamics, 121, odor, rates, orn)

    air, _, air_dose = trial("off", 0)
    odor_only, _, _ = trial("off", 0.044)
    assert all(odor_only[ids.index(side)] > air[ids.index(side)] for side in SIDES)
    for arm in BEARINGS:
        counts, trace, dose = trial(arm, 0.044)
        assert {group for group in JO_SIZES if counts[ids.index(group)] > 0} == set(ACTIVE[arm])
        assert all(dose[side] > air_dose[side] for side in SIDES)
        assert all(counts[ids.index(side)] > 0 for side in SIDES)
        repeat, repeat_trace, repeat_dose = trial(arm, 0.044)
        assert np.array_equal(counts, repeat) and trace == repeat_trace and dose == repeat_dose
        print(f"Synthetic {arm}: " + ", ".join(f"{cell}={count}" for cell, count in zip(ids, counts)))
    print("Synthetic stimulus delivery and exact repeat: OK")


def fixtures(gains):
    wind = WindOnAntennae(WindSense({(g[0], g[2:]): [g] for g in JO_SIZES}, 15))
    return [
        {"worker": worker, "gains_hz": gains, "steps": STEPS, "dt_s": DT, "speed_m_s": 0.04,
         "manifest_sha256": "synthetic", "weights_sha256": "synthetic",
         "jo_ids": {g: [f"{g}_{i}" for i in range(n)] for g, n in JO_SIZES.items()},
         "orn_sizes": dict.fromkeys(SIDES, 2), "dn_ids": {g: [g] for g in DN_GROUPS},
         "repeats": [{"gain_hz": gain, "identical": True} for gain in gains],
         "rows": [fixture_row(gain, seed, odor, arm, wind) for gain in gains for seed in seeds
                  for odor in ODORS for arm in BEARINGS]}
        for worker, seeds in SHARDS.items()
    ]


def fixture_row(gain, seed, odor, arm, wind):
    _, hz = wind_rates(wind, gain, arm)
    cells = {g: [int(g in ACTIVE[arm]) * 10] * n for g, n in JO_SIZES.items()}
    return {
        "gain_hz": gain, "seed": seed, "odor": odor, "wind": arm, "jo_hz": hz, "jo_cells": cells,
        "orn_dose": dict.fromkeys(SIDES, 100.0 if odor else 30.0),
        "spikes": {g: sum(counts) for g, counts in cells.items()} |
                  dict.fromkeys(SIDES, 100 if odor else 30) | dict.fromkeys(DN_GROUPS, 0),
        "yaw_deg_s": ({"left": 5, "right": -5}.get(arm, 0) * int(bool(odor))) + (seed - 124.5) / 4,
    }


def scorer_cases():
    results = score(fixtures(SWEEP), SWEEP)
    assert [value["status"] for value in results.values()] == ["pass"] * 3
    assert results["5"]["paired_odor_increase_deg_s"] == {"n": 8, "mean": 5.0, "sd": 0.0}
    gains = (15.0,)
    saved = fixtures(gains)
    for worker in saved:
        for row in worker["rows"]:
            row["yaw_deg_s"] += 6
    assert score(saved, gains)["15"]["status"] == "fail"

    saved = fixtures(gains)
    for worker in saved:
        for row in worker["rows"]:
            if not row["odor"]:
                row["yaw_deg_s"] += {"left": 5, "right": -5}.get(row["wind"], 0)
    assert score(saved, gains)["15"]["status"] == "fail"

    saved = fixtures(gains)
    for worker in saved:
        for row in worker["rows"]:
            row["jo_cells"]["C_left"] = [0] * JO_SIZES["C_left"]
            row["spikes"]["C_left"] = 0
            row.pop("yaw_deg_s")
    assert score(saved, gains)["15"]["status"] == "uninterpretable"
    saved = fixtures(gains)
    saved[1]["repeats"][0]["identical"] = False
    assert score(saved, gains)["15"]["status"] == "uninterpretable"
    saved[1]["rows"].pop()
    try:
        score(saved, gains)
    except ValueError as exc:
        assert "missing 1 trials" in str(exc)
    else:
        raise AssertionError("scorer accepted an incomplete shard")
    print("Scorer: sweep pass, fixed lean, odor-independent contrast, failed input, failed repeat, missing trial: OK")


def annotation_check():
    import json

    from fly_reembodiment.brain import malecns

    config = json.loads(MANIFEST.read_text(encoding="utf-8"))["config"]
    table = malecns.annotations(Path(config["dataset_path"]))
    sizes = {f"{zone}_{side}": len(ids) for (zone, side), ids in jo_wind_ids(table).items()}
    assert sizes == JO_SIZES
    print(f"Pinned annotations only: {sizes}")


def main():
    assert os.environ.get("FLY_BRAIN_SLOTS") == "0", "synthetic checks require FLY_BRAIN_SLOTS=0"
    with TemporaryDirectory(prefix="wind-still-synthetic-") as cache:
        os.environ["NUMBA_CACHE_DIR"] = cache
        synthetic_delivery()
        scorer_cases()
        annotation_check()
    print("Smoke complete. Full MaleCNS builds and runs: 0")


if __name__ == "__main__":
    main()
