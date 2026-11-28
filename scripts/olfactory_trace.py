#!/usr/bin/env python3
"""Record every neuron's spikes while odor reaches one antenna, to trace where the side
of the odor is lost between the relay neurons and the steering neurons DNa01/DNa02.

Uses the balanced + 40% brain (as the closed loop does), optionally with every
receptor neuron's output multiplied by ``--k`` and an antennal-lobe variant
(``fly_reembodiment.brain.antennal_lobe``). Drives the receptor neurons of the given
glomeruli on one antenna at a fixed rate, and optionally the other antenna's at a
fraction of it. Writes ``counts.npz`` (spike counts, one row
per trial, columns in completeness-file order) and ``report.json``.

    uv run --frozen python scripts/olfactory_trace.py --variant measured --k 0.3 \\
        --output runs/olf-trace/measured
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from fly_reembodiment.brain import FlyWireBrain
from fly_reembodiment.brain import antennal_lobe as al
from fly_reembodiment.brain.fast import FastBrain
from fly_reembodiment.brain.symmetry import (
    bilateral_balance_factors,
    ipsilateral_orn_pairs,
    one_sided_rows,
    type_pairs,
)
from fly_reembodiment.senses import jo_wind_ids

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
# Semmelhack & Wang 2009 (PMC2702439): apple cider vinegar at 3 ppm excites DM1, DM4,
# DP1m robustly and DM2, VA2, VM2 to varying degrees; DM1 and VA2 drive attraction.
# DNa01 and DNa02, left and right (configs/circuits/olfactory_vinegar6_v783.json)
STEERING = [
    "720575940627787609",
    "720575940644438551",
    "720575940629327659",
    "720575940604737708",
]
VINEGAR_GLOMERULI = ("DM1", "DM4", "DP1m", "DM2", "VA2", "VM2")
# windowed readouts: DNa01 L/R, DNa02 L/R (STEERING order), DNg13 L/R (Yang et al. 2024)
WINDOW_READOUTS = STEERING + ["720575940616471052", "720575940606112940"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--variant", choices=al.VARIANTS, default="source")
    parser.add_argument("--k", type=float, default=1.0, help="receptor output factor")
    parser.add_argument(
        "--feedback-scale", type=float, default=1.0, help="remaining AL excitatory feedback x"
    )
    parser.add_argument("--glomeruli", nargs="+", default=["DM1", "VA2"])
    parser.add_argument("--rate", type=float, default=50.0, help="receptor rate (Hz)")
    parser.add_argument("--antennae", nargs="+", default=["left", "right"])
    parser.add_argument(
        "--other-fraction",
        type=float,
        default=0.0,
        help="the other antenna's receptors fire at this fraction of --rate (0: silent; "
        "0.95: a 5%% left/right difference, as Gaudry et al. 2013 found flies detect)",
    )
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    parser.add_argument("--duration", type=float, default=0.5)
    parser.add_argument("--ipsi-boost", type=float, default=1.4)
    parser.add_argument(
        "--no-balance", action="store_true", help="keep the original left/right wiring"
    )
    parser.add_argument(
        "--dn-drive",
        type=float,
        default=0.0,
        help="background Poisson drive (Hz) to DNa01/DNa02 on both sides, standing in for "
        "the walking-state input the model lacks (hand-set; 0: none)",
    )
    parser.add_argument("--dn-drive-mv", type=float, default=2.0, help="mV per drive event")
    parser.add_argument(
        "--wind-from",
        nargs="+",
        choices=["left", "right"],
        help="side wind trials instead of one-sided odor: wind from this side excites zone C "
        "of the Johnston's organ on that antenna and zone E on the other; odor (if --rate > 0) "
        "reaches both antennae equally",
    )
    parser.add_argument(
        "--wind-rate", type=float, default=50.0, help="Johnston's organ zone rate (Hz, hand-set)"
    )
    parser.add_argument(
        "--clamp-receptors",
        action="store_true",
        help="remove brain input onto all olfactory receptor neurons (and the Johnston's organ "
        "wind zones): receptor spikes start in the antenna, so the stimulus alone sets them",
    )
    parser.add_argument(
        "--relay-scale",
        type=float,
        default=1.0,
        help="diagnostic: multiply the two-antennae relay M_l2PNl20 -> SIP022 connections "
        "(where the smell side is diluted) by this factor (1: unchanged)",
    )
    parser.add_argument(
        "--drop-one-sided",
        action="store_true",
        help="remove input groups that exist on one side of the brain only (the bilateral "
        "balance cannot equalize them)",
    )
    parser.add_argument(
        "--vision-from",
        nargs="+",
        choices=["left", "right", "none"],
        help="sight side trials instead of one-sided odor: both eyes see the arena's mean band "
        "light (--eye-light), and this eye's middle and floor bands are --eye-delta brighter "
        "('none': both equal); odor (if --rate > 0) reaches both antennae equally",
    )
    parser.add_argument(
        "--eye-light",
        type=float,
        nargs=3,
        default=[1.0, 0.607, 0.189],
        metavar=("SKY", "MIDDLE", "FLOOR"),
        help="band brightness 0..1 for both eyes (default: mean of the 2026-11-24 sight runs)",
    )
    parser.add_argument("--eye-delta", type=float, default=0.3, help="added brightness, 0..1")
    parser.add_argument(
        "--vision-rate", type=float, default=50.0, help="photoreceptor Hz at brightness 1"
    )
    parser.add_argument(
        "--view-from",
        nargs="+",
        choices=["left", "right", "none"],
        help="sight trials from rendered views (--eye-view): the eyes see the food blob "
        "ahead-left or ahead-right ('none': no eye input at all); odor reaches both antennae "
        "equally",
    )
    parser.add_argument(
        "--eye-view",
        type=Path,
        default=Path("runs/sight-lamina/views.npz"),
        help="views.npz from scripts/render_eye_views.py",
    )
    parser.add_argument(
        "--eye-encoder",
        choices=["photoreceptor", "lamina"],
        default="photoreceptor",
        help="photoreceptor: R1-8 driven by their own ommatidium, model signs; lamina: "
        "sign-corrected, photoreceptors silent and L1-L3 driven (senses.py)",
    )
    parser.add_argument("--lamina-rest", type=float, default=30.0, help="L1-L3 Hz at eye mean")
    parser.add_argument("--lamina-gain", type=float, default=1.0)
    parser.add_argument(
        "--window",
        type=float,
        default=0.0,
        help="fast engine only: also record the steering neurons (DNa01, DNa02, DNg13) in "
        "windows of this many seconds (e.g. 0.02, the closed-loop coupling step)",
    )
    parser.add_argument(
        "--engine",
        choices=["brian2", "fast"],
        default="brian2",
        help="brian2: reference simulator; fast: compiled twin (brain/fast.py), same equations",
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.window and args.engine != "fast":
        parser.error("--window needs --engine fast")
    if sum(bool(x) for x in (args.vision_from, args.wind_from, args.view_from)) > 1:
        parser.error("--vision-from, --view-from and --wind-from are separate trial kinds")
    args.output.mkdir(parents=True, exist_ok=False)
    eyes = json.loads(Path("configs/circuits/senses_v783.json").read_text("utf-8"))["vision"]

    table = al.load_annotations(DATASET)
    all_ids = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    receptors = {
        side: sorted(
            table.index[
                table.cell_type.isin([f"ORN_{g}" for g in args.glomeruli]) & (table.side == side)
            ]
        )
        for side in ("left", "right")
    }
    jo = jo_wind_ids(table)  # Johnston's organ wind zones C and E (Yorozu et al. 2009)
    clamped = sorted(table.index[table.cell_type.fillna("").str.startswith("ORN_")])
    clamped += [i for v in jo.values() for i in v]
    rows = al.load_rows(DATASET)
    factors, variant_report = al.variant_factors(
        rows, table, args.variant, args.k, args.feedback_scale
    )
    balance, balance_report = (
        (None, None) if args.no_balance else bilateral_balance_factors(DATASET)
    )
    ipsi_pairs = ipsilateral_orn_pairs(DATASET)
    keep = np.where(one_sided_rows(DATASET), 0.0, 1.0) if args.drop_one_sided else None
    relay_pairs = type_pairs(DATASET, "M_l2PNl20", "SIP022") if args.relay_scale != 1 else []
    engine = FastBrain if args.engine == "fast" else FlyWireBrain
    brain = engine(DATASET, all_ids, seed=args.seeds[0])
    trials, counts, windows = [], [], []
    window_idx = np.array([all_ids.index(i) for i in WINDOW_READOUTS])
    eye_senses, views = None, None
    if args.view_from:
        import flygym

        from fly_reembodiment.senses import ExtraSenses, ommatidium_bands

        manifest = json.loads(Path("configs/circuits/senses_v783.json").read_text("utf-8"))
        emap = json.loads(Path("configs/circuits/eye_map_v783.json").read_text("utf-8"))
        id_map = np.load(
            Path(flygym.__file__).parent.parent
            / "flygym/assets/model/neuromechfly/vision/ommatidia_id_map.npy"
        ).astype(int)
        eye_senses = ExtraSenses(
            manifest,
            ("smell", "vision"),
            ommatidium_bands(id_map, manifest["vision"]["bands"]),
            args.vision_rate,
            eye_map=emap["photoreceptor_to_ommatidium"],
            lamina=emap["lamina_to_ommatidia"] if args.eye_encoder == "lamina" else None,
            lamina_rest_hz=args.lamina_rest,
            lamina_gain=args.lamina_gain,
        )
        views = dict(np.load(args.eye_view))
    for antenna in args.vision_from or args.wind_from or args.view_from or args.antennae:
        for seed in args.seeds:
            brain.reset(seed=seed)
            if balance is not None:
                brain.scale_all_weights(balance, label="bilateral type balance")
            brain.scale_connections(ipsi_pairs, args.ipsi_boost, label="ORN ipsi boost")
            brain.scale_all_weights(factors, label=f"antennal lobe {args.variant}, ORN x{args.k:g}")
            if keep is not None:
                brain.scale_all_weights(keep, label="one-sided connections removed")
            if relay_pairs:
                brain.scale_connections(
                    relay_pairs, args.relay_scale, label="relay M_l2PNl20 -> SIP022"
                )
            if args.clamp_receptors:
                brain.clamp_inputs(clamped, label="receptor spikes set by the stimulus")
            if args.dn_drive > 0:
                brain.set_drive_weight(STEERING, args.dn_drive_mv, label="DN background drive")
            t0 = time.perf_counter()
            other = "right" if antenna == "left" else "left"
            if args.wind_from:  # "antenna" is the side the wind comes from
                stimulus = dict.fromkeys(receptors["left"] + receptors["right"], args.rate)
                stimulus.update(dict.fromkeys(jo["C", antenna] + jo["E", other], args.wind_rate))
            elif args.view_from:  # "antenna" is the food's side in the view, or "none"
                stimulus = dict.fromkeys(receptors["left"] + receptors["right"], args.rate)
                if antenna != "none":
                    stimulus.update(eye_senses.encode(views[antenna], eating=False))
            elif args.vision_from:  # "antenna" is the brighter eye, or "none"
                stimulus = dict.fromkeys(receptors["left"] + receptors["right"], args.rate)
                for eye in ("left", "right"):
                    for band, ids in enumerate(eyes["eye_ids"][eye]):
                        light = args.eye_light[band]
                        if eye == antenna and band > 0:
                            light = min(1.0, light + args.eye_delta)
                        stimulus.update(dict.fromkeys(ids, args.vision_rate * light))
                stimulus.update(
                    dict.fromkeys(eyes["ocellar_ids"], args.vision_rate * args.eye_light[0])
                )
            else:
                stimulus = dict.fromkeys(receptors[other], args.rate * args.other_fraction)
                stimulus.update(dict.fromkeys(receptors[antenna], args.rate))
            if args.dn_drive > 0:
                stimulus.update(dict.fromkeys(STEERING, args.dn_drive))
            if args.window:
                n_win = round(args.duration / args.window)
                c = np.zeros(len(all_ids), dtype=np.int64)
                per = np.zeros((n_win, len(WINDOW_READOUTS)), dtype=np.int32)
                for w in range(n_win):
                    brain.step(args.window, stimulus)
                    c += brain.last_all_counts
                    per[w] = brain.last_all_counts[window_idx]
                windows.append(per)
                c = c.astype(np.int32)
            else:
                brain.step(args.duration, stimulus)
                if args.engine == "fast":
                    c = brain.last_all_counts.astype(np.int32)
                else:
                    c = np.array([brain.last_spike_counts[i] for i in all_ids], dtype=np.int32)
            counts.append(c)
            trials.append({"antenna": antenna, "seed": seed, "wall_s": time.perf_counter() - t0})
            print(json.dumps(trials[-1] | {"total_spikes": int(c.sum())}), flush=True)
    np.savez_compressed(args.output / "counts.npz", counts=np.stack(counts))
    if args.window:
        np.savez_compressed(
            args.output / "windows.npz",
            counts=np.stack(windows),
            readouts=np.array(WINDOW_READOUTS),
            window_s=args.window,
        )
    report = {
        "question": "Where between relay and steering neurons is the odor side lost?",
        "variant": args.variant,
        "k": args.k,
        "feedback_scale": args.feedback_scale,
        "glomeruli": args.glomeruli,
        "receptors_per_antenna": {s: len(v) for s, v in receptors.items()},
        "rate_hz": args.rate,
        "wind_from": args.wind_from,
        "wind_rate_hz": args.wind_rate if args.wind_from else None,
        "vision_from": args.vision_from,
        "eye_light": args.eye_light if args.vision_from else None,
        "eye_delta": args.eye_delta if args.vision_from else None,
        "vision_rate_hz": args.vision_rate if args.vision_from else None,
        "view_from": args.view_from,
        "eye_view": str(args.eye_view) if args.view_from else None,
        "eye_encoder": args.eye_encoder if args.view_from else None,
        "lamina_rest_hz": args.lamina_rest if args.view_from else None,
        "lamina_gain": args.lamina_gain if args.view_from else None,
        "photoreceptors_per_eye_band": {s: [len(b) for b in v] for s, v in eyes["eye_ids"].items()},
        "jo_neurons": {f"{z} {sd}": len(v) for (z, sd), v in jo.items()},
        "other_fraction": args.other_fraction,
        "duration_s": args.duration,
        "ipsi_boost": args.ipsi_boost,
        "dn_drive_hz": args.dn_drive,
        "dn_drive_mv": args.dn_drive_mv,
        "clamp_receptors": args.clamp_receptors,
        "relay_scale": args.relay_scale,
        "drop_one_sided": args.drop_one_sided,
        "balanced": not args.no_balance,
        "removed_rows": variant_report["removed_rows"],
        "bilateral_balance": balance_report,
        "engine": args.engine,
        "window_s": args.window or None,
        "brain": brain.metadata,
        "trials": trials,
    }
    (args.output / "report.json").write_text(
        json.dumps(report, indent=1, default=str), encoding="utf-8", newline="\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
