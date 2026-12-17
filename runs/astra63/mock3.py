"""Synthetic namespace and resume checks only. No real donor, GPU, held stimulus or walk."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import seal3 as s


def refused(action):
    try:
        action()
    except SystemExit:
        return
    raise AssertionError("stale input accepted")


def main():
    with TemporaryDirectory() as tmp, patch.dict(os.environ):
        root = Path(tmp)
        source = root / "calibration.json"
        source.write_text("{}")
        called = []
        seeds = (501, 502, 503, 504)
        fingerprint = {"mock": "first"}

        def directory():
            return s.BASE / os.environ[s.KEY]

        def job(script, *args):
            folder = directory()
            called.append(script)
            if script == "focus.py":
                (folder / "selected.npy").write_text("fixture")
            elif args == ("_held",):
                a = folder / "assay"
                a.mkdir()
                for d in seeds:
                    (a / f"test{d}.probe.json").write_text("{}")
                (a / "held.json").write_text('{"walk_gate":false}')
            else:
                raise AssertionError((script, args))

        def train(d):
            called.append(d)
            for ext in (".pt", ".retain.json", ".joint.json"):
                (directory() / f"test{d}{ext}").write_text("fixture")

        with patch.multiple(
            s,
            HERE=root,
            BASE=root / "seal3",
            DONORS=seeds,
            inputs=lambda _: fingerprint,
            job=job,
            train=train,
        ):
            s.BASE.mkdir()
            unexpected = s.BASE / "fake.pt"
            unexpected.write_text("fixture")
            refused(lambda: s.run("fit"))
            unexpected.unlink()
            s.run("fit")
            s.run("fit")
            assert called == ["focus.py", *seeds]
            assert len(directory().name) == 32 and directory().parent == s.BASE
            fingerprint["mock"] = "changed"
            refused(lambda: s.run("held"))
            fingerprint["mock"] = "first"
            s.run("held")
            refused(lambda: s.run("held"))
            refused(lambda: s.run("walk"))
            (directory() / "assay" / "held.json").write_text(json.dumps({"walk_gate": True}))
            refused(lambda: s.run("walk"))
            assert called == ["focus.py", *seeds, "seal3.py"]
    print("Synthetic isolated launch, resume, stale source, stale result and gate refusal observed")


if __name__ == "__main__":
    main()
