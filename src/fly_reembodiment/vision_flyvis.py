"""Sight through FlyVis: a trained optic-lobe model drives the FlyWire neurons it covers.

The spiking whole-brain model alone loses the eye signal two synapses in (real optic-lobe cells
are graded and tonically active, ours are spiking and silent at rest). FlyVis (Lappalainen et
al. 2024, Nature 634:1132) is a trained graded-potential model of the optic lobe: 65 cell types
on a 721-column hexagonal lattice, from photoreceptors to T4/T5. This module connects it:

    FlyGym ommatidia (2 eyes x 721)
      -> FlyVis hexal input (the FlyGym lattice IS FlyVis's lattice, ``ommatidia_uv``)
      -> FlyVis cell activity (separate process, ``flyvis_worker.py`` in ``.venv-flyvis``)
      -> one Poisson rate per FlyWire neuron of a covered cell type (``ColumnMap`` + ``RateMap``)
      -> the spiking connectome carries everything FlyVis does not cover (LC, LPLC, ... giant fiber).

Hand-made parts, all recorded in the Sense's provenance: the linear activity-to-rate map (one gain
per cell type, set by a stated non-behavioural rule, see ``scripts/flyvis_calibrate.py``), the
two anchors of that rule (tonic rate, response ceiling), the column assignment of FlyWire cells
(``scripts/build_flyvis_columns.py``), and the choice of one network of FlyVis's ensemble.
"""

import json
import struct
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .pipeline import Provenance, StepContext

INIT, STEP, RESET, QUIT, OK, ERROR = 1, 2, 3, 4, 0, 255
HEADER = struct.Struct("<II")
EXTENT = 15
REPO = Path(__file__).resolve().parents[2]
WORKER = Path(__file__).with_name("flyvis_worker.py")
CONFIGS = REPO / "configs" / "circuits"
# The checkout itself, then its parents (a git worktree sits inside .claude/worktrees).
FLYVIS_PYTHON_CANDIDATES = tuple(
    root / ".venv-flyvis" / "Scripts" / "python.exe" for root in (REPO, *REPO.parents)
)


def hex_site_xy(u, v):
    """FlyVis's default hex-to-pixel convention (flyvis.utils.hex_utils.hex_to_pixel): x = 1.5 v,
    y = -sqrt(3) (u + v / 2); columns of vertical neighbours, like FlyGym's ommatidia."""
    u, v = np.asarray(u, float), np.asarray(v, float)
    return 1.5 * v, -np.sqrt(3.0) * (u + v / 2.0)


def hex_distance(u1, v1, u2, v2):
    du, dv = np.asarray(u1) - np.asarray(u2), np.asarray(v1) - np.asarray(v2)
    return np.maximum.reduce([np.abs(du), np.abs(dv), np.abs(du + dv)])


def ommatidia_uv(id_map: np.ndarray) -> np.ndarray:
    """FlyVis hex coordinates (u, v), shape (721, 2), of each FlyGym ommatidium (id - 1).

    FlyGym's ommatidia sit on a regular hexagonal lattice of vertical neighbours (the image
    plane of each eye); the centroid of each ommatidium's pixels is rounded onto FlyVis's lattice
    around the ommatidium nearest the middle. Raises if the result is not exactly the 721-site
    extent-15 lattice (so a different eye model cannot be used silently)."""
    count = int(id_map.max())
    rows, cols = np.nonzero(id_map)
    ids = id_map[rows, cols] - 1
    n = np.bincount(ids, minlength=count)
    row = np.bincount(ids, weights=rows, minlength=count) / n
    col = np.bincount(ids, weights=cols, minlength=count) / n
    x, y = col - col.mean(), -(row - row.mean())
    centre = int(np.argmin(x**2 + y**2))
    x, y = x - x[centre], y - y[centre]
    # nearest-neighbour distance = sqrt(3) hex sizes
    d = np.sqrt((x[:, None] - x[None, :]) ** 2 + (y[:, None] - y[None, :]) ** 2)
    np.fill_diagonal(d, np.inf)
    size = float(np.median(d.min(1))) / np.sqrt(3.0)
    u = -x / size / 3.0 - y / size / np.sqrt(3.0)
    v = 2.0 / 3.0 * x / size
    uv = np.c_[np.round(u), np.round(v)].astype(int)
    if np.abs(u - uv[:, 0]).max() > 0.2 or np.abs(v - uv[:, 1]).max() > 0.2:
        raise ValueError("ommatidia are not on a regular hexagonal lattice")
    extent = np.maximum.reduce([abs(uv[:, 0]), abs(uv[:, 1]), abs(uv.sum(1))])
    if len(set(map(tuple, uv.tolist()))) != count or count != 721 or extent.max() != EXTENT:
        raise ValueError("ommatidia do not form FlyVis's 721-site extent-15 lattice")
    return uv


def input_permutation(input_u, input_v, omm_uv: np.ndarray) -> np.ndarray:
    """``perm[j]`` = ommatidium sitting at FlyVis input hexal j (so frame = brightness[perm])."""
    where = {(int(u), int(v)): k for k, (u, v) in enumerate(omm_uv.tolist())}
    return np.array([where[(int(u), int(v))] for u, v in zip(input_u, input_v, strict=True)])


def find_flyvis_python() -> Path:
    for candidate in FLYVIS_PYTHON_CANDIDATES:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        "no FlyVis environment (.venv-flyvis); see docs/tracks/vision.md for the install steps"
    )


class FlyVisClient:
    """Starts ``flyvis_worker.py`` as a hidden child process and exchanges frames over pipes."""

    def __init__(
        self,
        python=None,
        root_dir=None,
        model="flow/0000/000",
        dt=0.01,
        log=None,
        fake=False,
        threads=2,
    ):
        self.python = Path(python) if python else find_flyvis_python()
        config = {"model": model, "dt": dt, "threads": threads}
        self.fake = fake
        if root_dir is not None:
            config["root_dir"] = str(root_dir)
        self.config = config
        self.log = log
        self.proc = None
        self.table = None

    def start(self):
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        stderr = open(self.log, "ab") if self.log else subprocess.DEVNULL  # noqa: SIM115
        self.proc = subprocess.Popen(
            [str(self.python), "-I", str(WORKER), *(["--fake"] if self.fake else [])],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=stderr,
            creationflags=flags,
        )
        reply = self._call(INIT, json.dumps(self.config).encode())
        self.table = json.loads(reply.decode())
        return self.table

    def _call(self, kind, payload=b""):
        if self.proc is None or self.proc.poll() is not None:
            raise RuntimeError("FlyVis worker is not running")
        self.proc.stdin.write(HEADER.pack(kind, len(payload)) + payload)
        self.proc.stdin.flush()
        head = self.proc.stdout.read(HEADER.size)
        if len(head) < HEADER.size:
            raise RuntimeError("FlyVis worker closed its pipe")
        reply_kind, size = HEADER.unpack(head)
        data = self.proc.stdout.read(size) if size else b""
        if reply_kind == ERROR:
            raise RuntimeError(f"FlyVis worker: {data.decode(errors='replace')}")
        return data

    def step(self, frames: np.ndarray) -> np.ndarray:
        """Hold ``frames`` (2 eyes, hexals; luminance 0..1, grey 0.5) for one coupling window."""
        data = self._call(STEP, np.ascontiguousarray(frames, dtype=np.float32).tobytes())
        return np.frombuffer(data, dtype=np.float32).reshape(2, -1)

    def reset(self):
        self._call(RESET)

    def close(self):
        if self.proc is not None and self.proc.poll() is None:
            try:
                self._call(QUIT)
            except RuntimeError:
                pass
            self.proc.stdin.close()
            self.proc.stdout.close()
            self.proc.wait(timeout=10)
        self.proc = None

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *exc):
        self.close()


@dataclass
class ColumnMap:
    """FlyWire neuron -> (eye, FlyVis cell type, column u, v), from build_flyvis_columns.py."""

    cells: dict  # type -> {"ids": [...], "eye": [0/1], "u": [...], "v": [...]}
    meta: dict = field(default_factory=dict)

    @classmethod
    def load(cls, path=CONFIGS / "flyvis_columns_v783.json"):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(data["cells"], {k: v for k, v in data.items() if k != "cells"})

    def resolve(self, table: dict, types=None):
        """Index arrays into the worker's node table: (ids, eye, node, type_index, type_names)."""
        lookup = {
            (t, u, v): i
            for i, (t, u, v) in enumerate(zip(table["types"], table["u"], table["v"], strict=True))
        }
        ids, eye, node, tix, names = [], [], [], [], []
        for t, c in self.cells.items():
            if types is not None and t not in types:
                continue
            names.append(t)
            for nid, e, u, v in zip(c["ids"], c["eye"], c["u"], c["v"], strict=True):
                ids.append(nid)
                eye.append(e)
                node.append(lookup[(t, u, v)])
                tix.append(len(names) - 1)
        return ids, np.array(eye), np.array(node), np.array(tix), names


@dataclass
class RateMap:
    """Per-cell-type linear map from FlyVis activity to a Poisson rate (hand-made, one gain per
    type): rate = clip(tonic + gain * (activity - rest), 0, ceiling)."""

    tonic_hz: float
    ceiling_hz: float
    rest: dict
    gain: dict
    meta: dict = field(default_factory=dict)

    @classmethod
    def load(cls, path=CONFIGS / "flyvis_gains_v783.json"):
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(
            d["tonic_hz"],
            d["ceiling_hz"],
            {t: v["rest"] for t, v in d["types"].items()},
            {t: v["gain_hz_per_unit"] for t, v in d["types"].items()},
            {k: v for k, v in d.items() if k != "types"},
        )

    def apply(
        self, activity: np.ndarray, type_names: list, tix: np.ndarray, rest_node=None
    ) -> np.ndarray:
        # rest_node: each column's own grey-screen activity (edge columns differ from the type
        # mean); without it, the type mean is used (registered run 1)
        rest = np.array([self.rest[t] for t in type_names])[tix] if rest_node is None else rest_node
        gain = np.array([self.gain[t] for t in type_names])[tix]
        return np.clip(self.tonic_hz + gain * (activity - rest), 0.0, self.ceiling_hz)


class FlyVisSense:
    """Eye -> FlyVis -> Poisson rates of the FlyWire neurons of FlyVis's cell types.

    ``engine`` has ``step((2, hexals) frames) -> (2, nodes) activity``, ``reset()`` and ``table``
    (a FlyVisClient, or any fake with the same three members). ``omm_uv`` is ``ommatidia_uv``.
    ``types`` limits which cell types are driven (default: every mapped type). ``drive`` can
    exclude neuron IDs, for example to silence the relay neurons in a control."""

    name = "vision_flyvis"

    def __init__(
        self,
        engine,
        columns: ColumnMap,
        rates: RateMap,
        omm_uv,
        types=None,
        exclude=(),
        per_node_rest=False,
    ):
        self.engine = engine
        table = engine.table
        self.perm = input_permutation(table["input_u"], table["input_v"], omm_uv)
        ids, eye, node, tix, names = columns.resolve(table, None if types is None else set(types))
        keep = np.array([i not in set(exclude) for i in ids], dtype=bool)
        self.ids = [i for i, k in zip(ids, keep, strict=True) if k]
        self.eye, self.node, self.tix = eye[keep], node[keep], tix[keep]
        self.names = names
        self.rate_map = rates
        self.rest_node = (
            np.asarray(table["rest"], dtype=float)[self.node]
            if per_node_rest and "rest" in table
            else None
        )
        self.provenance = Provenance(
            "stand-in",
            "FlyVis optic-lobe model (graded cells) stands in for the optic lobe the spiking "
            "model cannot carry; its activity is turned into Poisson rates of the matching "
            f"FlyWire cells ({len(self.names)} cell types, {len(self.ids)} neurons) by a "
            "hand-made linear map with one gain per cell type "
            f"(tonic {rates.tonic_hz:g} Hz, ceiling {rates.ceiling_hz:g} Hz), and cells are "
            "assigned to columns by a position-and-connectivity method",
            "Lappalainen et al. 2024 Nature 634:1132; scripts/build_flyvis_columns.py; "
            "scripts/flyvis_calibrate.py",
        )
        self.gain_provenance = Provenance(
            "hand-made",
            "per-cell-type gain set so the type's 99th-percentile response to FlyVis's standard "
            "flash and moving-edge stimuli spans the tonic-to-ceiling range",
            "scripts/flyvis_calibrate.py",
        )
        self.last = {}

    def frames(self, readouts: np.ndarray) -> np.ndarray:
        brightness = np.clip(np.asarray(readouts, float).max(axis=2), 0.0, 1.0)
        return brightness[:, self.perm].astype(np.float32)

    def rates_from_readouts(self, readouts: np.ndarray) -> dict:
        activity = self.engine.step(self.frames(readouts))
        values = self.rate_map.apply(
            activity[self.eye, self.node], self.names, self.tix, self.rest_node
        )
        self.last = {
            "flyvis_mean_rate_hz": float(values.mean()),
            "flyvis_driven": int((values > 0).sum()),
        }
        return {i: float(r) for i, r in zip(self.ids, values, strict=True) if r > 0}

    def stimulus(self, ctx: StepContext) -> dict[str, float]:
        return self.rates_from_readouts(ctx.body.ommatidia())

    def row(self) -> dict:
        return dict(self.last)

    def reset(self) -> None:
        self.engine.reset()
