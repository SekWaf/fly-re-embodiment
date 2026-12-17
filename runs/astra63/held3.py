"""Same thresholds as the failed round, separate development folder."""

from runtime import HERE

# isort: split
import json
import re
import sys

import challenge


def dev(tag):
    if not re.fullmatch("[a-z][a-z0-9_]*", tag):
        raise ValueError("bad tag")
    challenge.FOLDER = HERE / "dev3" / tag
    challenge.PREFIX = "dev3/" + tag
    challenge.held()
    summary(challenge.FOLDER)


def summary(root):
    h = json.loads((root / "held.json").read_text())
    print("retention", h["retained"])
    for donor, r in zip(h["donors"], h["per_parent"], strict=True):
        name = next(root.glob(f"*{donor}.probe.json"))
        d = json.loads(name.read_text())
        d["trials"][::3][:5]
        y = [0.5 * (a + b) for a, b in zip(*[v["hz"]["yaw"] for v in d["summary"][1:3]])]
        print(
            donor,
            "yaw",
            *[round(v, 1) for v in y[:15]],
            "wind",
            r["ok"],
            "pump",
            r["fed"],
            r["pump"],
            flush=True,
        )
    print("not >sd:", [k for k, s in h["wind"].items() if not challenge.positive(s)])


if __name__ == "__main__":
    dev(sys.argv[1])
