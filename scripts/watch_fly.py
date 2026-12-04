#!/usr/bin/env python3
"""Show the simulated fly in a live 3D window on this computer.

Runs the project's own experiment code with the same settings as
``fly-reembodiment experiment --input-mode probe`` and writes the usual run files
to a new ``runs/watch-...`` folder. The window shows the body while it is being
computed, then replays the finished run smoothly in slow motion, with the touch,
neuron spikes and leg command drawn on top.

    uv run --frozen python scripts/watch_fly.py                  # touch -> brain -> leg
    uv run --frozen python scripts/watch_fly.py --mode silenced  # aBN1 switched off
    uv run --frozen python scripts/watch_fly.py --scene walk     # body only, no brain
    uv run --frozen python scripts/watch_fly.py --scene food     # smell-guided food search
    uv run --frozen python scripts/watch_fly.py --scene food-brain  # the whole brain steers
    uv run --frozen python scripts/watch_fly.py --scene brain-foraging  # verified real15 settings
    uv run --frozen python scripts/watch_fly.py --preview DIR    # no window: write stills
    uv run --frozen python scripts/watch_fly.py --replay runs/watch-...  # reopen, no recompute

Window controls: left-drag rotates, right-drag pans, scroll zooms, Space pauses,
- and = change the replay speed. The probe drawing, text and charts are display
aids only; nothing drawn here feeds back into the simulation.
"""

import argparse
import itertools
import json
import math
import os
import textwrap
import time
import tomllib
from datetime import UTC, datetime
from pathlib import Path

import mujoco
import numpy as np

from fly_reembodiment import camera as cam_math
from fly_reembodiment import cli, experiment, foraging, physics, recording

ROOT = Path(__file__).resolve().parents[1]
PLAIN_BODY = physics.FlyGymBody  # before main() swaps in the recording subclass
CAMERA_SHIFT = (0.27, 0.12)  # food overview offset, in units of the scene's span
CAMERA_ZOOM = 1.75
FRAME_STEPS = 20  # one recorded frame per 2 ms of simulated time (0.1 ms physics step)
SPEEDS = (0.05, 0.1, 0.2, 0.5, 1.0)
EYE_STEP_S = 0.02  # the fly's-eye pictures are redrawn every 20 ms of simulated time
FOLLOW_RAISE_MM = 1.3  # follow view aims this far above the fly (room for the eyes)
LINE_SPACING = 1.15  # MuJoCo overlay text: lines are this many character heights apart
BRAIN_GLOW_S = 0.1  # in the brain picture a neuron stays lit this long after a spike
BRAIN_TABLE = Path.home() / ".cache/fly-reembodiment/data/flywire_annotations.tsv"
PROBE_DIRECTION = np.array([0.3, 0.05, 0.95]) / np.linalg.norm([0.3, 0.05, 0.95])
COLORS = {
    "touch": (1.0, 0.62, 0.12),
    "leg": (0.15, 0.82, 0.74),
    "relay": (0.72, 0.60, 1.0),
    "command": (1.0, 0.42, 0.86),
    "now": (0.80, 0.80, 0.80),
    "left": (1.0, 0.62, 0.12),
    "right": (0.40, 0.72, 1.0),
    "food": (0.98, 0.80, 0.22),
    "path": (0.15, 0.82, 0.74),
}
MODE_NOTES = {
    "connectome": "",
    "silenced": "CONTROL RUN: the aBN1 relay neuron is switched off",
    "shuffled": "CONTROL RUN: the wiring is randomly rewired (same totals)",
    "sham": "CONTROL RUN: the touch signal never reaches the neurons",
    "baseline": "CONTROL RUN: no brain; the touch moves the leg directly",
}
NORMAL = mujoco.mjtFont.mjFONT_NORMAL
OVERLAY_CHARS = 500  # mjr_overlay keeps at most this many characters of each text


def fit_overlay(text: str) -> str:
    """Text MuJoCo will draw in full: past OVERLAY_CHARS it would be cut mid-word, so
    end with a visible '...' instead."""
    if len(text) < OVERLAY_CHARS:
        return text
    return text[: OVERLAY_CHARS - 4] + "..."


def split_overlay(lines: list[str]) -> tuple[list[str], list[str]]:
    """Keep the leading lines that MuJoCo draws in full; the rest move to another box."""
    top, rest = list(lines), []
    while len(top) > 1 and len("\n".join(top)) >= OVERLAY_CHARS:
        rest.insert(0, top.pop())
    return top, rest


GRID = mujoco.mjtGridPos
GLFW_SPACE, GLFW_MINUS, GLFW_EQUAL, GLFW_KP_SUBTRACT, GLFW_KP_ADD = 32, 45, 61, 333, 334
GLFW_C = 67

SESSION = None  # The one Session of this process, used by the hooks below.


class WindowClosed(Exception):
    """The window was closed while the run was still computing."""


class WatchedBody(physics.FlyGymBody):
    """The project's body, unchanged, plus a frame recorder on every physics step."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        SESSION.attach(self)
        # Live fly's-eye panel only when the run itself has the eyes (sight on): adding
        # eye cameras for display alone moved the body by 0.3 um in the first 20 ms
        # (checked 2026-11-27), so the run's body is never changed. Replays add them.
        if SESSION.eye_view and SESSION.scene == "food" and kwargs.get("vision"):
            SESSION.bind_eyes(self, show_food=False)


class WatchedRecorder(recording.RunRecorder):
    """The project's run recorder, also handing each coupling window to the display."""

    def append(self, row: dict):
        super().append(row)
        SESSION.rows.append(row)


class Session:
    """State shared by the simulation hooks, the window and the stills."""

    def __init__(self, scene: str, config: dict, window: bool):
        self.scene = scene
        self.config = config
        self.window = window
        if scene == "food":
            self.mode = "brain" if config.get("steering") == "brain" else "handmade"
        else:
            self.mode = config.get("mode", "baseline")
        self.trail: list[tuple[float, float, float]] = []  # (time, x, y) of the thorax
        self.rows: list[dict] = []
        self.frames: list[tuple[float, np.ndarray]] = []
        self.frame_times = None
        self.model = self.data = self.viewer = None
        self.thorax_id = -1
        self.quat_slices: list[slice] = []
        self.start_xy = None
        self.probe_center = None
        self.dt = float(config["coupling_s"])
        self.duration = float(config.get("duration_s", config.get("max_duration_s")))
        self.speed = {"touch": 0.2, "walk": 0.25, "food": 0.5}[scene]
        self.paused = False
        self.follow = False
        self.phase = "computing"
        self.compute_wall_s = None
        self.figures: dict[str, mujoco.MjvFigure] = {}
        self.eye_view = True  # food scenes: show what the compound eyes see
        self.eye_body = None
        self.eye_cache: dict[int, np.ndarray] = {}
        self.bottom_lines = 2
        self.top_lines = 0
        # Video look: layout "detail" (all text, charts, pictures: for analysis) or the
        # viewer-friendly "minimal" / "brain"; camera None = the classic fixed views, or a
        # camera.CameraStyle (smart chase camera, path computed once per run).
        self.layout = "detail"
        self.camera_style: cam_math.CameraStyle | None = None
        self.cam_path = None
        self.title: str | None = None
        self.cam_times = None
        self._hud_boxes: list[tuple[int, int, int, int]] = []
        # Whole-brain activity: neuron IDs, then per coupling window the indices of the
        # neurons that spiked and how often (fast engine only; read, never changed).
        self.brain_ids: np.ndarray | None = None
        self.brain_dataset: Path | None = None
        self.resume_t: float | None = None  # continuing a saved run from this time
        self.brain_windows: dict[int, tuple[np.ndarray, np.ndarray]] = {}
        if scene == "food":
            self.foods = [tuple(f) for f in config["foods_mm"]]
        if self.mode == "brain":
            circuit = json.loads(Path(config["circuit"]).read_text(encoding="utf-8"))
            self.steer_ids = circuit["steering_ids"]
            self.input_count = {k: len(v) for k, v in circuit["input_ids"].items()}
        if scene == "touch":
            circuit = json.loads(Path(config["circuit"]).read_text(encoding="utf-8"))
            self.input_count = len(circuit["input_ids"])
            self.relay_ids = list(config["silence_ids"])
            self.command_ids = list(config["decoder_ids"])
            if config.get("full_brain"):
                self.brain_label = "Brain: the whole fly brain (FlyWire v783), real wiring"
            else:
                self.brain_label = (
                    f"Brain: real fly wiring, {circuit['neuron_count']} neurons, "
                    f"{circuit['edge_count']:,} connections (FlyWire v783)"
                )
            if self.mode == "baseline":
                self.brain_label = "Brain: none in this control run"

    # -- hooks called from inside the project's own experiment loop ------------------

    def bind(self, body):
        """Use this body's MuJoCo model and data for drawing (no recording)."""
        self.model, self.data = body.sim.mj_model, body.sim.mj_data
        name = f"{body.fly.name}/c_thorax"
        self.thorax_id = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, name)
        if self.thorax_id < 0:
            raise RuntimeError(f"Body {name} not found in the MuJoCo model")
        for j in range(self.model.njnt):
            adr = int(self.model.jnt_qposadr[j])
            kind = int(self.model.jnt_type[j])
            if kind == int(mujoco.mjtJoint.mjJNT_FREE):
                self.quat_slices.append(slice(adr + 3, adr + 7))
            elif kind == int(mujoco.mjtJoint.mjJNT_BALL):
                self.quat_slices.append(slice(adr, adr + 4))
        self.start_xy = self.data.xpos[self.thorax_id, :2].copy()
        # Same point the experiment's AntennaProbe uses: the left antenna at t = 0.
        self.probe_center = np.asarray(body.observe().antenna_left_mm, dtype=float)

    def attach(self, body):
        self.bind(body)
        if self.resume_t is None:
            self.frames.append((0.0, self.data.qpos.copy()))
            self.trail.append((0.0, *self.start_xy))
        if self.window:
            self.open_window()
        original_step = body.sim.step
        timestep = body.timestep
        # A continued run: the saved frames are already here and the body resumes there.
        count = 0 if self.resume_t is None else round(self.resume_t / timestep)

        def recorded_step():
            nonlocal count
            original_step()
            count += 1
            if count % FRAME_STEPS == 0:
                t = count * timestep
                self.frames.append((t, self.data.qpos.copy()))
                self.trail.append((t, *self.data.xpos[self.thorax_id, :2]))
                if self.viewer is not None:
                    if not self.viewer.is_running():
                        raise WindowClosed
                    self.present(t)

        body.sim.step = recorded_step

    def finish_compute(self, output: Path, wall_s: float):
        self.compute_wall_s = wall_s
        self.frame_times = np.array([t for t, _ in self.frames])
        if self.scene == "touch" and self.config.get("full_brain"):
            executed = json.loads((output / "circuit.json").read_text(encoding="utf-8"))
            self.brain_label = (
                f"Brain: the whole fly brain, {executed['executed_neuron_count']:,} neurons, "
                f"{executed['executed_edge_count']:,} connection rows (FlyWire v783)"
            )
        if self.scene == "food":
            self.duration = len(self.rows) * self.dt
        self.phase = "replay"
        np.savez_compressed(
            output / "replay.npz",
            times=self.frame_times,
            qpos=np.array([q for _, q in self.frames]),
            trail=np.array(self.trail),
            scene=self.scene,
            config=json.dumps(self.config),
            compute_wall_s=wall_s,
        )
        self.save_brain(output)

    @classmethod
    def load(cls, folder: Path, window: bool):
        """A finished run from ``replay.npz`` plus its ``trace.jsonl``, ready to show."""
        saved = np.load(folder / "replay.npz")
        session = cls(str(saved["scene"]), json.loads(str(saved["config"])), window=False)
        session.window = window
        session.frames = list(zip(saved["times"], saved["qpos"], strict=True))
        session.trail = [tuple(row) for row in saved["trail"]]
        with (folder / "trace.jsonl").open(encoding="utf-8") as lines:
            session.rows = [json.loads(line) for line in lines]
        session.load_brain(folder)
        return session, float(saved["compute_wall_s"])

    def record_brain(self, brain):
        """After each brain step: keep the spike count of every neuron that fired."""
        counts = getattr(brain, "last_all_counts", None)
        if counts is None:
            return
        if self.brain_ids is None:
            self.brain_ids = np.array([int(x) for x in brain.neuron_ids], dtype=np.int64)
        k = len(self.rows)  # the window being computed; its row is appended after
        idx = np.flatnonzero(counts).astype(np.int32)
        if k in self.brain_windows:  # a second step in the same window: add up
            total = np.zeros(len(counts), dtype=np.int64)
            for i, c in (self.brain_windows[k], (idx, counts[idx])):
                total[i] += c
            idx = np.flatnonzero(total).astype(np.int32)
            counts = total
        self.brain_windows[k] = (idx, counts[idx].astype(np.uint16))

    def preload(self, folder: Path):
        """Continue a saved run: its frames, path and brain record come first."""
        saved = np.load(folder / "replay.npz")
        self.frames = list(zip(saved["times"], saved["qpos"], strict=True))
        self.trail = [tuple(row) for row in saved["trail"]]
        self.load_brain(folder)
        self.resume_t = float(saved["times"][-1])

    def save_brain(self, output: Path):
        if self.brain_ids is None:
            return
        windows = sorted(self.brain_windows)
        sizes = [len(self.brain_windows[k][0]) for k in windows]
        anatomy = {}
        if self.config.get("connectome") == "malecns-v1.0":
            table = self.brain_table()
            anatomy = {name: table[name].to_numpy(dtype=float) for name in ("pos_x", "pos_y")}
            anatomy.update({name: table[name].to_numpy(dtype=str) for name in ("super_class", "cell_class", "side")})
        np.savez_compressed(
            output / "brain_activity.npz",
            neuron_ids=self.brain_ids,
            windows=np.array(windows, dtype=np.int32),
            offsets=np.concatenate([[0], np.cumsum(sizes)]).astype(np.int64),
            index=np.concatenate([self.brain_windows[k][0] for k in windows]),
            counts=np.concatenate([self.brain_windows[k][1] for k in windows]),
            window_s=self.dt,
            **anatomy,
        )

    def load_brain(self, folder: Path):
        path = folder / "brain_activity.npz"
        if not path.exists():
            return
        saved = np.load(path)
        self.brain_ids = saved["neuron_ids"]
        if "pos_x" in saved:
            import pandas as pd

            columns = ("pos_x", "pos_y", "super_class", "cell_class", "side")
            self._brain_table = pd.DataFrame({name: saved[name] for name in columns}, index=self.brain_ids)
        offsets, index, counts = saved["offsets"], saved["index"], saved["counts"]
        for j, k in enumerate(saved["windows"]):
            a, b = offsets[j], offsets[j + 1]
            self.brain_windows[int(k)] = (index[a:b], counts[a:b])

    # -- window ------------------------------------------------------------------

    def open_window(self):
        import mujoco.viewer

        self.viewer = mujoco.viewer.launch_passive(
            self.model,
            self.data,
            key_callback=self.on_key,
            show_left_ui=False,
            show_right_ui=False,
        )
        with self.viewer.lock():
            self.setup_camera(self.viewer.cam)
        self.present(0.0)

    def on_key(self, key: int):
        if key == GLFW_SPACE:
            self.paused = not self.paused
        elif key == GLFW_C and self.scene == "food":
            self.follow = not self.follow
            with self.viewer.lock():
                self.setup_camera(self.viewer.cam)
        elif key in (GLFW_MINUS, GLFW_KP_SUBTRACT, GLFW_EQUAL, GLFW_KP_ADD):
            step = 1 if key in (GLFW_EQUAL, GLFW_KP_ADD) else -1
            index = min(range(len(SPEEDS)), key=lambda i: abs(SPEEDS[i] - self.speed))
            self.speed = SPEEDS[max(0, min(len(SPEEDS) - 1, index + step))]

    def setup_camera(self, cam):
        center = self.data.xpos[self.thorax_id].copy()
        if self.scene == "touch":
            cam.type = mujoco.mjtCamera.mjCAMERA_FREE
            # Left-front side view: the touched left antenna and the forelegs' swing.
            cam.lookat[:] = center + np.array([0.35, 0.0, -0.3])
            cam.distance = 5.6
            cam.azimuth = 250.0
            cam.elevation = -12.0
        elif self.scene == "walk":
            cam.type = mujoco.mjtCamera.mjCAMERA_TRACKING
            cam.trackbodyid = self.thorax_id
            cam.lookat[:] = center
            cam.distance = 9.0
            cam.azimuth = 235.0
            cam.elevation = -28.0
        elif getattr(self, "follow", False):
            # Close behind-and-beside view that follows the fly (key C toggles); aim()
            # keeps it on the fly, a little above, every frame.
            cam.type = mujoco.mjtCamera.mjCAMERA_FREE
            cam.lookat[:] = center + (0.0, 0.0, FOLLOW_RAISE_MM)
            cam.distance = 9.0
            cam.azimuth = 215.0
            cam.elevation = -16.0
        else:
            # Overview from the side and above: the start and every food patch in view,
            # and in a replay the whole path too. Screen right is +x, screen up is +y;
            # the view is shifted so the scene sits left of and above the chart panel.
            points = [self.start_xy, *self.foods]  # start, not current position
            if self.phase == "replay":
                points += [xy[1:] for xy in self.trail]
            points = np.array(points, dtype=float)
            low, high = points.min(axis=0), points.max(axis=0)
            span = float(np.max(high - low))
            cam.type = mujoco.mjtCamera.mjCAMERA_FREE
            shift = np.array([CAMERA_SHIFT[0] * span + 2.0, CAMERA_SHIFT[1] * span])
            cam.lookat[:] = [*((low + high) / 2 + shift), 0.0]
            cam.distance = CAMERA_ZOOM * span + 6.0
            cam.azimuth = 90.0
            cam.elevation = -58.0

    def present(self, t: float):
        viewer = self.viewer
        viewport = viewer.viewport
        if viewport is not None and viewport.width > 0 and viewport.height > 0:
            width, height = viewport.width, viewport.height
        else:
            width, height = 1280, 800
        friendly = self.layout != "detail"
        texts, figures = ([], []) if friendly else self.overlay(t, width, height)
        line_px = window_line_px()
        with viewer.lock():
            if self.camera_style is not None:
                self.apply_camera(viewer.cam, t)
            else:
                self.aim(viewer.cam, width, height, line_px)
        pictures, arrows = self.panels(t, viewer.cam, width, height, line_px)
        if friendly:
            pictures = self.hud_pictures(t, width, height) + pictures
        with viewer.lock():
            viewer.user_scn.ngeom = 0
            self.add_geoms(viewer.user_scn, t)
            self.add_arrows(viewer.user_scn, arrows)
        viewer.set_texts(texts)
        viewer.set_figures(figures)
        if pictures:
            viewer.set_images(pictures)
        else:
            viewer.clear_images()
        viewer.sync()

    def replay(self):
        end = float(self.frame_times[-1])
        while self.viewer.is_running():
            clock, last, hold_until = 0.0, time.perf_counter(), None
            while self.viewer.is_running():
                now = time.perf_counter()
                if not self.paused:
                    clock += (now - last) * self.speed
                last = now
                t = min(clock, end)
                self.set_state(t)
                self.present(t)
                if clock >= end:
                    hold_until = hold_until or now + 1.5
                    if now >= hold_until:
                        break
                time.sleep(1 / 60)

    # -- state and drawing, shared by the window and the stills ----------------------

    def set_state(self, t: float):
        times = self.frame_times
        i = int(np.clip(np.searchsorted(times, t, side="right") - 1, 0, len(times) - 1))
        q = self.frames[i][1]
        if i + 1 < len(times):
            a = (t - times[i]) / (times[i + 1] - times[i])
            q = (1 - a) * q + a * self.frames[i + 1][1]
            for s in self.quat_slices:
                q[s] /= np.linalg.norm(q[s])
        lock = self.viewer.lock() if self.viewer is not None else _NoLock()
        with lock:
            self.data.qpos[:] = q
            self.data.qvel[:] = 0
            mujoco.mj_forward(self.model, self.data)

    def row_index(self, t: float) -> int:
        if not self.rows:
            return -1
        return min(int(t / self.dt + 1e-9), len(self.rows) - 1)

    def status(self, t: float) -> str:
        if self.phase == "computing":
            limit = "up to " if self.scene == "food" else ""
            return f"COMPUTING LIVE: {t:.2f} of {limit}{self.duration:.2f} s (slow; smooth replay next)"
        speed = "real speed" if self.speed >= 1 else f"{self.speed:g}x slow motion"
        paused = "    PAUSED" if self.paused else ""
        return f"REPLAY at {speed}, repeating. Computed in {self.compute_wall_s:.0f} s.{paused}"

    def overlay(self, t: float, width: int, height: int):
        k = self.row_index(t)
        row = self.rows[k] if k >= 0 else None
        if self.scene == "touch":
            head = [
                "FLY RE-EMBODIMENT  -  simulated on this PC",
                self.brain_label,
                "Body: NeuroMechFly fly model in MuJoCo physics",
                (
                    f"Test: a probe touches the left antenna from {self.config['onset_s']:.1f} s"
                    f" to {self.config['offset_s']:.1f} s"
                ),
                "Real: wiring and neuron model.  Hand-made: touch-to-spike coding, leg motion.",
            ]
            if MODE_NOTES[self.mode]:
                head.append(MODE_NOTES[self.mode])
            labels, values = self.touch_panel(t, k, row)
            charts = [self.touch_chart(t, k), self.spike_chart(t, k)]  # bottom first
        elif self.scene == "food" and self.wind:
            brain = self.mode == "brain"
            head = [
                "FLY RE-EMBODIMENT  -  simulated on this PC",
                "Smell: wind carries a drifting odor plume from the food (yellow puffs)",
                "Steering: published walking-fly model (Alvarez-Salvado et al. 2018):",
                "    upwind while smelling, searching when the smell is lost",
                (
                    "Brain (138,639 neurons) senses smell, touch and taste;"
                    if brain
                    else "No brain in this run: the model alone steers"
                ),
            ]
            if brain:  # the senses are named above; senses_label() would repeat them
                head.append("    it grooms and eats, but does not steer")
            head.append("Hand-made: odor plume, model-to-legs rule, walking speed")
            labels, values = self.wind_panel(t, k, row)
            charts = [self.distance_chart(t, k), self.wind_chart(t, k)]  # bottom first
        elif self.scene == "food" and self.mode == "brain":
            n = self.input_count["left"] + self.input_count["right"]
            head = [
                "FLY RE-EMBODIMENT  -  simulated on this PC",
                "Steered by the REAL BRAIN: whole fly wiring, 138,639 neurons",
                *(
                    ["Smell: wind carries a drifting odor plume from the food (yellow puffs)"]
                    if self.has_plume
                    else []
                ),
                *textwrap.wrap(self.variant_label(), 58, subsequent_indent="    "),
                self.senses_label(),
                f"Smell -> {n} vinegar-smell neurons -> brain -> steering neurons",
                "Hand-made: smell coding, walking speed, neurons-to-turn rule",
                *(
                    ["Hand-made: a foot on food starts eating (no nerve cord in the data)"]
                    if self.config.get("leg_taste")
                    else []
                ),
            ]
            labels, values = self.brain_food_panel(t, k, row)
            charts = [self.distance_chart(t, k), self.steer_chart(t, k)]  # bottom first
        elif self.scene == "food":
            head = [
                "FLY RE-EMBODIMENT  -  simulated on this PC",
                "Food search: the fly smells the food with its two antennae",
                "Steering: HAND-MADE rule, turn toward the stronger smell. No neurons used.",
                "Body: NeuroMechFly walking with FlyGym's own controller",
            ]
            labels, values = self.food_panel(t, k, row)
            charts = [self.distance_chart(t, k), self.food_drive_chart(t, k)]  # bottom first
        else:
            head = [
                "FLY RE-EMBODIMENT  -  simulated on this PC",
                "Body only, no brain: NeuroMechFly walking with FlyGym's own controller",
                "Steering is scheduled by hand: straight, then one turn each way",
            ]
            drive = row["drive"] if row else (0.0, 0.0)
            walked = float(np.linalg.norm(self.data.xpos[self.thorax_id, :2] - self.start_xy))
            labels = ["Simulated time", "Steering drive L / R", "Distance from start"]
            values = [f"{t:.3f} s", f"{drive[0]:.2f} / {drive[1]:.2f}", f"{walked:.1f} mm"]
            charts = [self.drive_chart(t, k)]
        help_text = (
            "Drag to rotate, right-drag to pan, scroll to zoom\nSpace pauses, - and = change speed"
        )
        # MuJoCo cuts each overlay text at OVERLAY_CHARS characters (measured); if the
        # header would be cut, its last lines and the status line go to the bottom box.
        head, overflow = split_overlay(head)
        if not overflow and len("\n".join([*head, self.status(t)])) < OVERLAY_CHARS:
            head.append(self.status(t))
        else:
            help_text = "\n".join([*overflow, self.status(t), help_text])
        self.bottom_lines = help_text.count("\n") + 1
        self.top_lines = max(len(head), len(labels))  # the taller of the two top boxes
        texts = [
            (NORMAL, GRID.mjGRID_TOPLEFT, fit_overlay("\n".join(head)), ""),
            (
                NORMAL,
                GRID.mjGRID_TOPRIGHT,
                fit_overlay("\n".join(labels)),
                fit_overlay("\n".join(values)),
            ),
            (NORMAL, GRID.mjGRID_BOTTOMLEFT, fit_overlay(help_text), ""),
        ]
        # The bottom chart carries the time axis; the one above it does not need it.
        fig_w = int(min(width * 0.38, 700))
        figures, bottom = [], 0
        for i, fig in enumerate(charts):
            fig_h = int(height * (0.31 if i == 0 else 0.25))
            fig.flg_ticklabel[0] = int(i == 0)
            fig.xlabel = "simulated time (s)" if i == 0 else ""
            figures.append((mujoco.MjrRect(width - fig_w, bottom, fig_w, fig_h), fig))
            bottom += fig_h
        return texts, figures

    def touch_panel(self, t: float, k: int, row: dict | None):
        def spikes(r, ids):
            return sum(r["spike_counts"].get(i, 0) for i in ids) if r else 0

        relay_total = sum(spikes(r, self.relay_ids) for r in self.rows[: k + 1])
        command_total = sum(spikes(r, self.command_ids) for r in self.rows[: k + 1])

        def spike_text(now, total):
            return f"{f'SPIKE x{now}' if now else '-'}        total {total}"

        touch = row["touch"][0] if row else 0.0
        rate = row["stimulus_rate_hz"] if row else 0.0
        leg = row["groom_strength"] if row else 0.0
        labels = [
            "Simulated time",
            "Touch on left antenna",
            f"{self.input_count} touch neurons (JON)",
            "aBN1 relay neuron",
            "aDN1 command neurons",
            "Leg command",
        ]
        values = [
            f"{t:.3f} s",
            f"ON  {touch:.2f}" if touch > 0 else "off",
            f"driven at {rate:.0f} Hz" if rate > 0 else "quiet",
            spike_text(spikes(row, self.relay_ids), relay_total),
            spike_text(spikes(row, self.command_ids), command_total),
            f"MOVE  {leg * 100:.0f}%" if leg > 0 else "hold",
        ]
        if self.mode == "baseline":
            values[2:5] = ["not simulated"] * 3
        return labels, values

    def chart(self, key: str, title: str, y_range, y_format: str, y_ticks: int, lines, t):
        fig = self.figures.get(key)
        if fig is None:
            fig = mujoco.MjvFigure()
            mujoco.mjv_defaultFigure(fig)
            fig.title = title
            fig.flg_legend = 1
            fig.flg_extend = 0
            fig.yformat = y_format
            fig.linewidth = 2.5
            fig.figurergba[:] = (0.06, 0.06, 0.08, 0.82)
            fig.panergba[:] = (0.10, 0.10, 0.13, 0.9)
            self.figures[key] = fig
        # One grid line per tick label, at round values on both axes.
        if self.scene == "food":
            step = 1 if self.duration <= 10 else 2 if self.duration <= 20 else 5
            x_max = float(step * math.ceil(self.duration / step - 1e-9))
            fig.gridsize[:] = (int(x_max / step) + 1, y_ticks)
            fig.xformat = "%.0f"
        else:
            x_max = self.duration
            fig.gridsize[:] = (5, y_ticks)
            fig.xformat = "%.1f"
        fig.range[0] = (0.0, x_max)
        fig.range[1] = y_range
        fig.linepnt[:] = 0
        cap = fig.linedata.shape[1] // 2  # MuJoCo holds at most this many points per line
        for i, (name, rgb, xs, ys) in enumerate([*lines, ("", COLORS["now"], [t, t], y_range)]):
            if len(xs) > cap:  # long runs: thin the drawn line (display only)
                keep = np.linspace(0, len(xs) - 1, cap).round().astype(int)
                xs, ys = np.asarray(xs)[keep], np.asarray(ys)[keep]
            n = len(xs)
            fig.linename[i] = name
            fig.linergb[i] = rgb
            fig.linepnt[i] = n
            fig.linedata[i, 0 : 2 * n : 2] = xs
            fig.linedata[i, 1 : 2 * n : 2] = ys
        return fig

    def steps(self, t: float, k: int, value):
        """Step-line points for windows 0..k, cut at time t."""
        xs, ys = [], []
        for j, r in enumerate(self.rows[: k + 1]):
            y = value(r)
            xs += [j * self.dt, min((j + 1) * self.dt, t)]
            ys += [y, y]
        return xs, ys

    def spike_chart(self, t: float, k: int):
        lines = []
        if self.mode != "baseline":
            for name, color, ids in (
                ("aBN1 relay", "relay", self.relay_ids),
                ("aDN1 command", "command", self.command_ids),
            ):
                xs, ys = self.steps(
                    t, k, lambda r, ids=ids: sum(r["spike_counts"].get(i, 0) for i in ids)
                )
                lines.append((name, COLORS[color], xs, ys))
        return self.chart("spikes", "Neuron spikes per 20 ms", (0.0, 3.0), "%.0f", 4, lines, t)

    def touch_chart(self, t: float, k: int):
        touch = self.steps(t, k, lambda r: r["touch"][0])
        leg = self.steps(t, k, lambda r: r["groom_strength"])
        lines = [("touch", COLORS["touch"], *touch), ("leg command", COLORS["leg"], *leg)]
        title = "Touch in, leg command out (0 to 1)"
        return self.chart("touch", title, (0.0, 1.0), "%.1f", 3, lines, t)

    def drive_chart(self, t: float, k: int):
        lines = [
            (side, COLORS[side], *self.steps(t, k, lambda r, i=i: r["drive"][i]))
            for i, side in enumerate(("left", "right"))
        ]
        title = "Steering drive (hand-scheduled)"
        return self.chart("drive", title, (0.0, 2.0), "%.1f", 5, lines, t)

    def food_drive_chart(self, t: float, k: int):
        lines = [
            (side, COLORS[side], *self.steps(t, k, lambda r, i=i: r["drive"][i]))
            for i, side in enumerate(("left", "right"))
        ]
        title = "Steering drive (negative = steps backward)"
        return self.chart("food_drive", title, (-1.0, 1.0), "%.1f", 5, lines, t)

    def steer_chart(self, t: float, k: int):
        lines = [
            (
                f"{side} DNa01+DNa02",
                COLORS[side],
                *self.steps(
                    t, k, lambda r, ids=self.steer_ids[side]: sum(r["spike_counts"][i] for i in ids)
                ),
            )
            for side in ("left", "right")
        ]
        title = "Steering neurons: spikes per 20 ms"
        return self.chart("steer", title, (0.0, 4.0), "%.0f", 5, lines, t)

    def senses_label(self) -> str:
        senses = self.config.get("senses", ["smell"])
        names = {"smell": "smell", "vision": "sight", "taste": "taste"}
        dust = bool(self.config.get("dust_times_s"))
        return (
            "Senses into the brain: "
            + ", ".join(names[s] for s in senses)
            + (", touch (dust on antennae)" if dust else "")
            + (", wind" if self.config.get("wind_sense_hz") else "")
            + ("  (touch: not connected)" if len(senses) > 1 and not dust else "")
        )

    def variant_label(self) -> str:
        parts = []
        if self.config.get("brain_balance"):
            parts.append("left/right balanced")
        boost = float(self.config.get("ipsi_boost", 1.0))
        if boost != 1.0:
            parts.append(f"same-side smell x{boost:g}")
        lobe = self.config.get("antennal_lobe", "source")
        if lobe != "source":
            parts.append(f"antennal lobe {lobe}")
        factor = float(self.config.get("receptor_factor", 1.0))
        if factor != 1.0:
            parts.append(f"receptor output x{factor:g}")
        feedback = float(self.config.get("al_feedback_scale", 1.0))
        if feedback != 1.0:
            parts.append(f"lobe feedback x{feedback:g}")
        if "vinegar6" in str(self.config.get("circuit", "")):
            parts.append("six vinegar channels")
        if "odor_cloud_radius_mm" in self.config:
            parts.append(f"smell cloud {self.config['odor_cloud_radius_mm']:g} mm")
        scale = float(self.config.get("steer_scale_hz", 50.0))
        if scale != 50.0:
            parts.append(f"turn gain x{50.0 / scale:.2g}")
        tau = float(self.config.get("steer_tau_s", 0.1))
        if tau != 0.1:
            parts.append(f"turn smoothing {tau:g} s")
        if self.config.get("drop_one_sided"):
            parts.append("one-sided connections removed")
        if self.config.get("swap_antennae"):
            parts.append("CONTROL: antennae swapped (smell side reversed)")
        relay = float(self.config.get("relay_junction_scale", 1.0))
        if relay != 1.0:
            parts.append(f"DIAGNOSTIC: smell relay into side junction x{relay:g}")
        if self.config.get("steer_lean"):
            parts.append(f"left lean {self.config['steer_lean']:g} removed")
        return "Brain variant: " + (", ".join(parts) if parts else "original wiring, unchanged")

    def brain_food_panel(self, t: float, k: int, row: dict | None):
        found = {i: s for i, s in self.found_times().items() if s <= t}
        labels = [
            "Simulated time",
            "Food found",
            "Distance to food",
            "Smell neurons L / R",
            "Steering neurons L / R",
            "Turning",
        ]
        senses = self.config.get("senses", ["smell"])
        if "vision" in senses:
            labels.append("Eye floor light L / R")
        if "taste" in senses:
            labels.append("Taste: feeding MN9")
        dusty = bool(self.config.get("dust_times_s"))
        if dusty:
            labels.append("Dust on antennae / grooming")
        if self.config.get("leg_taste"):
            labels.append("Feet on food (leg taste)")
        if row is None:
            return labels, [f"{t:.2f} s", f"0 of {len(self.foods)}"] + ["-"] * (len(labels) - 2)
        totals = [
            sum(r["spike_counts"][i] for r in self.rows[: k + 1] for i in self.steer_ids[side])
            for side in ("left", "right")
        ]
        left_drive, right_drive = row["drive"]
        if abs(left_drive - right_drive) < 0.05:
            turning = "straight"
        else:
            side = "LEFT" if left_drive < right_drive else "RIGHT"
            turning = f"{side}  (drive {left_drive:.2f} / {right_drive:.2f})"
        rate = row["stimulus_rate_hz"]
        values = [
            f"{t:.2f} s",
            f"{len(found)} of {len(self.foods)}",
            "EATING" if row["eating"] else f"{row['distance_to_food_mm']:.1f} mm",
            f"{rate[0]:.1f} / {rate[1]:.1f} Hz",
            f"{totals[0]} / {totals[1]} spikes so far",
            turning,
        ]
        if "vision" in senses:
            light = row["eye_light"]  # per eye: sky, middle, floor band (0..1)
            values.append(f"{light[0][-1]:.2f} / {light[1][-1]:.2f}")
        if "taste" in senses:
            fed = sum(r["feeding_spikes"] for r in self.rows[: k + 1])
            values.append(f"{'TASTING' if row['taste_on'] else 'off'}, {fed} spikes")
        if dusty:
            groom = "GROOMING" if row.get("behavior") == "groom" else "walking"
            values.append(f"{row.get('dust', 0.0):.0%}  /  {groom}")
        if self.config.get("leg_taste"):
            feet = row.get("feet_on_food", [])
            values.append(" ".join(f.upper() for f in feet) + "  TASTING" if feet else "-")
        return labels, values

    @property
    def wind(self) -> bool:
        return self.config.get("navigation") == "wind"

    @property
    def has_plume(self) -> bool:
        return self.config.get("navigation") in ("wind", "plume")

    def wind_panel(self, t: float, k: int, row: dict | None):
        found = {i: s for i, s in self.found_times().items() if s <= t}
        labels = ["Simulated time", "Food found", "Distance to food", "Smell at antennae"]
        labels += ["Model: smelling / lost", "Walking speed", "Turning"]
        brain = self.mode == "brain"
        senses = self.config.get("senses", ["smell"])
        if brain:
            labels.append("Smell neurons L / R")
        if brain and "taste" in senses:
            labels.append("Taste: feeding MN9")
        dusty = brain and bool(self.config.get("dust_times_s"))
        if dusty:
            labels.append("Dust on antennae / grooming")
        if row is None:
            return labels, [f"{t:.2f} s", f"0 of {len(self.foods)}"] + ["-"] * (len(labels) - 2)
        left_drive, right_drive = row["drive"]
        if row["eating"] or row.get("behavior") == "groom":
            turning = "-"
        elif abs(left_drive - right_drive) < 0.05:
            turning = "straight"
        else:
            turning = "LEFT" if left_drive < right_drive else "RIGHT"
        odor = sum(row["odor"]) / 2
        values = [
            f"{t:.2f} s",
            f"{len(found)} of {len(self.foods)}",
            "EATING" if row["eating"] else f"{row['distance_to_food_mm']:.1f} mm",
            f"{odor:.3f}" if odor >= 0.001 else "none",
            f"{row.get('model_on', 0.0):.2f} / {row.get('model_off', 0.0):.2f}",
            f"{row.get('model_speed_mm_s', 0.0):.1f} mm/s (model)",
            turning,
        ]
        if brain:
            rate = row["stimulus_rate_hz"]
            values.append(f"{rate[0]:.0f} / {rate[1]:.0f} Hz")
        if brain and "taste" in senses:
            fed = sum(r.get("feeding_spikes", 0) for r in self.rows[: k + 1])
            values.append(f"{'TASTING' if row.get('taste_on') else 'off'}, {fed} spikes")
        if dusty:
            groom = "GROOMING" if row.get("behavior") == "groom" else "walking"
            values.append(f"{row.get('dust', 0.0):.0%}  /  {groom}")
        return labels, values

    def wind_chart(self, t: float, k: int):
        lines = [
            ("smelling (ON)", COLORS["food"], *self.steps(t, k, lambda r: r.get("model_on", 0))),
            ("lost (OFF)", COLORS["right"], *self.steps(t, k, lambda r: r.get("model_off", 0))),
        ]
        return self.chart("wind", "Walking model: smell responses", (0.0, 1.0), "%.1f", 3, lines, t)

    def distance_chart(self, t: float, k: int):
        xs, ys = self.steps(t, k, lambda r: r["distance_to_food_mm"])
        lines = [("distance", COLORS["food"], xs, ys)]
        # Room for the farthest point of the whole run (so far, while computing).
        farthest = max((r["distance_to_food_mm"] for r in self.rows), default=0.0)
        top = 20.0 * max(1, math.ceil(farthest / 20.0))
        return self.chart("distance", "Distance to food (mm)", (0.0, top), "%.0f", 5, lines, t)

    def found_times(self) -> dict[int, float]:
        """Sensing time at which each food patch was reached (first eating window)."""
        found = {}
        for r in self.rows:
            if r["eating"] and r["food_index"] not in found:
                found[r["food_index"]] = r["input_time_s"]
        return found

    def food_panel(self, t: float, k: int, row: dict | None):
        finite = row is not None and "food_remaining_fraction" in row
        found = {} if finite else {i: s for i, s in self.found_times().items() if s <= t}
        count = row["food_patches_finished"] if finite else len(found)
        done = count == len(self.foods) and (
            finite
            or (
                not self.config.get("keep_last_patch")
                and t >= max(found.values()) + self.config["eat_s"]
            )
        )
        labels = [
            "Simulated time",
            "Servings finished" if finite else "Food found",
            "Distance to food",
            "Smell stronger on",
            "Steering drive L / R",
        ]
        if row is None:
            return labels, [f"{t:.2f} s", f"0 of {len(self.foods)}", "-", "-", "-"]
        contrast = row["odor_contrast"]
        side = "left" if contrast > 0 else "right"
        values = [
            f"{t:.2f} s",
            f"{count} of {len(self.foods)}" + ("  - ALL EATEN" if done else ""),
            "EATING" if row["eating"] else f"{row['distance_to_food_mm']:.1f} mm",
            "-" if row["eating"] else f"{side} by {abs(contrast) * 100:.1f}%",
            f"{row['drive'][0]:.2f} / {row['drive'][1]:.2f}",
        ]
        return labels, values

    # -- the fly's-eye pictures and the live brain picture ---------------------------

    def eye_marks(self) -> list[tuple[float, float, float]]:
        """Food marks for the eyes, as the run itself adds them when sight is on."""
        radius = float(self.config.get("food_radius_mm", foraging.FoodPatch.radius_mm))
        return [(x, y, radius) for x, y in self.foods]

    def bind_eyes(self, body, show_food: bool):
        """Draw the fly's-eye pictures from ``body``'s compound eyes (FlyGym: 721 lenses
        per eye). ``show_food``: this code shows the current food to the eyes, as the
        run does when sight is on."""
        import flygym

        id_map = np.load(
            Path(flygym.__file__).parent.parent
            / "flygym/assets/model/neuromechfly/vision/ommatidia_id_map.npy"
        )
        self.eye_ids = id_map.astype(int) - 1  # lens index of each pixel, -1 outside
        self.eye_cam_ids = np.asarray(body.sim._intern_eye_camera_ids_by_fly[body.fly.name])
        self.eye_body, self.eye_show_food = body, show_food
        self.eye_cache = {}

    def eye_lenses(self, t: float) -> np.ndarray:
        """Brightness of every lens (2 eyes x 721) at time t: the same readout the
        brain gets when sight is on."""
        key = int(t / EYE_STEP_S + 1e-9)
        if key not in self.eye_cache:
            k = self.row_index(t)
            lock = self.viewer.lock() if self.viewer is not None else _NoLock()
            with lock:
                if self.eye_show_food and k >= 0:
                    row = self.rows[k]
                    self.eye_body.show_food(
                        row["food_index"] if row.get("food_remaining_fraction", 1.0) > 0 else None
                    )
                try:
                    readout = self.eye_body.ommatidia()
                finally:
                    if self.eye_show_food:
                        self.eye_body.show_food(None)
            # Each lens is one type; the other type's channel reads 0.
            self.eye_cache[key] = np.asarray(readout).max(axis=2)
        return self.eye_cache[key]

    def eye_slot(self, width: int, height: int, line_px: float) -> dict:
        """The eye panel's fixed place: just under the top text, centred, sized to leave
        the fly room below it. Text lines are ``line_px`` apart."""
        font_px = max(11, round(height * 0.017))
        pad, line = font_px // 2 + 2, font_px + 4
        fixed = 2 * pad + 5 * line  # title, names, front marks, two note lines
        if self.friendly:
            top_text, bottom_text = round(0.025 * height), 0
        else:
            top_text = round(self.top_lines * line_px) + 12
            bottom_text = round(self.bottom_lines * line_px) + 12
        room = height - top_text - bottom_text - fixed - round(0.20 * height)
        max_eye_height = 0.12 if self.friendly else 0.16
        eye_h = int(np.clip(room, 0.10 * height, max_eye_height * height))
        eye_w = round(eye_h * 450 / 512)  # FlyGym's eye picture is 512 x 450
        gap = round(font_px * 1.5)
        font, bold = self.fonts(font_px)
        texts = [
            bold.getlength("WHAT EACH EYE SEES"),
            font.getlength("Replay view. Vision was disabled."),
            2 * bold.getlength("RIGHT EYE") + gap,
            2 * eye_w + gap,
        ]
        w, h = round(max(texts)) + 2 * pad, fixed + eye_h
        column = (w - 2 * pad - gap) / 2  # each eye's picture is centred in its half
        left = int(np.clip(width / 2 - w / 2, 8, width - w - 8))
        bottom = height - top_text - h
        return {
            "rect": (left, bottom, w, h),
            "eye": (eye_w, eye_h),
            "font_px": font_px,
            "pad": pad,
            "line": line,
            "gap": gap,
            "column": column,
        }

    def aim(self, cam, width: int = 1280, height: int = 800, line_px: float = 32.0):
        """Follow view: keep the camera on the fly. With the eye pictures shown, the fly's
        head sits a little below their panel (whatever the window size or zoom), so the
        panel never covers the fly; otherwise the camera aims a little above the fly."""
        if not (self.scene == "food" and getattr(self, "follow", False)):
            return
        if self.eye_body is None or getattr(self, "clean", False):
            cam.lookat[:] = self.data.xpos[self.thorax_id] + (0.0, 0.0, FOLLOW_RAISE_MM)
            return
        head_pos = self.data.cam_xpos[self.eye_cam_ids].mean(axis=0)
        cam.lookat[:] = head_pos
        _, forward, up, _ = (np.zeros(3) for _ in range(4))
        mujoco.mjv_cameraFrame(np.zeros(3), forward, up, np.zeros(3), self.data, cam)
        bottom = self.eye_slot(width, height, line_px)["rect"][1]
        head_y = bottom - 0.09 * height  # pixels from the bottom: arrow room below the panel
        ndc = 2 * head_y / height - 1
        tan_v = math.tan(math.radians(self.model.vis.global_.fovy) / 2)
        cam.lookat[:] = head_pos - up * ndc * cam.distance * tan_v

    def panels(self, t: float, cam, width: int, height: int, line_px: float):
        """Pictures drawn over the scene, as [(rect, image)], and the arrows from each eye
        picture to its eye, as [(tail, tip, width_mm, rgb)] in world coordinates.
        ``line_px``: line spacing of the overlay text (top and bottom boxes)."""
        if getattr(self, "clean", False) or self.layout == "minimal":
            return [], []
        pictures, arrows = [], []
        if self.layout == "detail":
            brain = self.brain_picture(t, width, height)
            if brain is not None:
                bottom = round(self.bottom_lines * line_px) + 12
                pictures.append((mujoco.MjrRect(8, bottom, *brain.size), np.asarray(brain)))
        if self.eye_body is not None:
            eyes = self.eye_pictures(t, cam, width, height, line_px)
            if eyes is not None:
                pictures.append(eyes[0])
                arrows = eyes[1]
        return pictures, arrows

    @staticmethod
    def fonts(px: int):
        from PIL import ImageFont

        try:
            return ImageFont.truetype("arial.ttf", px), ImageFont.truetype("arialbd.ttf", px)
        except OSError:
            font = ImageFont.load_default(px)
            return font, font

    def eye_pictures(self, t: float, cam, width: int, height: int, line_px: float):
        """Both eyes' lens pictures in one panel under the top text, each with an arrow
        down to its own eye. The pictures are ordered as the eyes appear on screen, so
        the arrows never cross."""
        head, forward, up, right = (np.zeros(3) for _ in range(4))
        mujoco.mjv_cameraFrame(head, forward, up, right, self.data, cam)
        tan_v = math.tan(math.radians(self.model.vis.global_.fovy) / 2)
        tan_h = tan_v * width / height

        def to_screen(p):  # pixels from the bottom left, and depth along the view
            v = np.asarray(p) - head
            z = float(v @ forward)
            sx = (v @ right / z / tan_h + 1) * width / 2
            return sx, (v @ up / z / tan_v + 1) * height / 2, z

        def to_world(px, py, z):
            x = (2 * px / width - 1) * tan_h * z
            y = (2 * py / height - 1) * tan_v * z
            return head + forward * z + right * x + up * y

        screen = [to_screen(p) for p in self.data.cam_xpos[self.eye_cam_ids]]  # left, right
        if min(z for _, _, z in screen) <= 0.5:
            return None  # an eye is behind or right at the camera
        slot = self.eye_slot(width, height, line_px)
        left, bottom, w, h = slot["rect"]
        panel, tails = self.eye_panel(t, slot, screen)
        arrows = []
        for tail_x, e in tails:
            ex, ey, ez = screen[e]
            z = ez - 0.4  # just in front of the eye, so the head does not hide the arrow
            px_mm = 2 * tan_v * z / height  # one pixel at that depth, in mm
            tail = to_world(left + tail_x, bottom, z)
            tip = to_world(ex, ey, z)
            length = float(np.linalg.norm(tip - tail))
            if length > 12 * px_mm:
                tip = tip + (tail - tip) * (6 * px_mm / length)  # stop just short of the eye
                arrows.append((tail, tip, 2.6 * px_mm, COLORS[("left", "right")[e]]))
        return (mujoco.MjrRect(left, bottom, w, h), np.asarray(panel)), arrows

    def eye_panel(self, t: float, slot: dict, screen):
        """Draw the labeled lenses and return the source of each arrow in panel pixels."""
        from PIL import Image, ImageDraw

        _, _, w, h = slot["rect"]
        eye_w, eye_h = slot["eye"]
        pad, line, gap = slot["pad"], slot["line"], slot["gap"]
        font, bold = self.fonts(slot["font_px"])
        lenses = self.eye_lenses(t)
        background = (22, 24, 30)
        panel = Image.new("RGB", (w, h), background)
        draw = ImageDraw.Draw(panel)
        draw.text((pad, pad), "WHAT EACH EYE SEES", font=bold, fill=(255, 255, 255))
        order = [0, 1] if screen[0][0] <= screen[1][0] else [1, 0]
        inside = self.eye_ids >= 0
        colors = (COLORS["left"], COLORS["right"])
        # Each eye's picture has the fly's front at its inner edge (checked with a food
        # mark ahead-left / ahead-right: runs/sight-lamina/views.npz).
        names, fronts = ("LEFT EYE", "RIGHT EYE"), ("front >", "< front")
        tails = []
        column = slot["column"]
        for slot_i, e in enumerate(order):
            x = round(pad + slot_i * (column + gap) + (column - eye_w) / 2)
            color = tuple(round(255 * c) for c in colors[e])
            draw.text((x, pad + line), names[e], font=bold, fill=color)
            top = pad + 2 * line
            gray = lenses[e][np.maximum(self.eye_ids, 0)]
            rgb = np.where(inside[..., None], (gray[..., None] * 255).clip(0, 255), background)
            eye = Image.fromarray(rgb.astype(np.uint8)).resize((eye_w, eye_h), Image.BOX)
            panel.paste(eye, (x, top))
            draw.rectangle((x - 2, top - 2, x + eye_w + 1, top + eye_h + 1), outline=color, width=2)
            label = fronts[e]
            lx = x + eye_w - draw.textlength(label, font=font) if e == 0 else x
            draw.text((lx, top + eye_h + 3), label, font=font, fill=(170, 170, 170))
            tails.append((x + eye_w / 2, e))
        sight = "vision" in self.config.get("senses", ["smell"])
        notes = (
            "721 lenses per eye.",
            "Sight on: this goes to the brain." if sight else "Replay view. Vision was disabled.",
        )
        for i, note in enumerate(notes):
            draw.text((pad, h - pad - (2 - i) * line + 3), note, font=font, fill=(255, 196, 110))
        return panel, tails

    def replay_eye_overlay(self, t: float, scene, width: int, height: int, line_px: float):
        """Project the eye anchors with the camera that renders the replay frame."""
        cam = mujoco.mjv_averageCamera(*scene.camera)
        right = np.cross(cam.forward, cam.up)
        offset = self.data.cam_xpos[self.eye_cam_ids] - cam.pos
        depth = offset @ cam.forward
        if np.any(depth <= cam.frustum_near):
            return None
        vertical_span = cam.frustum_top - cam.frustum_bottom
        scale = 1 if cam.orthographic else cam.frustum_near / depth
        x = ((offset @ right) * scale - cam.frustum_center) * height / vertical_span + width / 2
        y = height * (cam.frustum_top - (offset @ cam.up) * scale) / vertical_span
        screen = list(zip(x, y, depth, strict=True))
        slot = self.eye_slot(width, height, line_px)
        left, bottom, _, h = slot["rect"]
        panel, tails = self.eye_panel(t, slot, screen)
        return panel, (left, height - bottom - h), [
            ((left + tail_x, height - bottom), (x[e], y[e]), COLORS[("left", "right")[e]])
            for tail_x, e in tails
        ]

    def add_arrows(self, scn, arrows):
        for tail, tip, width_mm, rgb in arrows:
            if scn.ngeom >= scn.maxgeom:
                return
            geom = scn.geoms[scn.ngeom]
            mujoco.mjv_initGeom(
                geom,
                mujoco.mjtGeom.mjGEOM_ARROW,
                np.zeros(3),
                np.zeros(3),
                np.eye(3).ravel(),
                np.array([*rgb, 1.0], dtype=np.float32),
            )
            mujoco.mjv_connector(geom, mujoco.mjtGeom.mjGEOM_ARROW, width_mm, tail, tip)
            geom.emission = 1.0
            scn.ngeom += 1

    def brain_table(self):
        """Load positions and anatomical labels in the recorded connectome's ID space."""
        if getattr(self, "_brain_table", None) is None:
            import pandas as pd

            if self.config.get("connectome") == "malecns-v1.0":
                from fly_reembodiment.brain import malecns

                if self.brain_dataset is None or not (self.brain_dataset / malecns.ANNOTATIONS).is_file():
                    raise ValueError("MaleCNS replay needs its embedded coordinates or the MaleCNS --dataset directory")
                annotations = malecns.annotations(self.brain_dataset).rename(index=int).reindex(self.brain_ids)
                superclass = annotations.superclass.fillna("")
                brain = superclass.str.startswith(("cb_", "ol_")) | superclass.isin(
                    ("descending_neuron", "visual_projection")
                )
                soma = annotations.loc[brain, "somaLocation"].dropna()
                if soma.empty:
                    raise ValueError("No recorded neuron IDs match MaleCNS brain somata")
                coords = np.stack(soma.to_numpy()).astype(float)
                table = pd.DataFrame(index=self.brain_ids)
                # MaleCNS places the left somata at larger x in EM coordinates.
                table["pos_x"] = pd.Series(-coords[:, 0], index=soma.index)
                table["pos_y"] = pd.Series(coords[:, 1], index=soma.index)
                table["super_class"] = superclass.replace({"ol_intrinsic": "optic", "ol_sensory": "optic"})
                table["cell_class"] = annotations["class"].fillna("")
                table["side"] = annotations.somaSide.map(malecns.SIDES).fillna("")
            else:
                columns = ["root_id", "pos_x", "pos_y", "super_class", "cell_class", "side"]
                table = pd.read_csv(BRAIN_TABLE, sep="\t", usecols=columns, dtype=str)
                table = table.drop_duplicates("root_id")
                table["root_id"] = table["root_id"].astype(np.int64)
                table = table.set_index("root_id").reindex(self.brain_ids)
                table[["pos_x", "pos_y"]] = table[["pos_x", "pos_y"]].astype(float)
            self._brain_table = table
        return self._brain_table

    def brain_layout(self, pw: int, ph: int):
        """Project the recorded brain onto the anatomical view from behind."""
        if getattr(self, "_brain_layout", None) and self._brain_layout[0] == (pw, ph):
            return self._brain_layout[1]
        from scipy.ndimage import binary_erosion, binary_fill_holes, gaussian_filter

        table = self.brain_table()
        x, y = table.pos_x.to_numpy(), table.pos_y.to_numpy()
        known = np.isfinite(x) & np.isfinite(y)
        if not known.any():
            raise ValueError("No recorded neuron IDs match the brain coordinates")
        x0, x1 = np.percentile(x[known], [0.05, 99.95])
        y0, y1 = np.percentile(y[known], [0.05, 99.95])
        col = np.clip((np.nan_to_num(x) - x0) / (x1 - x0 or 1.0) * (pw - 1), 0, pw - 1).astype(int)
        row = np.clip((np.nan_to_num(y) - y0) / (y1 - y0 or 1.0) * (ph - 1), 0, ph - 1).astype(int)

        def density(mask):
            d = np.zeros((ph, pw))
            np.add.at(d, (row[mask & known], col[mask & known]), 1.0)
            return d

        everything = density(np.ones(len(table), bool))
        base = np.log1p(everything) / np.log1p(everything.max())
        sigma = max(1.0, pw / 180)

        def outline(mask, level):
            d = gaussian_filter(density(mask), sigma)
            inside = binary_fill_holes(d > level * d.max())
            return inside & ~binary_erosion(inside, iterations=1)

        sc, cc, side = table.super_class, table.cell_class, table.side
        regions = [
            ("optic lobe", ((sc == "optic") & (side == "left")).to_numpy(), (110, 150, 220)),
            ("optic lobe", ((sc == "optic") & (side == "right")).to_numpy(), (110, 150, 220)),
            ("smell", cc.isin(["olfactory", "ALPN", "ALLN"]).to_numpy(), (120, 200, 150)),
            ("taste", (cc == "gustatory").to_numpy(), (220, 150, 120)),
            ("memory", (cc == "Kenyon_Cell").to_numpy(), (200, 150, 220)),
        ]
        lines, labels = [], []
        for name, mask, color in regions:
            if not (mask & known).any():
                continue
            lines.append((outline(mask, 0.06), color))
            labels.append(
                (name, float(np.median(col[mask & known])), float(np.median(row[mask & known])))
            )
        brain_edge = outline(np.ones(len(table), bool), 0.01)
        layout = {
            "col": col,
            "row": row,
            "known": known,
            "base": base,
            "edge": brain_edge,
            "lines": lines,
            "regions": labels,
        }
        self._brain_layout = ((pw, ph), layout)
        return layout

    def brain_picture(self, t: float, width: int, height: int):
        """The whole brain as dots, with region outlines, each neuron lit for a moment
        when it fires: the spikes of the last BRAIN_GLOW_S, from the run's own record."""
        if self.brain_ids is None or not self.brain_windows:
            return None
        from PIL import Image, ImageDraw

        pw = round(width * 0.30)
        ph = round(pw / 2.05)
        layout = self.brain_layout(pw, ph)
        brain, firing_now = self.brain_raster(t, pw, ph, layout)
        font_px = max(10, round(height * 0.016))
        font, bold = self.fonts(font_px)
        pad, line = font_px // 2 + 2, font_px + 4
        panel = Image.new("RGB", (pw + 2 * pad, ph + 2 * line + 2 * pad + 2), (22, 24, 30))
        draw = ImageDraw.Draw(panel)
        if self.config.get("connectome") == "malecns-v1.0":
            heading = f"MALE CNS, LIVE: {np.count_nonzero(layout['known']):,} mapped brain somata"
        else:
            heading = f"WHOLE BRAIN, LIVE: {len(self.brain_ids):,} neurons, seen from behind"
        draw.text(
            (pad, pad),
            heading,
            font=bold,
            fill=(255, 255, 255),
        )
        top = pad + line
        panel.paste(brain, (pad, top))
        colors = {
            name: color for (name, _, _), (_, color) in zip(layout["regions"], layout["lines"])
        }
        for name, cx, cy in layout["regions"]:
            tw = draw.textlength(name, font=font)
            tx, ty = pad + cx - tw / 2, top + cy - font_px / 2
            draw.text((tx + 1, ty + 1), name, font=font, fill=(0, 0, 0))  # readable on yellow
            draw.text((tx, ty), name, font=font, fill=colors[name])
        draw.text((pad, top + 2), "L", font=bold, fill=(200, 200, 200))
        draw.text((pad + pw - font_px, top + 2), "R", font=bold, fill=(200, 200, 200))
        draw.text(
            (pad, top + ph + 3),
            f"Yellow = fired in the last {BRAIN_GLOW_S:g} s.  Firing now: {firing_now:,} neurons",
            font=font,
            fill=(255, 205, 70),
        )
        return panel

    def brain_raster(self, t: float, pw: int, ph: int, layout: dict):
        """The brain dots with outlines and the recently fired neurons lit, as a pw x ph
        picture, and how many neurons fired in the current window."""
        from PIL import Image
        from scipy.ndimage import gaussian_filter

        k = self.row_index(t)
        activity = np.zeros((ph, pw))
        glow = max(1, round(BRAIN_GLOW_S / self.dt))
        firing_now = 0
        for age in range(glow):
            window = self.brain_windows.get(k - age)
            if window is None:
                continue
            idx, counts = window
            keep = layout["known"][idx]
            if age == 0:
                firing_now = (
                    np.count_nonzero(keep) if self.config.get("connectome") == "malecns-v1.0" else len(idx)
                )
            idx, counts = idx[keep], counts[keep]
            weight = math.exp(-age / glow * 2.0)
            np.add.at(activity, (layout["row"][idx], layout["col"][idx]), counts * weight)
        lit = 1 - np.exp(-gaussian_filter(activity, 0.7) * 2.5)
        rgb = layout["base"][..., None] * np.array([95, 108, 140])  # every neuron, dim
        rgb[layout["edge"]] = (150, 150, 165)
        for mask, color in layout["lines"]:
            rgb[mask] = color
        hot = np.array([255, 205, 70])
        rgb = rgb * (1 - lit[..., None]) + hot * lit[..., None]
        return Image.fromarray(rgb.clip(0, 255).astype(np.uint8)), firing_now

    # -- the viewer-friendly look: smart camera and a few big readable cards -------------

    def ensure_camera_path(self):
        """The smart camera for every sampling window of the run, computed once."""
        if self.cam_path is not None:
            return
        rows = self.rows
        times = np.arange(len(rows)) * self.dt
        fly = np.array([r["position_mm"][:2] for r in rows], dtype=float)
        food = np.array([r["food_mm"][:2] for r in rows], dtype=float)
        busy = np.array([bool(r["eating"]) or r.get("behavior") == "groom" for r in rows])
        settled = cam_math.settle_flags(busy, self.dt)
        fovy = float(self.model.vis.global_.fovy)
        self.cam_times = times
        self.cam_path = cam_math.camera_path(
            times, fly, food, settled, self.camera_style, fovy_deg=fovy
        )

    def apply_camera(self, cam, t: float):
        self.ensure_camera_path()
        lookat, distance, azimuth, elevation = cam_math.sample_path(
            self.cam_path, self.cam_times, t
        )
        cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        cam.lookat[:] = lookat
        cam.distance = distance
        cam.azimuth = azimuth
        cam.elevation = elevation

    def what_now(self, t: float, k: int) -> tuple[str, str, tuple[int, int, int]]:
        """(headline, detail line, colour) for the viewer: what the fly is doing now."""
        row = self.rows[k] if k >= 0 else None
        total = len(self.foods)
        if row is None:
            return "STARTING", f"{total} food patches", (200, 200, 200)
        remaining = row.get("food_remaining_fraction")
        if remaining is not None:
            if row["food_patches_finished"] == total:
                return "SUGAR FINISHED", "0% of the serving left", (120, 220, 140)
            if row["eating"]:
                return "EATING", f"{remaining:.0%} of this serving left", (120, 220, 140)
        found = self.found_times() if remaining is None else {}
        done = (
            not self.config.get("keep_last_patch")
            and len(found) == total
            and t >= max(found.values()) + self.config["eat_s"]
        )
        number = f"food {row['food_index'] + 1} of {total}"
        if done:
            return "ALL FOOD EATEN", f"{total} of {total} found", (120, 220, 140)
        if row["eating"]:
            return "EATING", number, (120, 220, 140)
        if row.get("behavior") == "groom":
            return "GROOMING", "cleaning dust off the antennae", (150, 190, 255)
        if row.get("leg_brake"):  # foot-on-sugar stop (feeding.LegSugarBrake)
            return "STOPPED: FOOT ON SUGAR", f"{number}  -  mouth not on it", (255, 170, 90)
        return (
            "SEEKING FOOD",
            f"{number}  -  {row['distance_to_food_mm']:.0f} mm away",
            (
                255,
                205,
                70,
            ),
        )

    def hud_layer(self, t: float, width: int, height: int):
        """The viewer's overlay as a transparent full-size picture: a title and what the
        fly is doing (top left), the time (top right), and, in the "brain" layout,
        the recorded whole-brain picture (bottom right)."""
        from PIL import Image, ImageDraw

        layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(layer)
        self._hud_boxes = []
        margin = round(0.025 * height)
        pad = round(0.018 * height)
        panel = (14, 16, 22, 185)

        def card(left, top, w, h):
            draw.rounded_rectangle((left, top, left + w, top + h), round(0.012 * height), panel)
            self._hud_boxes.append((left, top, left + w, top + h))

        k = self.row_index(t)
        headline, detail, color = self.what_now(t, k)
        small, mid, big = (round(height * f) for f in (0.032, 0.036, 0.062))
        _, f_small_bold = self.fonts(small)
        f_mid, _ = self.fonts(mid)
        _, f_big = self.fonts(big)
        brain = self.mode == "brain"
        title = self.title or (
            "Simulated fly searching for food" + (", steered by its brain" if brain else "")
        )
        title_font, headline_font, detail_font = f_small_bold, f_big, f_mid
        if self.layout == "brain" and self.eye_body is not None:
            eye_left = self.eye_slot(width, height, 0)["rect"][0]
            text_room = eye_left - 2 * margin - 2 * pad

            def fit(text, font, available, bold):
                length = font.getlength(text)
                if length <= available or available <= 0:
                    return font
                return self.fonts(max(1, int(font.size * available / length)))[bold]

            title_font = fit(title, title_font, text_room, 1)
            headline_font = fit(headline, headline_font, text_room - big, 1)
            detail_font = fit(detail, detail_font, text_room, 0)
        w = round(
            max(
                title_font.getlength(title),
                headline_font.getlength(headline) + big,
                detail_font.getlength(detail),
            )
            + 2 * pad
        )
        h = 2 * pad + small + big + mid + 2 * round(0.012 * height) + round(0.014 * height)
        card(margin, margin, w, h)
        y = margin + pad
        draw.text((margin + pad, y), title, font=title_font, fill=(200, 205, 215))
        y += small + round(0.012 * height)
        dot = round(big * 0.42)
        draw.ellipse(
            (margin + pad, y + big * 0.30, margin + pad + dot, y + big * 0.30 + dot), fill=color
        )
        draw.text((margin + pad + dot + big * 0.3, y), headline, font=headline_font, fill=color)
        y += big + round(0.012 * height)
        draw.text((margin + pad, y), detail, font=detail_font, fill=(240, 240, 245))
        y += mid + round(0.014 * height)
        bar_w, bar_h = w - 2 * pad, max(4, round(0.008 * height))
        draw.rounded_rectangle(
            (margin + pad, y, margin + pad + bar_w, y + bar_h), bar_h // 2, (60, 64, 76, 255)
        )
        row = self.rows[k] if k >= 0 else None
        if row is not None:
            if "food_remaining_fraction" in row:
                near = row["food_remaining_fraction"]
            else:
                same = [r for r in self.rows if r["food_index"] == row["food_index"]]
                start = max(r["distance_to_food_mm"] for r in same[:25])
                near = (
                    1.0
                    if row["eating"]
                    else float(
                        np.clip(1.0 - row["distance_to_food_mm"] / max(start, 1.0), 0.0, 1.0)
                    )
                )
            if near > 0:
                end = margin + pad + max(bar_h, round(bar_w * near))
                draw.rounded_rectangle((margin + pad, y, end, y + bar_h), bar_h // 2, color)
        # Time, top right.
        label = f"{t:4.1f} s"
        total = f"/ {self.frame_times[-1]:.0f} s"
        tw = f_big.getlength(label) + f_mid.getlength(" " + total)
        cw, ch = round(tw + 2 * pad), big + 2 * pad
        left = width - margin - cw
        card(left, margin, cw, ch)
        draw.text((left + pad, margin + pad), label, font=f_big, fill=(255, 255, 255))
        draw.text(
            (left + pad + f_big.getlength(label), margin + pad + big - mid * 1.05),
            " " + total,
            font=f_mid,
            fill=(170, 175, 190),
        )
        brain_picture = self.brain_picture(t, width, height) if self.layout == "brain" else None
        if brain_picture is not None:
            w, h = brain_picture.size
            left, top = width - margin - w, height - margin - h
            self._hud_boxes.append((left, top, left + w, top + h))
            layer.paste(brain_picture, (left, top))
        return layer

    def compose_hud(self, frame: np.ndarray, t: float, eye_overlay=None) -> np.ndarray:
        """``frame`` (height x width x 3, top row first) with the viewer overlay blended on."""
        from PIL import Image, ImageDraw

        height, width = frame.shape[:2]
        base = Image.fromarray(frame).convert("RGBA")
        if eye_overlay is not None:
            picture, position, arrows = eye_overlay
            draw = ImageDraw.Draw(base)
            for source, target, color in arrows:
                tail, tip = np.asarray(source), np.asarray(target)
                length = np.linalg.norm(tip - tail)
                if length <= 16:
                    continue
                along = (tip - tail) / length
                side = np.array([-along[1], along[0]])
                tip -= 5 * along
                neck = tip - 9 * along
                rgb = tuple(round(channel * 255) for channel in color)
                draw.line([tuple(tail), tuple(neck)], fill=rgb, width=2)
                draw.polygon([tuple(tip), tuple(neck + 4 * side), tuple(neck - 4 * side)], fill=rgb)
            base.paste(picture, position)
        base.alpha_composite(self.hud_layer(t, width, height))
        return np.asarray(base.convert("RGB"))

    def hud_pictures(self, t: float, width: int, height: int):
        """The overlay as opaque [(rect, image)] for the live window (no blending there)."""
        from PIL import Image

        layer = self.hud_layer(t, width, height)
        backdrop = Image.new("RGBA", layer.size, (14, 16, 22, 255))
        pictures = []
        for left, top, right, bottom in self._hud_boxes:
            tile = Image.alpha_composite(
                backdrop.crop((left, top, right, bottom)), layer.crop((left, top, right, bottom))
            )
            rect = mujoco.MjrRect(left, height - bottom, right - left, bottom - top)
            pictures.append((rect, np.asarray(tile.convert("RGB"))))
        return pictures

    def add_geoms(self, scn, t: float):
        """Draw the touch probe, or the food, its smell and the path walked so far."""
        if self.scene == "food":
            self.add_food_geoms(scn, t)
            return
        if self.scene != "touch" or scn.ngeom + 2 > scn.maxgeom:
            return
        if not self.config["onset_s"] <= t < self.config["offset_s"]:
            return
        tip = self.probe_center + PROBE_DIRECTION * 0.07
        base = tip + PROBE_DIRECTION * 0.75
        rod = scn.geoms[scn.ngeom]
        mujoco.mjv_initGeom(
            rod,
            mujoco.mjtGeom.mjGEOM_CAPSULE,
            np.zeros(3),
            np.zeros(3),
            np.eye(3).ravel(),
            np.array([0.62, 0.62, 0.68, 1.0], dtype=np.float32),
        )
        mujoco.mjv_connector(rod, mujoco.mjtGeom.mjGEOM_CAPSULE, 0.022, base, tip)
        scn.ngeom += 1
        ball = scn.geoms[scn.ngeom]
        mujoco.mjv_initGeom(
            ball,
            mujoco.mjtGeom.mjGEOM_SPHERE,
            np.array([0.06, 0.0, 0.0]),
            tip,
            np.eye(3).ravel(),
            np.array([*COLORS["touch"], 1.0], dtype=np.float32),
        )
        ball.emission = 0.7
        scn.ngeom += 1

    def add_food_geoms(self, scn, t: float):
        k = self.row_index(t)
        if k < 0:
            return
        row = self.rows[k]
        remaining = row.get("food_remaining_fraction")
        eye = np.eye(3).ravel()

        def add(kind, size, pos, rgba, emission=0.0):
            if scn.ngeom >= scn.maxgeom:
                return None
            geom = scn.geoms[scn.ngeom]
            size, pos = np.asarray(size, float), np.asarray(pos, float)
            mujoco.mjv_initGeom(geom, kind, size, pos, eye, np.asarray(rgba, np.float32))
            geom.emission = emission
            scn.ngeom += 1
            return geom

        # The path walked so far, as a line on the ground (thorax every 10 ms).
        points = (
            []
            if getattr(self, "clean", False)
            else [(x, y) for when, x, y in self.trail[::5] if when <= t]
        )
        points.append(tuple(self.data.xpos[self.thorax_id, :2]))
        capsule = mujoco.mjtGeom.mjGEOM_CAPSULE
        trail_width = 0.035 if remaining is not None else 0.07
        trail_opacity = 0.45 if remaining is not None else 0.9
        for a, b in itertools.pairwise(points):
            if math.dist(a, b) < 1e-6:
                continue
            geom = add(capsule, (0, 0, 0), (0, 0, 0), (*COLORS["path"], trail_opacity))
            if geom is not None:
                mujoco.mjv_connector(geom, capsule, trail_width, [*a, 0.03], [*b, 0.03])
        # Dust on the antennae: white specks around the head, as many as the dust level.
        dust = row.get("dust", 0.0)
        if dust > 0:
            head = self.data.xpos[self.thorax_id] + 0.0
            yaw = math.atan2(*self.data.xmat[self.thorax_id].reshape(3, 3)[[1, 0], 0])
            forward = np.array([math.cos(yaw), math.sin(yaw), 0.0])
            centre = head + 1.1 * forward + np.array([0.0, 0.0, 0.35])
            rng = np.random.default_rng(7)
            for _ in range(round(14 * dust)):
                offset = rng.normal(0.0, 0.28, 3) * (1.0, 1.0, 0.5)
                add(mujoco.mjtGeom.mjGEOM_SPHERE, (0.028, 0, 0), centre + offset, (1, 1, 1, 0.95))
        # Finite servings use the simulation's recorded balance.
        index = row["food_index"]
        scale = 1.0 if remaining is None else remaining
        if remaining is None and not (
            self.config.get("keep_last_patch") and index == len(self.foods) - 1
        ):
            found = self.found_times()
            if index in found and t >= found[index]:
                scale = 1.0 - (t - found[index]) / self.config["eat_s"]
                if scale <= 0:
                    return
        x, y = self.foods[index]
        cloud = self.config.get("odor_cloud_radius_mm")
        if self.has_plume:
            # Wind arrow on the ground beside the food, pointing where the wind blows.
            to = row.get("wind_to_rad", 0.0)
            down = np.array([math.cos(to), math.sin(to), 0.0])
            side = np.array([-down[1], down[0], 0.0])
            # Overview only: in the close follow view the arrow shows as a stray wedge.
            tail = np.array([x, y, 0.06]) + side * 4.0 + down * 1.0
            arrow = None
            if not getattr(self, "follow", False) and self.camera_style is None:
                color = (0.85, 0.9, 1.0, 0.45)
                arrow = add(mujoco.mjtGeom.mjGEOM_ARROW, (0, 0, 0), (0, 0, 0), color)
            if arrow is not None:
                head = tail + down * 3.5
                mujoco.mjv_connector(arrow, mujoco.mjtGeom.mjGEOM_ARROW, 0.12, tail, head)
            # The odor puffs the antennae sample: yellow haze, fainter as they spread.
            # Each puff's opacity is its peak smell (r0^2 / r^2), so overlapping puffs
            # look about as thick as the smell they add up to.
            r0 = 0.4
            for px, py, r2 in row.get("puffs", []):
                radius = math.sqrt(r2)
                alpha = min(0.4, r0 * r0 / r2)
                if remaining is not None:
                    alpha *= 0.22  # keep the labellum visible in serving close-ups
                puff = (radius, radius, 0.6 * radius)
                add(mujoco.mjtGeom.mjGEOM_ELLIPSOID, puff, (px, py, 0.6), (*COLORS["food"], alpha))
        elif cloud and scale > 0:
            # The smell cloud the antennae sample, as a yellow haze: nested translucent
            # domes at the radii where the smell falls to 1/3, 1/8 and 1/20 of the
            # centre's (odor_intensity with the run's settings).
            levels = self.cloud_radii(cloud)
            for radius, alpha in zip(levels, (0.07, 0.09, 0.12), strict=True):
                dome = (radius, radius, min(1.6, 0.35 * radius))
                add(mujoco.mjtGeom.mjGEOM_ELLIPSOID, dome, (x, y, 0.0), (*COLORS["food"], alpha))
        elif scale > 0:
            for radius, alpha in ((7.0, 0.06), (4.0, 0.09), (2.0, 0.13)):
                disc = (radius, 0, 0.004)
                add(mujoco.mjtGeom.mjGEOM_CYLINDER, disc, (x, y, 0.01), (*COLORS["food"], alpha))
        radius = self.config.get("food_radius_mm", foraging.FoodPatch.radius_mm)
        if remaining is not None:
            if remaining > 0:
                # The model consumes a thin serving at a fixed contact footprint.
                half = 0.025 * remaining
                add(
                    mujoco.mjtGeom.mjGEOM_CYLINDER,
                    (radius, half, 0),
                    (x, y, half + 0.004),
                    (0.93, 0.65, 0.22, 0.3 + 0.7 * remaining),
                )
            return
        r = radius * max(scale, 0.05)
        if self.config.get("odor_cloud_radius_mm") or self.has_plume:
            # A banana slice, as in Eon Systems' demo: yellow rim, cream flesh, seeds.
            disc = mujoco.mjtGeom.mjGEOM_CYLINDER
            add(disc, (r, 0, 0.12 * r), (x, y, 0.12 * r), (0.93, 0.78, 0.25, 1), 0.1)
            add(disc, (0.88 * r, 0, 0.125 * r), (x, y, 0.125 * r), (0.98, 0.94, 0.72, 1), 0.1)
            for angle in np.linspace(0, 2 * np.pi, 6, endpoint=False):
                seed = (x + 0.3 * r * math.cos(angle), y + 0.3 * r * math.sin(angle), 0.26 * r)
                add(mujoco.mjtGeom.mjGEOM_SPHERE, (0.05 * r, 0, 0), seed, (0.35, 0.25, 0.15, 1))
        else:
            blob = (r, r, 0.55 * r)
            add(mujoco.mjtGeom.mjGEOM_ELLIPSOID, blob, (x, y, 0.3 * r), (*COLORS["food"], 1), 0.25)

    def cloud_radii(self, cloud_radius: float) -> list[float]:
        """Radii (outermost first) where the run's odor falls to 1/20, 1/8 and 1/3 of
        the level at 1 mm from the food centre (factors 20, 8, 3)."""
        food = foraging.FoodPatch(0.0, 0.0)
        args = (self.config["odor_length_mm"], cloud_radius, self.config["odor_cloud_edge_mm"])
        ref = foraging.odor_intensity((1.0, 0.0), food, *args)
        radii = np.linspace(0.0, cloud_radius * 1.5, 1501)
        values = np.array([foraging.odor_intensity((r, 0.0), food, *args) for r in radii])
        return [float(radii[np.argmax(values < ref / f)]) for f in (20, 8, 3)]

    @property
    def friendly(self) -> bool:
        return self.layout != "detail"

    def render_frame(self, renderer, cam, t: float, width: int, height: int) -> np.ndarray:
        """One picture (height x width x 3, top row first) of the state set for time ``t``:
        the detail layout with MuJoCo's text and charts, the friendly layout with the
        overlay blended on, or the bare scene (``self.clean``)."""
        rect = mujoco.MjrRect(0, 0, width, height)
        detail = not self.friendly and not getattr(self, "clean", False)
        texts = figures = pictures = arrows = []
        eye_overlay = None
        line_px = renderer._mjr_context.charHeight * LINE_SPACING
        if detail:
            texts, figures = self.overlay(t, width, height)
        if self.camera_style is not None:
            self.apply_camera(cam, t)
        else:
            self.aim(cam, width, height, line_px)
        renderer.update_scene(self.data, cam)
        # The eye views use their own GL context, before the main renderer takes its context.
        if detail:
            pictures, arrows = self.panels(t, cam, width, height, line_px)
        elif self.layout == "brain" and self.eye_body is not None and not getattr(self, "clean", False):
            eye_overlay = self.replay_eye_overlay(t, renderer.scene, width, height, line_px)
        self.add_geoms(renderer.scene, t)
        self.add_arrows(renderer.scene, arrows)
        ctx = renderer._mjr_context
        renderer._gl_context.make_current()
        mujoco.mjr_render(rect, renderer.scene, ctx)
        if detail:
            for font, grid, left, right in texts:
                mujoco.mjr_overlay(font, grid, rect, left, right, ctx)
            for fig_rect, fig in figures:
                mujoco.mjr_figure(fig_rect, fig, ctx)
        _draw_pictures(pictures, ctx)
        rgb = np.empty((height, width, 3), dtype=np.uint8)
        mujoco.mjr_readPixels(rgb, None, rect, ctx)
        frame = np.flipud(rgb)
        if self.friendly and not getattr(self, "clean", False):
            frame = self.compose_hud(np.ascontiguousarray(frame), t, eye_overlay)
        return frame

    def render_stills(
        self,
        folder: Path,
        width: int | None = None,
        height: int | None = None,
        times=None,
    ) -> list[Path]:
        """Draw what the window shows into PNG files, using the same MuJoCo drawing calls.

        The default size and font match the window on a 2560x1600 screen at 150% scaling
        (detail layout); the friendly layout defaults to 1280 x 720. ``times``: seconds.
        """
        from PIL import Image

        if width is None or height is None:
            width, height = (1280, 720) if self.friendly else (1706, 1066)
        folder.mkdir(parents=True, exist_ok=True)
        if times is None:
            times = {
                "touch": (0.05, 0.13, 0.22, 0.40, 0.70),
                "walk": (0.3, 1.0, 1.7),
                "food": tuple(np.linspace(0.3, self.duration - 0.05, 6).round(2)),
            }[self.scene]
        renderer = mujoco.Renderer(
            self.model, height, width, font_scale=mujoco.mjtFontScale.mjFONTSCALE_200
        )
        cam = mujoco.MjvCamera()
        self.setup_camera(cam)
        cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        camera_name = self.camera_style.name if self.camera_style is not None else "classic"
        tag = f"{self.layout}-{camera_name}" if self.friendly else self.mode
        paths = []
        for t in times:
            self.set_state(t)
            if self.scene == "walk":
                cam.lookat[:] = self.data.xpos[self.thorax_id]  # free camera: re-aim each still
            frame = self.render_frame(renderer, cam, float(t), width, height)
            path = folder / f"{self.scene}-{tag}-{t:.2f}s.png"
            Image.fromarray(frame).save(path)
            paths.append(path)
        renderer.close()
        return paths

    def render_video(
        self,
        path: Path,
        *,
        clean: bool = False,
        width: int | None = None,
        height: int | None = None,
        fps: int = 30,
        start: float = 0.0,
        stop: float | None = None,
    ) -> Path:
        """Write the replay to an MP4 at the session speed, ``fps`` frames per second, with
        the current camera and layout. ``clean`` leaves out the text, charts and cards.
        ``start`` / ``stop``: only this part of the run (the camera path still starts at 0)."""
        import imageio.v2 as imageio

        if width is None or height is None:
            width, height = (1280, 720) if self.friendly else (1280, 800)
        self.clean = clean
        renderer = mujoco.Renderer(
            self.model, height, width, font_scale=mujoco.mjtFontScale.mjFONTSCALE_150
        )
        cam = mujoco.MjvCamera()
        self.setup_camera(cam)
        end = float(self.frame_times[-1]) if stop is None else min(stop, self.frame_times[-1])
        times = np.arange(start, end, self.speed / fps)
        path.parent.mkdir(parents=True, exist_ok=True)
        with imageio.get_writer(path, fps=fps, codec="libx264", quality=8) as writer:
            for t in times:
                self.set_state(float(t))
                writer.append_data(self.render_frame(renderer, cam, float(t), width, height))
        renderer.close()
        return path


def window_line_px() -> float:
    """Line spacing of the MuJoCo window's overlay text, in screen pixels. The viewer
    picks its font size from the screen scaling: 200% at 100% scaling, so 300% on this
    PC's 150% (matches the stills, which were checked against the window)."""
    scale = 1.0
    if os.name == "nt":
        import ctypes

        try:
            scale = ctypes.windll.user32.GetDpiForSystem() / 96
        except (AttributeError, OSError):
            scale = 1.0
    font = int(np.clip(50 * round(scale * 200 / 50), 100, 300))
    char_height = {100: 18, 150: 28, 200: 37, 250: 45, 300: 54}[font]  # measured, MuJoCo 3.9
    return char_height * LINE_SPACING


def _draw_pictures(pictures, ctx):
    """Offscreen renders (video, stills): draw [(rect, image)] into the current frame."""
    for rect, image in pictures:
        pixels = np.ascontiguousarray(np.flipud(image), dtype=np.uint8).ravel()
        mujoco.mjr_drawPixels(pixels, None, rect, ctx)


class _NoLock:
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def main(argv=None) -> int:
    global SESSION
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--scene",
        choices=("touch", "walk", "food", "food-brain", "brain-foraging"),
        default="touch",
    )
    parser.add_argument("--mode", choices=experiment.MODES, default="connectome")
    parser.add_argument("--full-brain", action="store_true", help="All neurons; much slower")
    parser.add_argument("--speed", type=float, help="Replay speed, e.g. 0.2 for 0.2x")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path.home() / ".cache/fly-reembodiment/data/flywire-v783",
    )
    parser.add_argument(
        "--balanced", action="store_true", help="food-brain: left/right-balanced wiring"
    )
    parser.add_argument(
        "--mirror-food", action="store_true", help="food scenes: swap food left/right (control)"
    )
    parser.add_argument("--seed", type=int, help="Override the config's seed (brain and body)")
    parser.add_argument(
        "--eye-map",
        action="store_true",
        help="food-brain sight: drive each photoreceptor from its own ommatidium "
        "(configs/circuits/eye_map_v783.json) instead of three bands per eye",
    )
    parser.add_argument(
        "--engine",
        choices=["brian2", "fast"],
        default="brian2",
        help="food-brain: brian2 (reference) or fast (compiled twin, src/fly_reembodiment/brain/fast.py)",
    )
    parser.add_argument(
        "--orn-spontaneous",
        type=float,
        metavar="HZ",
        help="food-brain: every olfactory receptor neuron fires at this resting rate "
        "(measured mean 8 Hz, runs/al-depression)",
    )
    parser.add_argument(
        "--leg-taste",
        action="store_true",
        help="food-brain: feet on food drive the leg taste neurons (LgAG1-9) and start "
        "eating (stand-in for the nerve cord's leg-taste pathway)",
    )
    parser.add_argument(
        "--eye-lamina",
        action="store_true",
        help="food-brain sight: drive each L1-L3 lamina cell from its own lenses, sign-"
        "corrected (photoreceptors silent; src/fly_reembodiment/senses.py)",
    )
    parser.add_argument(
        "--all-senses", action="store_true", help="food-brain: add sight and taste to smell"
    )
    parser.add_argument(
        "--ipsi-boost", type=float, default=1.0, help="food-brain: same-side ORN factor, e.g. 1.4"
    )
    parser.add_argument(
        "--antennal-lobe",
        choices=("source", "measured", "cut"),
        default="source",
        help="food-brain: antennal-lobe variant (fly_reembodiment.brain.antennal_lobe)",
    )
    parser.add_argument(
        "--receptor-factor", type=float, default=1.0, help="food-brain: ORN output factor"
    )
    parser.add_argument(
        "--al-feedback-scale",
        type=float,
        default=1.0,
        help="food-brain: remaining antennal-lobe excitatory feedback factor (fitted)",
    )
    parser.add_argument(
        "--vinegar6",
        action="store_true",
        help="food-brain: drive all six vinegar glomeruli (olfactory_vinegar6_v783.json)",
    )
    parser.add_argument(
        "--dust",
        type=float,
        nargs="+",
        metavar="TIME_S",
        help="food-brain: dust lands on the antennae at these times; the brain's grooming "
        "circuit (JON-CE -> aDN1) makes the fly stop and groom (like Eon Systems' demo)",
    )
    parser.add_argument(
        "--dust-constant",
        action="store_true",
        help="with --dust: touch neurons fire at the full rate until the dust is gone, "
        "not in proportion to how much is left",
    )
    parser.add_argument(
        "--duration", type=float, help="food scenes: run length in simulated seconds"
    )
    parser.add_argument(
        "--dust-both",
        action="store_true",
        help="with --dust: dust drives JO-C/E of both antennae (dust_jo_ce_both_v783.json), "
        "not the grooming circuit's 69 left-antenna inputs",
    )
    parser.add_argument(
        "--taste", action="store_true", help="food-brain: add taste (sugar, water) to smell"
    )
    parser.add_argument(
        "--steer-scale",
        type=float,
        help="food-brain: decoder scale in Hz (smaller = sharper turns; config default 50)",
    )
    parser.add_argument(
        "--steer-tau",
        type=float,
        help="food-brain: decoder smoothing time in s (longer = steadier turns; default 0.1)",
    )
    parser.add_argument(
        "--steer-lean",
        type=float,
        help="food-brain: subtract this x (left + right) steering rate, the lean measured "
        "with the same smell on both antennae (runs/olf-symmetric)",
    )
    parser.add_argument(
        "--wind",
        action="store_true",
        help="food scenes: wind carries a drifting odor plume from the first food toward the "
        "start, and the fly turns with the published walking-fly model (Alvarez-Salvado et al. "
        "2018); with food-brain the brain still senses, grooms and eats but does not steer",
    )
    parser.add_argument(
        "--wind-drive",
        type=float,
        default=0.43,
        help="with --wind: walking drive at the model's 6 mm/s baseline speed (0.43 ~ 6 mm/s)",
    )
    parser.add_argument(
        "--plume",
        action="store_true",
        help="food scenes: the same wind and drifting plume as --wind, but the usual steering "
        "source steers (with food-brain: the brain); walking drive --wind-drive",
    )
    parser.add_argument(
        "--same-odor-both",
        action="store_true",
        help="with --plume: control, both antennae get the mean of the two (no side information)",
    )
    parser.add_argument(
        "--swap-antennae",
        action="store_true",
        help="with --plume: control, each antenna gets the other's smell (side reversed)",
    )
    parser.add_argument(
        "--dn-drive",
        type=float,
        help="food-brain: hand-set background drive (Hz, 2 mV events) to DNa01/DNa02, a "
        "stand-in for the walking-state input the model lacks",
    )
    parser.add_argument(
        "--wind-sense",
        type=float,
        metavar="HZ",
        help="food-brain with --plume: the antennae feel the wind; Johnston's organ zones C/E "
        "fire up to HZ by the wind's direction relative to the heading (Yorozu et al. 2009)",
    )
    parser.add_argument(
        "--clamp-receptors",
        action="store_true",
        help="food-brain: no brain input onto receptor neurons (their spikes are set by the "
        "stimulus, as receptor spikes start in the sense organ)",
    )
    parser.add_argument(
        "--drop-one-sided",
        action="store_true",
        help="food-brain: remove input groups present on one side of the brain only",
    )
    parser.add_argument(
        "--relay-scale",
        type=float,
        metavar="F",
        help="food-brain diagnostic: multiply the two-antennae smell relay M_l2PNl20 -> SIP022 "
        "connections, where the smell side is diluted, by F",
    )
    parser.add_argument(
        "--encoder-hill",
        type=float,
        metavar="EC50",
        help="food-brain: odor -> receptor rate as rate_max x I / (I + EC50) instead of the "
        "log encoder",
    )
    parser.add_argument(
        "--odor-cloud",
        type=float,
        nargs=2,
        metavar=("RADIUS_MM", "EDGE_MM"),
        help="food scenes: confine each food's smell to a cloud of this radius with a "
        "sharp edge of this width, drawn as a yellow haze (like Eon Systems' demo)",
    )
    parser.add_argument(
        "--replay", type=Path, help="Reopen a finished runs/watch-... folder; no recompute"
    )
    parser.add_argument("--preview", type=Path, help="Write stills here instead of a window")
    parser.add_argument("--video", type=Path, help="with --replay: write an MP4, no window")
    parser.add_argument(
        "--follow", action="store_true", help="food scenes: close camera that follows the fly"
    )
    parser.add_argument("--clean", action="store_true", help="--video without text or charts")
    parser.add_argument(
        "--layout",
        choices=("detail", "minimal", "brain"),
        help="what is drawn over the scene (default: brain for --video of a food run, "
        "else detail): detail = every text, chart and picture (for analysis); minimal = a title, what the fly is doing now, which food, "
        "how far, and the time, in big readable cards; brain = minimal plus a small live "
        "brain picture and labeled compound-eye views above the fly",
    )
    parser.add_argument(
        "--camera",
        choices=("classic", *cam_math.STYLES),
        help="(default: chase-intro for --video of a food run, else classic) classic = the fixed overview / --follow views; chase = smooth chase camera "
        "behind and above the fly looking toward the food; chase-intro = chase after a slow "
        "overhead opening shot; side = lower camera beside the line to the food",
    )
    parser.add_argument(
        "--size", type=int, nargs=2, metavar=("W", "H"), help="--video / --preview picture size"
    )
    parser.add_argument(
        "--fps", type=int, help="--video frames per second (default 60 friendly, 30 detail)"
    )
    parser.add_argument("--title", help="friendly layouts: the title line on the first card")
    parser.add_argument(
        "--clip",
        type=float,
        nargs=2,
        metavar=("FROM_S", "TO_S"),
        help="--video: only this part of the run, in simulated seconds",
    )
    parser.add_argument(
        "--stills-at",
        type=float,
        nargs="+",
        metavar="S",
        help="--preview: draw stills at these simulated times",
    )
    parser.add_argument(
        "--no-eye-view",
        action="store_true",
        help="food scenes: leave out the panel of what the fly's compound eyes see",
    )
    parser.add_argument(
        "--after", action="store_true", help="Compute without a window, then open the replay"
    )
    parser.add_argument(
        "--continue",
        dest="continue_run",
        type=Path,
        help="food scenes: continue this finished runs/watch-... folder from where it "
        "stopped up to --duration, computing only the new seconds (same settings)",
    )
    parser.add_argument(
        "--config-from",
        type=Path,
        help="food-brain: run exactly this JSON configuration (e.g. a test script's run "
        "settings), replacing every other setting; the run is the same as the test's",
    )
    args = parser.parse_args(argv)
    if args.config_from is not None and (args.scene != "food-brain" or args.continue_run):
        raise SystemExit("--config-from needs --scene food-brain and no --continue")
    os.chdir(ROOT)
    if args.replay:
        return replay_saved(
            args.replay.resolve(),
            args.preview,
            args.speed,
            args.video,
            args.follow,
            args.clean,
            eye_view=not args.no_eye_view,
            look=args,
        )
    previous = args.continue_run.resolve() if args.continue_run else None
    if previous is not None:
        # The saved run's own settings; only the length changes. Any other flag that
        # would change them is refused when the run loads the save point.
        saved = np.load(previous / "replay.npz")
        config = json.loads(str(saved["config"]))
        if str(saved["scene"]) != "food" or not (previous / "checkpoint.pkl").exists():
            raise SystemExit(
                f"{previous} has no save point (food runs save one since 2026-11-27); "
                "it cannot be continued"
            )
        before = float(config["max_duration_s"])
        if not args.duration or args.duration <= before:
            raise SystemExit(f"--duration must be longer than the saved run's {before:g} s")
        config.update(max_duration_s=args.duration, resume_from=str(previous / "checkpoint.pkl"))
        args.scene = "food"
    elif args.scene == "touch":
        config = tomllib.loads(Path("configs/grooming.toml").read_text(encoding="utf-8"))
        config.update(mode=args.mode, input_mode="probe", video=False)
        config["full_brain"] = args.full_brain
    elif args.scene == "brain-foraging":
        from find_food_test import config as food_test_config

        # Seed 1610 reached the patch and completed a verified meal in the confirmation study.
        seed = 1610 if args.seed is None else args.seed
        config = food_test_config("real15", seed, study="real-confirm")
        if args.duration is not None:
            config["max_duration_s"] = args.duration
        args.scene = "food"
    elif args.scene in ("food", "food-brain"):
        name = "food_brain" if args.scene == "food-brain" else "food"
        config = tomllib.loads(Path(f"configs/{name}.toml").read_text(encoding="utf-8"))
        config["video"] = False
        if args.scene == "food-brain":
            config["brain_balance"] = args.balanced
            config["ipsi_boost"] = args.ipsi_boost
            config["antennal_lobe"] = args.antennal_lobe
            config["receptor_factor"] = args.receptor_factor
            config["al_feedback_scale"] = args.al_feedback_scale
            if args.vinegar6:
                config["circuit"] = "configs/circuits/olfactory_vinegar6_v783.json"
            if args.all_senses:
                config["senses"] = ["smell", "vision", "taste"]
        if args.odor_cloud:
            config["odor_cloud_radius_mm"], config["odor_cloud_edge_mm"] = args.odor_cloud
        if args.wind:
            config["navigation"] = "wind"
            config["wind_base_drive"] = args.wind_drive
        if args.plume:
            config["navigation"] = "plume"
            config["base_drive"] = args.wind_drive
        if args.dn_drive:
            config["dn_drive_hz"] = args.dn_drive
        if args.same_odor_both:
            config["same_odor_both_antennae"] = True
        if args.swap_antennae:
            config["swap_antennae"] = True
        if args.wind_sense:
            config["wind_sense_hz"] = args.wind_sense
        if args.clamp_receptors:
            config["clamp_receptors"] = True
        if args.drop_one_sided:
            config["drop_one_sided"] = True
        if args.engine != "brian2":
            config["engine"] = args.engine
        if args.eye_map:
            if not args.all_senses:
                raise SystemExit("--eye-map needs --all-senses (sight)")
            config["eye_map"] = "configs/circuits/eye_map_v783.json"
        if args.eye_lamina:
            if not args.all_senses:
                raise SystemExit("--eye-lamina needs --all-senses (sight)")
            config["eye_map"] = "configs/circuits/eye_map_v783.json"
            config["eye_encoder"] = "lamina"
        if args.leg_taste:
            config["leg_taste"] = "configs/circuits/leg_taste_v783.json"
        if args.orn_spontaneous:
            config["orn_spontaneous_hz"] = args.orn_spontaneous
        if args.relay_scale is not None:
            config["relay_junction_scale"] = args.relay_scale
        if args.encoder_hill:
            config["encoder"], config["encoder_ec50"] = "hill", args.encoder_hill
        if args.steer_scale:
            config["steer_scale_hz"] = args.steer_scale
        if args.steer_tau:
            config["steer_tau_s"] = args.steer_tau
        if args.steer_lean:
            config["steer_lean"] = args.steer_lean
        if args.taste and args.scene == "food-brain" and not args.all_senses:
            config["senses"] = ["smell", "taste"]
        if args.dust:
            groom = tomllib.loads(Path("configs/grooming.toml").read_text(encoding="utf-8"))
            config.update(
                dust_times_s=args.dust,
                groom_circuit=(
                    "configs/circuits/dust_jo_ce_both_v783.json"
                    if args.dust_both
                    else groom["circuit"]
                ),
                groom_decoder_ids=groom["decoder_ids"],
                groom_rate_hz=groom["rate_hz"],
                groom_threshold_hz=groom["decoder_threshold_hz"],
                groom_scale_hz=groom["decoder_scale_hz"],
                groom_tau_s=groom["decoder_tau_s"],
                dust_encoding="constant" if args.dust_constant else "level",
            )
        if args.duration:
            config["max_duration_s"] = args.duration
        args.scene = "food"
    else:
        config = tomllib.loads(Path("configs/baseline.toml").read_text(encoding="utf-8"))
        config["video"] = False
    if args.seed is not None and previous is None:
        config["seed"] = args.seed
    if args.mirror_food and previous is None:
        if "foods_mm" not in config:
            raise SystemExit("--mirror-food applies to the food scenes only")
        config["foods_mm"] = [[x, -y] for x, y in config["foods_mm"]]
    if args.config_from is not None:  # before the session: it draws foods from the config
        config = json.loads(args.config_from.read_text(encoding="utf-8"))
        config["video"] = False
    live = wants_live_window(args)
    SESSION = Session(args.scene, config, window=live)
    SESSION.brain_dataset = args.dataset.expanduser()
    if previous is not None:
        SESSION.preload(previous)
    SESSION.follow = args.follow
    SESSION.eye_view = not args.no_eye_view
    set_look(SESSION, args)
    if args.speed:
        SESSION.speed = args.speed
    if args.scene != "food":
        physics.FlyGymBody = WatchedBody  # experiment/cli import it from physics at call time
    if SESSION.scene == "food" and SESSION.mode == "brain":
        from fly_reembodiment.brain import fast as fast_engine

        plain_step = fast_engine.FastBrain.step

        def watched_step(brain, duration_s, stimulus_rates_hz):
            result = plain_step(brain, duration_s, stimulus_rates_hz)
            SESSION.record_brain(brain)
            return result

        fast_engine.FastBrain.step = watched_step
    experiment.RunRecorder = WatchedRecorder
    cli.RunRecorder = WatchedRecorder
    foraging.RunRecorder = WatchedRecorder
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    label = SESSION.mode
    if args.scene == "food" and label != "brain" and config.get("navigation") == "wind":
        label += f"-seed{config['seed']}-wind" + ("-mirrored" if args.mirror_food else "")
    if args.scene == "food" and label == "brain":  # parallel runs may share a second
        label += f"-seed{config['seed']}"
        if config.get("brain_balance") or config.get("ipsi_boost", 1.0) != 1.0:
            label += "-variant"
        if config.get("antennal_lobe", "source") != "source":
            label += f"-al{config['antennal_lobe']}"
        if "vinegar6" in config.get("circuit", ""):
            label += "-vinegar6"
        if "odor_cloud_radius_mm" in config:
            label += "-cloud"
        if config.get("navigation") == "wind":
            label += "-wind"
        if config.get("navigation") == "plume":
            label += "-plume"
        if config.get("dn_drive_hz"):
            label += f"-dn{config['dn_drive_hz']:g}"
        if config.get("same_odor_both_antennae"):
            label += "-sameodor"
        if config.get("swap_antennae"):
            label += "-swapped"
        if config.get("wind_sense_hz"):
            label += f"-windsense{config['wind_sense_hz']:g}"
        if config.get("clamp_receptors"):
            label += "-clamp"
        if config.get("drop_one_sided"):
            label += "-twosided"
        if config.get("engine", "brian2") != "brian2":
            label += f"-{config['engine']}"
        if config.get("relay_junction_scale", 1.0) != 1.0:
            label += f"-relay{config['relay_junction_scale']:g}"
        if config.get("dust_times_s"):
            label += "-dustboth" if "both" in config["groom_circuit"] else "-dust"
        if config.get("senses", ["smell"]) != ["smell"]:
            label += "-allsenses" if "vision" in config["senses"] else "-taste"
        if config.get("leg_taste"):
            label += "-legtaste"
        if config.get("orn_spontaneous_hz"):
            label += f"-spont{config['orn_spontaneous_hz']:g}"
        if config.get("eye_encoder") == "lamina":
            label += "-lamina"
        elif config.get("eye_map"):
            label += "-eyemap"
        if config.get("steer_lean"):
            label += "-lean"
        if args.mirror_food:
            label += "-mirrored"
    if args.config_from is not None:
        label = f"{SESSION.mode}-{args.config_from.stem}"
    if previous is not None:
        label += f"-continued{args.duration:g}s"
    output = ROOT / "runs" / f"watch-{args.scene}-{label}-{stamp}"
    if args.scene == "food":
        config["checkpoint_path"] = str(output / "checkpoint.pkl")  # to continue it later
    print(json.dumps({"event": "computing", "output": str(output)}), flush=True)
    start = time.perf_counter()
    try:
        if args.scene == "touch":
            metrics = experiment.run_experiment(config, output, args.dataset.expanduser())
        elif args.scene == "food":
            metrics = foraging.run_food_seeking(
                config, output, args.dataset.expanduser(), body_factory=WatchedBody
            )
        else:
            metrics = cli.run_baseline(config, output)
    except WindowClosed:
        print(json.dumps({"event": "window_closed_while_computing"}), flush=True)
        return 0
    SESSION.finish_compute(output, time.perf_counter() - start)
    summary = {
        k: metrics.get(k)
        for k in (
            "readout_spike_counts",
            "motor_response_latency_s",
            "displacement_mm",
            "found_events",
            "steering_spikes",
            "yaw_change_rad",
            "path_length_mm",
        )
    }
    print(json.dumps({"event": "computed", "wall_s": SESSION.compute_wall_s, **summary}))
    if args.preview:
        paths = SESSION.render_stills(args.preview)
        print(json.dumps({"event": "stills", "paths": [str(p) for p in paths]}), flush=True)
        return 0
    if args.video:  # render the finished run hidden, exactly as --replay RUN --video does
        return replay_saved(
            output.resolve(),
            None,
            args.speed,
            args.video,
            args.follow,
            args.clean,
            eye_view=not args.no_eye_view,
            look=args,
        )
    if args.after:
        stills = SESSION.render_stills(output / "stills")
        print(json.dumps({"event": "stills", "paths": [str(p) for p in stills]}), flush=True)
        SESSION.open_window()
    print(json.dumps({"event": "replaying"}), flush=True)
    SESSION.replay()
    return 0


def wants_live_window(args) -> bool:
    """A live 3D window only when nothing was asked to be written instead: --preview,
    --video and --after all compute hidden (the owner's desktop must stay untouched)."""
    return args.preview is None and args.video is None and not args.after


def set_look(session: "Session", args) -> None:
    """Layout and camera from the command line (friendly looks need a food scene)."""
    friendly_default = bool(args.video) and session.scene == "food"
    session.layout = args.layout or ("brain" if friendly_default else "detail")
    camera = args.camera or ("chase-intro" if friendly_default else "classic")
    session.camera_style = None if camera == "classic" else cam_math.STYLES[camera]
    session.title = args.title
    if (session.friendly or session.camera_style) and session.scene != "food":
        raise SystemExit("--layout minimal/brain and --camera chase/side are for food scenes")
    if session.friendly and not args.speed:
        session.speed = 1.0  # a friendly video runs in real time


def replay_saved(
    folder: Path,
    preview: Path | None,
    speed: float | None,
    video: Path | None = None,
    follow: bool = False,
    clean: bool = False,
    eye_view: bool = True,
    look=None,
) -> int:
    global SESSION
    SESSION, wall_s = Session.load(folder, window=preview is None and video is None)
    if look is not None:
        set_look(SESSION, look)
        SESSION.brain_dataset = look.dataset.expanduser()
    if speed:
        SESSION.speed = speed
    SESSION.follow = follow
    if not clean and SESSION.layout != "minimal" and SESSION.brain_ids is not None:
        # Initialize the annotation dependencies before the offscreen OpenGL context.
        SESSION.brain_table()
    eyes = eye_view and SESSION.scene == "food" and SESSION.layout != "minimal"
    marks = SESSION.eye_marks() if eyes else None
    with PLAIN_BODY(
        seed=SESSION.config["seed"],
        render=False,
        vision=eyes,
        food_marks=marks,
        proboscis=bool(SESSION.config.get("proboscis")),  # saved poses include its joints
        head_aim=bool(SESSION.config.get("neural_neck_pitch") or SESSION.config.get("proboscis_head_aim")),
        anatomical_hinge=bool(SESSION.config.get("proboscis_anatomical_hinge")),
        labellar_floor_contact=bool(SESSION.config.get("native_labellar_floor_contact")),
        labellar_abduction=bool(SESSION.config.get("native_labellar_abduction")),
        labellar_inertial_partition=bool(SESSION.config.get("native_labellar_inertial_partition")),
    ) as body:
        SESSION.bind(body)
        if body.sim.mj_data.qpos.size != SESSION.frames[0][1].size:
            raise RuntimeError("Replay body joint count differs from the recorded pose")
        if eyes:
            SESSION.bind_eyes(body, show_food=True)
        SESSION.compute_wall_s = wall_s
        SESSION.frame_times = np.array([t for t, _ in SESSION.frames])
        if SESSION.scene == "food":
            SESSION.duration = len(SESSION.rows) * SESSION.dt
        SESSION.phase = "replay"
        if preview:
            size = tuple(look.size) if look is not None and look.size else (None, None)
            times = look.stills_at if look is not None else None
            paths = SESSION.render_stills(preview, *size, times=times)
            print(json.dumps({"event": "stills", "paths": [str(p) for p in paths]}), flush=True)
            return 0
        if video:
            size = tuple(look.size) if look is not None and look.size else (None, None)
            clip = look.clip if look is not None and look.clip else (0.0, None)
            path = SESSION.render_video(
                video,
                clean=clean,
                width=size[0],
                height=size[1],
                fps=(look.fps if look is not None and look.fps else 60 if SESSION.friendly else 30),
                start=clip[0],
                stop=clip[1],
            )
            print(json.dumps({"event": "video", "path": str(path)}), flush=True)
            return 0
        SESSION.open_window()
        print(json.dumps({"event": "replaying", "run": str(folder)}), flush=True)
        SESSION.replay()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
