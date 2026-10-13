# Ubuntu x86_64 / NVIDIA preparation

Local evidence in this repository was collected on macOS arm64. Ubuntu/CUDA
performance is not yet measured. The lockfile resolves Python 3.12 dependencies
for Linux as well as macOS; CI executes CPU physics without a display.

```bash
# Ubuntu 24.04 or a compatible recent installation
sudo apt-get update
sudo apt-get install -y libegl1 libegl-mesa0 libgl1 libosmesa6 ffmpeg build-essential
uv sync --frozen
export MUJOCO_GL=egl
export MPLBACKEND=Agg
uv run --frozen fly-reembodiment doctor
uv run --frozen pytest -q
uv run --frozen fly-reembodiment baseline --output runs/ubuntu-baseline
```

The CI workflow installs the EGL/GL system libraries explicitly before testing;
Python wheels alone do not supply them. An error such as
`NoneType ... eglQueryString` at MuJoCo import can indicate a missing EGL runtime.

For CPU-only servers where EGL has no suitable driver use `MUJOCO_GL=osmesa`.
Without rendering, `--no-video` avoids creating an OpenGL context.
`uv.lock` is the canonical reproducible dependency lock; do not independently
upgrade MuJoCo beyond FlyGym's `>=3.9,<3.10` range.

## GPU work intentionally separate

The current persistent Brian2 adapter runs on CPU. Do not set its device to
`cuda_standalone` and assume sensory inputs can be replaced during execution.
Eon's PyTorch, Brian2CUDA, NEST GPU and GeNN backends require explicit persistent
state and timing parity validation before substitution. FlyGym's Warp extension
accelerates body physics but is not needed for a single CPU reference fly.

Before an RTX 5090 experiment, record `nvidia-smi`, driver/runtime versions,
framework build and supported compute architectures; run its actual kernel
smoke test. Use a framework release that officially supports that GPU. No CUDA
version, throughput or memory claim has been inferred from the local Mac run.

The first GPU acceptance test is equal-seed chunked versus uninterrupted neural
execution, including delay/refractory boundaries and rate changes. Then compare
neural spike/rate distributions against the pinned Brian2 reference and only
then measure end-to-end closed-loop latency.
