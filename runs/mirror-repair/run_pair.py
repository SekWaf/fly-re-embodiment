"""Matched 3 s near-food development pair on seed 24405: MaleCNS as published vs with the
oral motor mirror repair (malecns_mirror_repair). Config = the 2026-12-04 140 Hz bristle
development run minus the diagnostic_* labels (no code reads them)."""
import json, sys
from pathlib import Path
from fly_reembodiment import foraging
SRC = Path("runs/brain-feeding/native-continuation/live-pump-spike-timing-24405-timed-articulated-inertia-partitioned-bristles-140hz/manifest.json")
arm = sys.argv[1]
config = {k: v for k, v in json.loads(SRC.read_text(encoding="utf-8"))["config"].items() if not k.startswith("diagnostic_")}
config["malecns_mirror_repair"] = arm == "repair"
out = Path("runs/mirror-repair") / f"{arm}-24405"
print(foraging.run_food_seeking(config, out, Path(config["dataset_path"])))
