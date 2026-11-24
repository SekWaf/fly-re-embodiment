"""Write immutable run directories and strict machine-readable evidence."""

import hashlib
import importlib.metadata
import json
import os
import platform
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path


def write_json(path: Path, data: dict):
    payload = json.dumps(data, indent=2, allow_nan=False) + "\n"
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False
        ) as stream:
            temporary = Path(stream.name)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def source_fingerprint(paths, root: Path):
    files = {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(paths)
    }
    digest = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
    return {"tree_sha256": digest, "files_sha256": files}


def environment_metadata():
    versions = {}
    for name in ("fly-reembodiment", "flygym", "mujoco", "brian2", "numpy", "pandas", "pyarrow"):
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    root = Path(__file__).resolve().parents[2]
    lock = root / "uv.lock"
    paths = list(Path(__file__).resolve().parent.rglob("*.py"))
    for directory in ("scripts", "configs"):
        paths.extend(
            p for p in (root / directory).rglob("*") if p.suffix in {".py", ".toml", ".json"}
        )
    return {
        "platform": platform.platform(),
        "sys_platform": sys.platform,
        "mujoco_gl": os.environ.get("MUJOCO_GL"),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "packages": versions,
        "lock_sha256": hashlib.sha256(lock.read_bytes()).hexdigest() if lock.exists() else None,
        "source": source_fingerprint(paths, root),
    }


class RunRecorder:
    def __init__(self, path: Path, config: dict):
        self.path = Path(path)
        self.path.mkdir(parents=True, exist_ok=False)
        self.manifest = {
            "status": "incomplete",
            "created_at_utc": datetime.now(UTC).isoformat(),
            "config": config,
            "environment": environment_metadata(),
        }
        write_json(self.path / "manifest.json", self.manifest)
        self._stream = (self.path / "trace.jsonl").open("w", encoding="utf-8", newline="\n")

    def append(self, row: dict):
        payload = json.dumps(row, allow_nan=False)
        self._stream.write(payload + "\n")
        self._stream.flush()

    def finish(self, metrics: dict, **metadata):
        write_json(self.path / "metrics.json", metrics)
        manifest = dict(self.manifest, **metadata, status="complete", metrics=metrics)
        write_json(self.path / "manifest.json", manifest)
        self.manifest = manifest

    def close(self):
        self._stream.close()


def plot_trace(path: Path, rows: list[dict], title: str):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    t = np.array([r["time_s"] for r in rows])
    input_t = np.array([r["input_time_s"] for r in rows])
    xyz = np.array([r["position_mm"] for r in rows])
    drive = np.array([r["drive"] for r in rows])
    fig, axs = plt.subplots(3, 2, figsize=(11, 9), layout="constrained")
    fig.suptitle(title)
    axs[0, 0].plot(xyz[:, 0], xyz[:, 1])
    axs[0, 0].set(xlabel="x (mm)", ylabel="y (mm)", title="Thorax trajectory", aspect="equal")
    axs[0, 1].plot(t, np.unwrap([r["yaw_rad"] for r in rows]), label="yaw (rad)")
    axs[0, 1].plot(t, [r["upright_cosine"] for r in rows], label="upright cosine")
    axs[0, 1].legend()
    for i, name in enumerate(("left", "right")):
        axs[1, 0].step(input_t, [r["touch"][i] for r in rows], where="post", label=name)
        axs[2, 0].step(input_t, drive[:, i], where="post", label=name)
    if "groom_strength" in rows[0]:
        axs[2, 0].step(
            input_t,
            [r["groom_strength"] for r in rows],
            where="post",
            label="foreleg proxy activation",
        )
    axs[1, 0].set(title="Designed sensory input", ylabel="Normalized event")
    axs[2, 0].set(title="Designed motor command", ylabel="CPG drive")
    axs[1, 0].legend()
    axs[2, 0].legend()
    ids = list(rows[0].get("rates_hz", {}))
    for neuron in ids:
        axs[1, 1].plot(t, [r["rates_hz"][neuron] for r in rows], label=neuron)
    axs[1, 1].set(
        title="Selected neural readouts (window end)" if ids else "Baseline: no neural simulation",
        ylabel="Hz",
    )
    if ids:
        axs[1, 1].legend(fontsize=6)
    axs[2, 1].plot(t, xyz[:, 2])
    axs[2, 1].set(title="Thorax height", ylabel="mm")
    for ax in axs.flat:
        if ax is not axs[0, 0]:
            ax.set_xlabel("Simulation time (s)")
        ax.grid(alpha=0.2)
    fig.savefig(path, dpi=160)
    plt.close(fig)
