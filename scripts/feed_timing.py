#!/usr/bin/env python3
"""How long must sugar touch the labellum before the brain decides to eat? (runs/feed-timing)

Open loop, the closed-loop test's exact brain and parts (scripts/feed_closed_test.py config:
balanced wiring, one-sided groups removed, cut antennal lobe x0.16, walking-state drive), no body.
Smell is held at a fixed antenna intensity (or off); labellar sugar receptor neurons get 50 Hz
pulses of several lengths; the loop's FeedingReadout (24 proboscis motor neurons, 3 spikes per
0.2 s) gives the eat decision. One continuous brain: pulses in shuffled order, 0.8 s apart.

    uv run --frozen python scripts/feed_timing.py run
    uv run --frozen python scripts/feed_timing.py summary
"""

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
ROOT = Path("runs/feed-timing")
DT = 0.02
PULSES_S = (0.04, 0.08, 0.12, 0.16, 0.24, 0.4)
REPEATS = 8
ODOR = {"on": (0.4, 0.4), "off": (0.0, 0.0)}
PRE_S, POST_S, GAP_S = 0.2, 0.4, 0.8
SEED = 720


def run() -> None:
    from feed_closed_test import config

    from fly_reembodiment import foraging
    from fly_reembodiment.feeding import FeedingReadout, LabellumTasteSense
    from fly_reembodiment.pipeline import ReadoutContext, StepContext, attach, merge_stimuli

    cfg = config("sugar", SEED)
    circuit = json.loads(Path(cfg["circuit"]).read_text(encoding="utf-8"))
    parts = foraging.make_parts(cfg, DATASET, circuit, plume_mode=False)
    feeding = next(r for r in parts.readouts if isinstance(r, FeedingReadout))
    taste = next(s for s in parts.senses if isinstance(s, LabellumTasteSense))
    senses = [s for s in parts.senses if s is not taste]
    brain, _ = foraging.make_brain(cfg, DATASET, extra_readouts=feeding.readout_ids)
    for part in parts.all():
        attach(part, brain, None)
    sugar = dict.fromkeys(taste.sugar_ids, taste.sugar_hz)

    trials = [(o, p) for o in ODOR for p in PULSES_S for _ in range(REPEATS)]
    random.Random(SEED).shuffle(trials)
    t, out = 0.0, []

    def step(odor, taste_on):
        nonlocal t
        ctx = StepContext(t, DT, None, None, None, odor)
        stim = merge_stimuli([(s.name, s.stimulus(ctx)) for s in senses], exclusive=("smell",))
        stim.update(sugar if taste_on else {})
        rates = brain.step(DT, stim)
        sig = feeding.read(rates, ReadoutContext(t, DT, False, brain.last_spike_counts))
        t += DT
        n = sum(brain.last_spike_counts.get(i, 0) for i in feeding.readout_ids)
        return n, bool(sig["eat"])

    for _ in range(round(1.0 / DT)):  # settle
        step(ODOR["on"], False)
    for k, (smell, pulse) in enumerate(trials):
        odor = ODOR[smell]
        spikes, eat_at = [], None
        n_pre, n_pulse = round(PRE_S / DT), round(pulse / DT)
        for i in range(n_pre + n_pulse + round(POST_S / DT)):
            n, eat = step(odor, n_pre <= i < n_pre + n_pulse)
            spikes.append(n)
            if eat and eat_at is None and i >= n_pre:
                eat_at = round((i - n_pre + 1) * DT, 3)
        out.append(
            {"smell": smell, "pulse_s": pulse, "spikes": spikes, "eat_after_onset_s": eat_at}
        )
        print(
            k, smell, pulse, "eat" if eat_at is not None else "-", eat_at, sum(spikes), flush=True
        )
        for _ in range(round(GAP_S / DT)):
            step(odor, False)
        feeding.reset()
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / "trials.json").write_text(json.dumps(out), "utf-8")


def summary() -> dict:
    trials = json.loads((ROOT / "trials.json").read_text("utf-8"))
    n_pre = round(PRE_S / DT)
    res = {}
    for smell in ODOR:
        for pulse in PULSES_S:
            ts = [x for x in trials if x["smell"] == smell and x["pulse_s"] == pulse]
            n_pulse = round(pulse / DT)
            res[f"{smell} {pulse:g}s"] = {
                "eat": sum(x["eat_after_onset_s"] is not None for x in ts),
                "of": len(ts),
                "eat_after_onset_s": sorted(
                    x["eat_after_onset_s"] for x in ts if x["eat_after_onset_s"] is not None
                ),
                "spikes_pre": sum(sum(x["spikes"][:n_pre]) for x in ts) / len(ts),
                "spikes_during": sum(sum(x["spikes"][n_pre : n_pre + n_pulse]) for x in ts)
                / len(ts),
                "spikes_after": sum(sum(x["spikes"][n_pre + n_pulse :]) for x in ts) / len(ts),
                "first_spike_after_onset_s": sorted(
                    next(((i + 1) * DT for i, n in enumerate(x["spikes"][n_pre:]) if n), None) or -1
                    for x in ts
                ),
            }
    shortest = {
        smell: next((p for p in PULSES_S if res[f"{smell} {p:g}s"]["eat"] >= 7), None)
        for smell in ODOR
    }
    out = {"conditions": res, "shortest_pulse_eaten_7_of_8": shortest}
    (ROOT / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps(out, indent=1))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("cmd", choices=("run", "summary"))
    args = parser.parse_args()
    run() if args.cmd == "run" else summary()
    return 0


if __name__ == "__main__":
    sys.exit(main())
