"""FlyVis side of the vision bridge: runs in ``.venv-flyvis`` (torch + flyvis), never in the main env.

FlyVis (Lappalainen et al. 2024, Nature 634:1132) is a trained model of the fly's optic lobe, from
photoreceptors to T4/T5, on a 721-column hexagonal lattice, with graded (non-spiking) cells. The
main environment cannot import torch, so ``vision_flyvis.FlyVisClient`` starts this file as a
hidden child process and talks to it over pipes:

    parent -> worker: 8-byte header (uint32 kind, uint32 payload bytes) + payload
    worker -> parent: same framing; kind 0 = ok, 255 = error text

Kinds: 1 INIT (JSON) -> JSON with the node table; 2 STEP (float32 (eyes, hexals) luminance in
0..1, grey = 0.5) -> float32 (eyes, nodes) activity; 3 RESET -> empty; 4 QUIT.

Only numpy, torch and flyvis are imported; nothing from the rest of this package, so the file
also runs as a script. The module is importable without torch (heavy imports are inside
``FlyVisEngine``), which lets the protocol be tested with a fake engine.
"""

import json
import os
import struct
import sys
from pathlib import Path

import numpy as np

INIT, STEP, RESET, QUIT, OK, ERROR = 1, 2, 3, 4, 0, 255
HEADER = struct.Struct("<II")
DEFAULT_ROOT = Path("C:/My Projects (AW)/fly-re-embodiment/data/raw/flyvis")
DEFAULT_MODEL = "flow/0000/000"


def _write_h5_closing(path, val):
    """datamate's ``_write_h5`` on Windows deletes an HDF5 file it still holds open
    (WinError 32); this version closes it first. Applied at run time, the package is untouched."""
    import h5py

    val = np.asarray(val)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_dir():
        path.rmdir()
    elif path.exists():
        path.unlink()
    with h5py.File(path, libver="latest", mode="w") as f:
        f["data"] = val
        f.swmr_mode = True


def patch_datamate():
    from datamate import directory, io

    io._write_h5 = _write_h5_closing
    if hasattr(directory, "_write_h5"):
        directory._write_h5 = _write_h5_closing


class FlyVisEngine:
    """One FlyVis network stepped in real time, for a batch of eyes sharing the weights."""

    def __init__(self, root_dir=DEFAULT_ROOT, model=DEFAULT_MODEL, dt=0.01, threads=4):
        os.environ["FLYVIS_ROOT_DIR"] = str(root_dir)
        import torch

        torch.set_num_threads(threads)
        import warnings

        warnings.filterwarnings("ignore")
        patch_datamate()
        import flyvis

        self.torch = torch
        self.dt = float(dt)
        view = flyvis.NetworkView(flyvis.results_dir / model)
        self.net = view.init_network()
        self.net.eval()
        for p in self.net.parameters():
            p.requires_grad_(False)
        conn = self.net.connectome
        self.node_type = np.array(
            [t.decode() if isinstance(t, bytes) else str(t) for t in conn.nodes.type[:]]
        )
        self.node_u = np.asarray(conn.nodes.u[:], dtype=np.int16)
        self.node_v = np.asarray(conn.nodes.v[:], dtype=np.int16)
        raw = conn.input_cell_types[:][0]
        first = raw.decode() if isinstance(raw, bytes) else str(raw)
        sel = np.asarray(self.net.stimulus.layer_index[first])
        self.input_u, self.input_v = self.node_u[sel], self.node_v[sel]
        self.n_nodes = len(self.node_type)
        self._states = {}
        self._rest = {}

    def reset(self, batch=2):
        """Back to the state after one second of grey (computed once, then reused)."""
        if batch not in self._rest:
            with self.torch.no_grad():
                self._rest[batch] = self.net.steady_state(1.0, self.dt, batch)
        self._states[batch] = self._rest[batch]
        return self._states[batch]

    def rest_activity(self):
        """Activity of every node after one second of uniform grey (0.5)."""
        state = self._states[1] if 1 in self._states else self.reset(1)
        return state.nodes.activity[0].cpu().numpy().astype(np.float32)

    def step(self, frames, substeps=2):
        """Advance ``len(frames) * ...``: hold ``frames`` (eyes, hexals) for ``substeps`` steps of
        ``dt`` and return activity (eyes, nodes) after the last."""
        frames = np.asarray(frames, dtype=np.float32)
        batch = frames.shape[0]
        state = self._states[batch] if batch in self._states else self.reset(batch)
        torch = self.torch
        with torch.no_grad():
            movie = torch.from_numpy(frames)[:, None, None, :].expand(batch, substeps, 1, -1)
            self.net.stimulus.zero(batch, substeps)
            self.net.stimulus.add_input(movie.contiguous())
            states = self.net(self.net.stimulus(), self.dt, state, as_states=True)
        self._states[batch] = states[-1]
        return states[-1].nodes.activity.cpu().numpy().astype(np.float32)

    def run_movie(self, movie, batch=1):
        """Whole movie (frames, hexals) for calibration; returns (frames, nodes) activity."""
        torch = self.torch
        movie = np.asarray(movie, dtype=np.float32)
        out = []
        with torch.no_grad():
            state = self.reset(batch)
            for frame in movie:
                self.net.stimulus.zero(batch, 1)
                self.net.stimulus.add_input(
                    torch.from_numpy(frame)[None, None, None, :].expand(batch, 1, 1, -1)
                )
                state = self.net(self.net.stimulus(), self.dt, state, as_states=True)[-1]
                out.append(state.nodes.activity[0].cpu().numpy())
        return np.stack(out).astype(np.float32)


class FakeEngine:
    """Torch-free stand-in for tests: two cell types on the full lattice; "L1" follows the
    luminance minus grey, "Mi1" its negative, with no dynamics."""

    dt = 0.01

    def __init__(self, **_):
        sites = [(u, v) for u in range(-15, 16) for v in range(-15, 16) if abs(u + v) <= 15]
        self.input_u = np.array([u for u, _ in sites], dtype=np.int16)
        self.input_v = np.array([v for _, v in sites], dtype=np.int16)
        self.node_type = np.array(["L1"] * 721 + ["Mi1"] * 721)
        self.node_u = np.concatenate([self.input_u, self.input_u])
        self.node_v = np.concatenate([self.input_v, self.input_v])
        self.n_nodes = 1442
        self.steps = 0

    def reset(self, batch=2):
        self.steps = 0

    def rest_activity(self):
        return np.zeros(self.n_nodes, dtype=np.float32)

    def step(self, frames, substeps=2):
        self.steps += 1
        d = np.asarray(frames, dtype=np.float32) - 0.5
        return np.concatenate([d, -d], axis=1)


def read_message(stream):
    head = stream.read(HEADER.size)
    if len(head) < HEADER.size:
        return None
    kind, size = HEADER.unpack(head)
    payload = stream.read(size) if size else b""
    if len(payload) < size:
        return None
    return kind, payload


def write_message(stream, kind, payload=b""):
    stream.write(HEADER.pack(kind, len(payload)) + payload)
    stream.flush()


def node_table(engine) -> dict:
    return {
        "n_nodes": int(engine.n_nodes),
        "dt": engine.dt,
        "types": engine.node_type.tolist(),
        "u": engine.node_u.tolist(),
        "v": engine.node_v.tolist(),
        "rest": engine.rest_activity().astype(float).round(5).tolist(),
        "input_u": engine.input_u.tolist(),
        "input_v": engine.input_v.tolist(),
    }


def serve(stdin, stdout, make_engine=FlyVisEngine):
    """Message loop; ``make_engine`` lets tests inject a fake network."""
    engine = None
    while True:
        message = read_message(stdin)
        if message is None:
            return 0
        kind, payload = message
        try:
            if kind == INIT:
                config = json.loads(payload.decode()) if payload else {}
                engine = make_engine(**config)
                engine.reset(2)
                write_message(stdout, OK, json.dumps(node_table(engine)).encode())
            elif kind == STEP:
                frames = np.frombuffer(payload, dtype=np.float32).reshape(2, -1)
                activity = engine.step(frames)
                write_message(
                    stdout, OK, np.ascontiguousarray(activity, dtype=np.float32).tobytes()
                )
            elif kind == RESET:
                engine.reset(2)
                write_message(stdout, OK)
            elif kind == QUIT:
                write_message(stdout, OK)
                return 0
            else:
                raise ValueError(f"unknown message kind {kind}")
        except Exception as error:  # noqa: BLE001 - reported to the parent, which raises
            write_message(stdout, ERROR, f"{type(error).__name__}: {error}".encode())


def main() -> int:
    stdin, stdout = sys.stdin.buffer, sys.stdout.buffer
    sys.stdout = sys.stderr  # stray prints must not corrupt the binary channel
    return serve(stdin, stdout, FakeEngine if "--fake" in sys.argv else FlyVisEngine)


if __name__ == "__main__":
    raise SystemExit(main())
