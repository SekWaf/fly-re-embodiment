# Native Windows development (neural + physics)

The brain/body simulation runs natively on Windows 11 in PowerShell. No WSL2 is needed.
CAD work keeps its own environment; see [Windows + SOLIDWORKS](WINDOWS_SOLIDWORKS.md).

## Setup

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) 0.11.16 or newer:
   `powershell -ExecutionPolicy Bypass -c "irm https://astral.sh/uv/0.11.16/install.ps1 | iex"`.
   This is a per-user install into `%USERPROFILE%\.local\bin`. To undo it, run `uv self uninstall`.
2. From the repository root:

```powershell
uv sync --frozen
uv run --frozen pytest -q
uv run --frozen ruff check src tests scripts
uv run --frozen fly-reembodiment doctor
```

`uv sync` downloads Python 3.12.13 on first use. The lock already contains Windows wheels for
MuJoCo, Brian2, NumPy, SciPy, pandas and pyarrow, and no C++ compiler is needed: Brian2 uses
its `numpy` code-generation target.
On one machine the very first sync failed with
`Missing expected target directory for Python minor version link`. Rerunning `uv sync --frozen`
fixed it.

Leave `MUJOCO_GL` **unset**. On Windows, MuJoCo renders through WGL with a hidden GLFW
window. Rendering refuses to start if `egl` or `osmesa` is set; those backends are Linux-only.
`--no-video` skips rendering altogether.

## Reproduce

```powershell
$run_dir = "runs/windows-$((Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ'))"
uv run --frozen fly-reembodiment baseline --output "$run_dir/m1"
uv run --frozen python scripts/fetch_connectome.py   # ~104 MB into %USERPROFILE%\.cache\fly-reembodiment
uv run --frozen python scripts/brain_controls.py --output "$run_dir/m2-circuit.json"
uv run --frozen python scripts/brain_controls.py --full-brain --duration 0.1 `
  --seeds 42 --conditions intact --output "$run_dir/m2-fullbrain.json"
uv run --frozen python scripts/check_reference_parity.py --verify-data `
  --dataset "$HOME/.cache/fly-reembodiment/data/flywire-v783" `
  --circuit configs/circuits/grooming_ce_v783.json --output "$run_dir/parity.json"
uv run --frozen fly-reembodiment experiment --input-mode probe --output "$run_dir/m3"
uv run --frozen fly-reembodiment compare --seeds 0 1 2 --output "$run_dir/m4"
```

## Measured on Windows — 2026-11-23

Host: Windows 11 Pro (build 26300), x86-64 laptop, 64 GB RAM, RTX 4070 Laptop + Intel Arc
graphics. Brian2 runs on the CPU. These are single-session timings, not benchmarks.

| Check | Windows result | Reference (macOS, [RESULTS.md](RESULTS.md)) |
|---|---|---|
| Tests | 49 passed, 19 subtests | same |
| M1 displacement / yaw | (17.056, −7.087, −0.054) mm / 0.067 rad | identical |
| M2 circuit aDN1-right, seeds 42/43/44 | 26 / 26 / 28 Hz; every control 0 | identical |
| M2 full brain 0.1 s, seed 42 | aBN1 6, aDN1-R 2, aDN2-R 3 spikes | identical |
| Parity, 15,091,983 rows | 0 mismatches, passed | identical |
| M3 probe | aBN1 33, aDN1-R 12 spikes; 60 ms latency | identical |
| M4 intact aDN1-R, seeds 0/1/2 | 15 / 14 / 13; 60 ms; excursion 0.278–0.330 rad | identical |
| M4 shuffled / silenced / sham | 0 spikes, no selection, all seeds | identical |
| M1 speed with video | 0.074× real time | 0.238× |
| M3 speed with video | 0.159× real time | 0.243× |
| M4 intact speed without video | 0.164–0.179× real time | 0.320–0.333× |
| Full-brain 0.1 s neural run | 0.015× real time; peak RSS 1.55 GB (circuit run) | 0.070× |

The numbers are the same on both machines. Windows runs slower on this host. One possible cause,
not yet checked, is that rendering runs on the integrated GPU; Brian2 CPU throughput also differs.
