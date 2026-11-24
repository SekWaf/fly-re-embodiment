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
    uv run --frozen python scripts/watch_fly.py --preview DIR    # no window: write stills

Window controls: left-drag rotates, right-drag pans, scroll zooms, Space pauses,
- and = change the replay speed. The probe drawing, text and charts are display
aids only; nothing drawn here feeds back into the simulation.
"""

import argparse
import itertools
import json
import math
import os
import time
import tomllib
from datetime import UTC, datetime
from pathlib import Path

import mujoco
import numpy as np

from fly_reembodiment import cli, experiment, foraging, physics, recording

ROOT = Path(__file__).resolve().parents[1]
FRAME_STEPS = 20  # one recorded frame per 2 ms of simulated time (0.1 ms physics step)
SPEEDS = (0.05, 0.1, 0.2, 0.5, 1.0)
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
GRID = mujoco.mjtGridPos
GLFW_SPACE, GLFW_MINUS, GLFW_EQUAL, GLFW_KP_SUBTRACT, GLFW_KP_ADD = 32, 45, 61, 333, 334

SESSION = None  # The one Session of this process, used by the hooks below.


class WindowClosed(Exception):
    """The window was closed while the run was still computing."""


class WatchedBody(physics.FlyGymBody):
    """The project's body, unchanged, plus a frame recorder on every physics step."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        SESSION.attach(self)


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
        self.phase = "computing"
        self.compute_wall_s = None
        self.figures: dict[str, mujoco.MjvFigure] = {}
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

    def attach(self, body):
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
        self.frames.append((0.0, self.data.qpos.copy()))
        self.trail.append((0.0, *self.start_xy))
        if self.window:
            self.open_window()
        original_step = body.sim.step
        timestep = body.timestep
        count = 0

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
        else:
            # Overview from the side and above: the start and every food patch in view.
            points = np.array([self.start_xy, *self.foods])  # start, not current position
            low, high = points.min(axis=0), points.max(axis=0)
            cam.type = mujoco.mjtCamera.mjCAMERA_FREE
            cam.lookat[:] = [*((low + high) / 2 + np.array([4.5, 0.0])), 0.0]
            cam.distance = 1.55 * float(np.max(high - low)) + 6.0
            cam.azimuth = 90.0
            cam.elevation = -58.0

    def present(self, t: float):
        viewer = self.viewer
        viewport = viewer.viewport
        if viewport is not None and viewport.width > 0 and viewport.height > 0:
            width, height = viewport.width, viewport.height
        else:
            width, height = 1280, 800
        texts, figures = self.overlay(t, width, height)
        with viewer.lock():
            viewer.user_scn.ngeom = 0
            self.add_geoms(viewer.user_scn, t)
        viewer.set_texts(texts)
        viewer.set_figures(figures)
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
        return (
            f"REPLAY at {speed}, repeating. Computed in {self.compute_wall_s:.0f} s "
            f"on this PC.{paused}"
        )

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
        elif self.scene == "food" and self.mode == "brain":
            n = self.input_count["left"] + self.input_count["right"]
            head = [
                "FLY RE-EMBODIMENT  -  simulated on this PC",
                "Food search steered by the REAL BRAIN: whole fly wiring, 138,639 neurons",
                f"Smell -> {n} vinegar-smell neurons -> brain -> steering neurons",
                "Hand-made: smell coding, walking speed, neurons-to-turn rule",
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
        head.append(self.status(t))
        help_text = (
            "Drag to rotate, right-drag to pan, scroll to zoom\nSpace pauses, - and = change speed"
        )
        texts = [
            (NORMAL, GRID.mjGRID_TOPLEFT, "\n".join(head), ""),
            (NORMAL, GRID.mjGRID_TOPRIGHT, "\n".join(labels), "\n".join(values)),
            (NORMAL, GRID.mjGRID_BOTTOMLEFT, help_text, ""),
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
            x_max = float(math.ceil(self.duration - 1e-9))
            fig.gridsize[:] = (int(x_max) + 1, y_ticks)
            fig.xformat = "%.0f"
        else:
            x_max = self.duration
            fig.gridsize[:] = (5, y_ticks)
            fig.xformat = "%.1f"
        fig.range[0] = (0.0, x_max)
        fig.range[1] = y_range
        fig.linepnt[:] = 0
        for i, (name, rgb, xs, ys) in enumerate([*lines, ("", COLORS["now"], [t, t], y_range)]):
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
        if row is None:
            return labels, [f"{t:.2f} s", f"0 of {len(self.foods)}", "-", "-", "-", "-"]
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
        return labels, values

    def distance_chart(self, t: float, k: int):
        xs, ys = self.steps(t, k, lambda r: r["distance_to_food_mm"])
        lines = [("distance", COLORS["food"], xs, ys)]
        return self.chart("distance", "Distance to food (mm)", (0.0, 20.0), "%.0f", 5, lines, t)

    def found_times(self) -> dict[int, float]:
        """Sensing time at which each food patch was reached (first eating window)."""
        found = {}
        for r in self.rows:
            if r["eating"] and r["food_index"] not in found:
                found[r["food_index"]] = r["input_time_s"]
        return found

    def food_panel(self, t: float, k: int, row: dict | None):
        found = {i: s for i, s in self.found_times().items() if s <= t}
        done = len(found) == len(self.foods) and t >= max(found.values()) + self.config["eat_s"]
        labels = [
            "Simulated time",
            "Food found",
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
            f"{len(found)} of {len(self.foods)}" + ("  - ALL EATEN" if done else ""),
            "EATING" if row["eating"] else f"{row['distance_to_food_mm']:.1f} mm",
            "-" if row["eating"] else f"{side} by {abs(contrast) * 100:.1f}%",
            f"{row['drive'][0]:.2f} / {row['drive'][1]:.2f}",
        ]
        return labels, values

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
        points = [(x, y) for when, x, y in self.trail[::5] if when <= t]
        points.append(tuple(self.data.xpos[self.thorax_id, :2]))
        capsule = mujoco.mjtGeom.mjGEOM_CAPSULE
        for a, b in itertools.pairwise(points):
            if math.dist(a, b) < 1e-6:
                continue
            geom = add(capsule, (0, 0, 0), (0, 0, 0), (*COLORS["path"], 0.9))
            if geom is not None:
                mujoco.mjv_connector(geom, capsule, 0.07, [*a, 0.03], [*b, 0.03])
        # The current food patch with its smell, shrinking while it is being eaten.
        found = self.found_times()
        index = row["food_index"]
        scale = 1.0
        if index in found and t >= found[index]:
            scale = 1.0 - (t - found[index]) / self.config["eat_s"]
            if scale <= 0:
                return
        x, y = self.foods[index]
        for radius, alpha in ((7.0, 0.06), (4.0, 0.09), (2.0, 0.13)):
            disc = (radius, 0, 0.004)
            add(mujoco.mjtGeom.mjGEOM_CYLINDER, disc, (x, y, 0.01), (*COLORS["food"], alpha))
        r = foraging.FoodPatch(x, y).radius_mm * max(scale, 0.05)
        blob = (r, r, 0.55 * r)
        add(mujoco.mjtGeom.mjGEOM_ELLIPSOID, blob, (x, y, 0.3 * r), (*COLORS["food"], 1), 0.25)

    def render_stills(self, folder: Path, width: int = 1706, height: int = 1066) -> list[Path]:
        """Draw what the window shows into PNG files, using the same MuJoCo drawing calls.

        The default size and font match the window on a 2560x1600 screen at 150% scaling.
        """
        from PIL import Image

        folder.mkdir(parents=True, exist_ok=True)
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
        rect = mujoco.MjrRect(0, 0, width, height)
        paths = []
        for t in times:
            self.set_state(t)
            if self.scene == "walk":
                cam.lookat[:] = self.data.xpos[self.thorax_id]
            renderer.update_scene(self.data, cam)
            self.add_geoms(renderer.scene, t)
            texts, figures = self.overlay(t, width, height)
            ctx = renderer._mjr_context
            renderer._gl_context.make_current()
            mujoco.mjr_render(rect, renderer.scene, ctx)
            for font, grid, left, right in texts:
                mujoco.mjr_overlay(font, grid, rect, left, right, ctx)
            for fig_rect, fig in figures:
                mujoco.mjr_figure(fig_rect, fig, ctx)
            rgb = np.empty((height, width, 3), dtype=np.uint8)
            mujoco.mjr_readPixels(rgb, None, rect, ctx)
            path = folder / f"{self.scene}-{self.mode}-{t:.2f}s.png"
            Image.fromarray(np.flipud(rgb)).save(path)
            paths.append(path)
        renderer.close()
        return paths


class _NoLock:
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def main(argv=None) -> int:
    global SESSION
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--scene", choices=("touch", "walk", "food", "food-brain"), default="touch")
    parser.add_argument("--mode", choices=experiment.MODES, default="connectome")
    parser.add_argument("--full-brain", action="store_true", help="All neurons; much slower")
    parser.add_argument("--speed", type=float, help="Replay speed, e.g. 0.2 for 0.2x")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path.home() / ".cache/fly-reembodiment/data/flywire-v783",
    )
    parser.add_argument("--preview", type=Path, help="Write stills here instead of a window")
    parser.add_argument(
        "--after", action="store_true", help="Compute without a window, then open the replay"
    )
    args = parser.parse_args(argv)
    os.chdir(ROOT)
    if args.scene == "touch":
        config = tomllib.loads(Path("configs/grooming.toml").read_text(encoding="utf-8"))
        config.update(mode=args.mode, input_mode="probe", video=False)
        config["full_brain"] = args.full_brain
    elif args.scene in ("food", "food-brain"):
        name = "food_brain" if args.scene == "food-brain" else "food"
        config = tomllib.loads(Path(f"configs/{name}.toml").read_text(encoding="utf-8"))
        config["video"] = False
        args.scene = "food"
    else:
        config = tomllib.loads(Path("configs/baseline.toml").read_text(encoding="utf-8"))
        config["video"] = False
    live = args.preview is None and not args.after
    SESSION = Session(args.scene, config, window=live)
    if args.speed:
        SESSION.speed = args.speed
    physics.FlyGymBody = WatchedBody  # experiment/cli import it from physics at call time
    experiment.RunRecorder = WatchedRecorder
    cli.RunRecorder = WatchedRecorder
    foraging.RunRecorder = WatchedRecorder
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    label = SESSION.mode
    output = ROOT / "runs" / f"watch-{args.scene}-{label}-{stamp}"
    print(json.dumps({"event": "computing", "output": str(output)}), flush=True)
    start = time.perf_counter()
    try:
        if args.scene == "touch":
            metrics = experiment.run_experiment(config, output, args.dataset.expanduser())
        elif args.scene == "food":
            metrics = foraging.run_food_seeking(config, output, args.dataset.expanduser())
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
    if args.after:
        stills = SESSION.render_stills(output / "stills")
        print(json.dumps({"event": "stills", "paths": [str(p) for p in stills]}), flush=True)
        SESSION.open_window()
    print(json.dumps({"event": "replaying"}), flush=True)
    SESSION.replay()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
