"""Replay recorded pharyngeal motor activity through a reduced liquid chamber."""

import argparse
import json
import math
from itertools import pairwise
from pathlib import Path
from unittest.mock import patch

from fly_reembodiment.mouth_geometry import labellar_surface_wet
from fly_reembodiment.pharynx import (
    EMPTY_TIME_S,
    FILL_TIME_S,
    MIN_VERIFIED_SWALLOW,
    CibarialPump,
    inlet_contacts_liquid,
)

EMPTY_MOTORS = ("MN11V", "MN11D")
DORSAL_FILL_MOTORS = ("MN12D",)
PUBLISHED_LEADING_MOTOR = "MN12V_published"


def motor_spike_offsets(step, kinds):
    duration_ms = step["duration_s"] * 1000
    offsets_s = []
    for kind in kinds:
        group = step["groups"][kind]
        if "spike_offsets_ms" not in group:
            raise ValueError("Timestamped chamber replay requires exact motor spike offsets")
        for count, offsets in zip(group["spikes"], group["spike_offsets_ms"], strict=True):
            if (
                len(offsets) != count
                or any(not 0 <= offset < duration_ms for offset in offsets)
                or any(right <= left for left, right in pairwise(offsets))
            ):
                raise ValueError("Spike times do not match the recorded window")
            offsets_s.extend(offset / 1000 for offset in offsets)
    return offsets_s


def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def wet_at_both_edges(trace, index, end_time):
    """Use the logged end geometry or the next contiguous legacy observation."""
    row = trace[index]
    if "mouth_wet" in row.get("pharynx", {}):
        return row["pharynx"]["mouth_wet"]
    if index + 1 == len(trace):
        return False
    following = trace[index + 1]
    return (
        row["labellum_on_food"]
        and following["labellum_on_food"]
        and row.get("food_index") == following.get("food_index")
        and math.isclose(end_time, following["input_time_s"], rel_tol=0, abs_tol=1e-9)
    )


def spike_timing(trace, motors, fill_motors=DORSAL_FILL_MOTORS):
    """Measure motor order in continuous two-edge contact with one serving."""
    motor_types = (*fill_motors, *EMPTY_MOTORS)
    if not any("spike_offsets_ms" in step["groups"]["MN12D"] for step in motors):
        return None
    totals = dict.fromkeys(motor_types, 0)
    wet_totals = dict.fromkeys(motor_types, 0)
    delays = dict.fromkeys(EMPTY_MOTORS)
    previous_source = None
    previous_end = None
    last_fill = None
    for i, (row, step) in enumerate(zip(trace, motors, strict=True)):
        start = step["input_time_s"]
        if not math.isclose(start, row["input_time_s"], rel_tol=0, abs_tol=1e-9):
            raise ValueError("Contact and motor samples have different times")
        end = start + step["duration_s"]
        source = row.get("food_index")
        wet = wet_at_both_edges(trace, i, end)
        if not wet or source != previous_source or previous_end is None or not math.isclose(
            previous_end, start, rel_tol=0, abs_tol=1e-9
        ):
            last_fill = None
        previous_source, previous_end = source, end
        events = []
        for kind in motor_types:
            offsets = motor_spike_offsets(step, (kind,))
            totals[kind] += len(offsets)
            if wet:
                wet_totals[kind] += len(offsets)
                events.extend((start * 1000 + offset * 1000, kind) for offset in offsets)
        for time_ms, kind in sorted(events):
            if kind in fill_motors:
                last_fill = time_ms
            elif last_fill is not None and time_ms > last_fill:
                delay = time_ms - last_fill
                if delays[kind] is None or delay < delays[kind]:
                    delays[kind] = delay
    return {
        "spikes": totals,
        "spikes_between_wet_samples": wet_totals,
        "shortest_fill_to_empty_delay_ms": delays,
    }


def replay(folder, *, include_published_leading=False, spike_activation_s=()):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if manifest["config"].get("tastant", "sugar") not in {"sugar", "both"}:
        raise ValueError("This replay requires a sugar trial with recorded mouth contact")
    trace = read_rows(folder / "trace.jsonl")
    motors = read_rows(folder / "pump-inputs.jsonl")
    if not trace or len(trace) != len(motors):
        raise ValueError("Each contact sample requires its recorded motor sample")
    fill_motors = DORSAL_FILL_MOTORS
    if include_published_leading:
        if any(PUBLISHED_LEADING_MOTOR not in step["groups"] for step in motors):
            raise ValueError("This replay requires a recorded published MN12V motor group")
        fill_motors = (*fill_motors, PUBLISHED_LEADING_MOTOR)

    concurrent, fill_first, empty_first = CibarialPump(), CibarialPump(), CibarialPump()
    wet_fill_time = 0.0
    wet_samples = simultaneous_samples = 0
    for observation, record in zip(trace, motors, strict=True):
        if not math.isclose(
            observation["input_time_s"], record["input_time_s"], rel_tol=0, abs_tol=1e-9
        ):
            raise ValueError("Contact and motor samples have different times")
        groups = record["groups"]
        dt = record["duration_s"]
        pharynx = observation.get("pharynx", {})
        wet = pharynx.get("inlet_wet", pharynx.get("mouth_wet", observation["labellum_on_food"]))
        fill = any(any(groups[kind]["spikes"]) for kind in fill_motors)
        empty = any(any(groups[kind]["spikes"]) for kind in EMPTY_MOTORS)
        wet_samples += wet
        simultaneous_samples += fill and empty
        if wet and fill:
            wet_fill_time += dt
        concurrent.advance(dt, fill_effort=fill, empty_effort=empty, mouth_wet=wet)
        if fill and empty:
            # Counts alone cannot distinguish sub-bin order. Compare both half-bin orderings.
            for pump, order in (
                (fill_first, ((1, 0), (0, 1))),
                (empty_first, ((0, 1), (1, 0))),
            ):
                for fill_command, empty_command in order:
                    pump.advance(
                        dt / 2, fill_effort=fill_command, empty_effort=empty_command, mouth_wet=wet
                    )
        else:
            for pump in (fill_first, empty_first):
                pump.advance(dt, fill_effort=fill, empty_effort=empty, mouth_wet=wet)

    result = {
        "samples": len(trace),
        "wet_samples": wet_samples,
        "samples_with_both_motor_groups": simultaneous_samples,
        "wet_fill_bin_expansion_capacity": wet_fill_time / concurrent.fill_time_s,
        "swallowed_chambers": {
            "concurrent": concurrent.swallowed,
            "fill_first": fill_first.swallowed,
            "empty_first": empty_first.swallowed,
        },
    }
    if include_published_leading:
        result["fill_motor_groups"] = fill_motors
    timing = spike_timing(trace, motors, fill_motors)
    if timing is not None:
        result["recorded_spike_timing"] = timing
    if spike_activation_s:
        result["timestamp_actuated_chamber"] = timed_transport(trace, motors, fill_motors, spike_activation_s)
    return result


def timed_transport(trace, motors, fill_motors, activations_s):
    pumps = {activation: CibarialPump() for activation in activations_s}
    swallowed_wet = dict.fromkeys(pumps, 0.0)
    for index, (row, step) in enumerate(zip(trace, motors, strict=True)):
        dt = step["duration_s"]
        if not math.isclose(row["input_time_s"], step["input_time_s"], rel_tol=0, abs_tol=1e-9):
            raise ValueError("Contact and motor samples have different times")
        if index and not math.isclose(
            motors[index - 1]["input_time_s"] + motors[index - 1]["duration_s"],
            step["input_time_s"], rel_tol=0, abs_tol=1e-9,
        ):
            raise ValueError("Timestamped chamber replay requires contiguous samples")
        wet = wet_at_both_edges(trace, index, step["input_time_s"] + dt)
        inlet_wet = row.get("pharynx", {}).get("inlet_wet", wet)
        fill = motor_spike_offsets(step, fill_motors)
        empty = motor_spike_offsets(step, EMPTY_MOTORS)
        for activation, pump in pumps.items():
            swallowed = pump.advance_spikes(dt, fill_offsets_s=fill, empty_offsets_s=empty,
                                            activation_s=activation, mouth_wet=inlet_wet)
            if wet:
                swallowed_wet[activation] += swallowed
    return [{"assumed_activation_s": activation, "aspirated": pump.aspirated, "swallowed": pump.swallowed,
             "swallowed_during_wet_contact": swallowed_wet[activation], "liquid_at_end": pump.liquid_in_chamber}
            for activation, pump in pumps.items()]


def live_motor_offsets(trace, counts, motor_groups, dt, spike_step, index):
    times = trace.get("motor_spikes_s", {})
    if set(times) != {cell for group in motor_groups for cell in group}:
        raise ValueError(f"Missing pharyngeal motor spike times at sample {index}")
    for cell, offsets in times.items():
        if (
            not isinstance(offsets, list) or len(offsets) != counts[cell]
            or any(type(x) not in (int, float) or not 0 <= x < dt for x in offsets)
            or any(right <= left for left, right in pairwise(offsets))
            or any(not math.isclose(x / spike_step, round(x / spike_step), rel_tol=0, abs_tol=1e-9) for x in offsets)
        ):
            raise ValueError(f"Invalid pharyngeal motor spike times at sample {index} for {cell}")
    return tuple(tuple(sorted({offset for cell in group for offset in times[cell]})) for group in motor_groups)


def audit_live(folder):
    """Independently reconstruct transport and attribute swallowed liquid to its source."""
    from brain_food_benchmark import audit_neural_motor, serving_times
    from find_food_test import verified_meal_times

    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    cfg = manifest["config"]
    if manifest["status"] != "complete" or not cfg.get("native_pharyngeal_transport"):
        raise ValueError("Live transport audit requires a complete native pharyngeal run")
    rows = read_rows(folder / "trace.jsonl")
    dt = cfg["coupling_s"]
    if not rows or len(rows) != round(cfg["max_duration_s"] / dt):
        raise ValueError("Incomplete live transport trace")
    groups = manifest["pharyngeal_motors"]
    fill_ids, empty_ids = groups["fill_ids"], groups["empty_ids"]
    if (
        not fill_ids
        or not empty_ids
        or len(set(fill_ids + empty_ids)) != len(fill_ids + empty_ids)
        or set(empty_ids) != set(manifest["pump_readout"]["ids"])
        or (groups["fill_time_s"], groups["empty_time_s"]) != (FILL_TIME_S, EMPTY_TIME_S)
    ):
        raise ValueError("Invalid pharyngeal motor binding or stroke times")
    audit_neural_motor(
        rows, cfg, manifest["pump_readout"], manifest.get("steering_readout"), manifest.get("speed_readout"),
    )
    meals = verified_meal_times(rows, cfg)
    if len(meals) != manifest["metrics"]["verified_meals"]:
        raise ValueError("Recorded meals disagree with the original contact-and-motor audit")
    foods = cfg["foods_mm"]
    if cfg.get("food_meals_per_patch") is not None:
        _, balances = serving_times(rows, cfg, meals)
        if balances != manifest["metrics"]["food_bouts_remaining"]:
            raise ValueError("Recorded serving balances disagree with the original audit")

    pump = CibarialPump()
    inventory = [0.0] * len(foods)
    intake = inventory.copy()
    deliveries = []
    wet_steps = []
    previous_source = previous_end = None
    previous_inlet = None
    previous_surfaces = None
    radius = cfg["food_radius_mm"]
    max_height = cfg["proboscis_touch_height_mm"]
    stretch_hz = cfg.get("native_pharyngeal_stretch_hz")
    physical_inlet = cfg.get("native_labellar_inlet", False)
    surface_contact = cfg.get("native_labellar_surface_contact", False)
    previous_effort = False, False
    causal_feeding = cfg.get("native_motor_timing") == "next_window"
    timed_pump = cfg.get("native_pharyngeal_spike_timing", False)
    previous_offsets = (), ()
    if timed_pump and (groups.get("spike_step_s") != 0.0001 or groups.get("activation_s") != dt):
        raise ValueError("Invalid live pharyngeal spike step or pulse duration")
    for i, row in enumerate(rows):
        if not math.isclose(row["input_time_s"], i * dt, rel_tol=0, abs_tol=1e-9):
            raise ValueError(f"Discontinuous pharyngeal trace at sample {i}")
        source = row["food_index"]
        if not 0 <= source < len(foods) or row["food_mm"] != foods[source]:
            raise ValueError(f"Unexpected pharyngeal food source at sample {i}")
        trace = row.get("pharynx", {})
        if "contact_geometry_mm" not in trace:
            raise ValueError(f"Missing fresh mouth geometry at sample {i}")
        geometry = trace["contact_geometry_mm"]
        start_d, start_z = geometry["start_distance"], geometry["start_height"]
        end_d, end_z = geometry["end_distance"], geometry["end_height"]
        if (
            not all(math.isfinite(x) for x in (start_d, start_z, end_d, end_z))
            or min(start_d, end_d) < 0
        ):
            raise ValueError(f"Invalid mouth geometry at sample {i}")
        available = row.get("food_remaining_fraction", 1.0) > 0
        if surface_contact:
            surfaces = trace["labellar_surfaces_mm"]
            if previous_surfaces is not None and surfaces["start"] != previous_surfaces:
                raise ValueError(f"Discontinuous labellar surface geometry at sample {i}")
            previous_surfaces = surfaces["end"]
            start_touches, end_touches = (
                labellar_surface_wet(surfaces[edge], foods[source], radius, max_height)
                for edge in ("start", "end")
            )
        else:
            start_touches = start_d <= radius and start_z <= max_height
            end_touches = end_d <= radius and end_z <= max_height
        start_wet = available and start_touches
        wet = start_wet and end_touches
        if row["labellum_on_food"] is not start_wet or trace["mouth_wet"] is not wet:
            raise ValueError(f"Mouth contact disagrees with the live geometry at sample {i}")
        if source == previous_source and any(
            not math.isclose(start, end, rel_tol=0, abs_tol=1e-9)
            for start, end in zip((start_d, start_z), previous_end, strict=True)
        ):
            raise ValueError(f"Discontinuous mouth geometry at sample {i}")
        previous_source, previous_end = source, (end_d, end_z)
        inlet_wet = wet
        if physical_inlet:
            inlet = trace["inlet_geometry_mm"]
            inlet_start, inlet_end = inlet["start"], inlet["end"]
            if previous_inlet is not None and inlet_start != previous_inlet:
                raise ValueError(f"Discontinuous labellar opening geometry at sample {i}")
            previous_inlet = inlet_end
            contacts = [inlet_contacts_liquid(pose, foods[source], radius, max_height)
                        for pose in (inlet_start, inlet_end)]
            inlet_wet = wet and all(contacts)
            if trace["inlet_wet"] is not inlet_wet:
                raise ValueError(f"Liquid inlet disagrees with the recorded mouth pose at sample {i}")
        counts = row["spike_counts"]
        if any(
            type(counts.get(cell)) is not int or counts[cell] < 0 for cell in fill_ids + empty_ids
        ):
            raise ValueError(f"Missing or invalid pharyngeal motor spikes at sample {i}")
        requested = any(counts[cell] for cell in fill_ids), any(counts[cell] for cell in empty_ids)
        fill, empty = previous_effort if causal_feeding else requested
        previous_effort = requested
        if trace["fill_effort"] is not fill or trace["empty_effort"] is not empty:
            raise ValueError(f"Pharyngeal effort disagrees with the recorded brain at sample {i}")
        if stretch_hz is not None:
            recorded_stretch = row.get("pharyngeal_stretch_rate_hz")
            if type(recorded_stretch) not in (int, float) or not math.isclose(
                recorded_stretch, stretch_hz * pump.chamber, rel_tol=0, abs_tol=1e-9
            ):
                raise ValueError(f"Pharyngeal stretch disagrees with the starting chamber volume at sample {i}")

        efforts = [(dt, fill, empty)]
        if timed_pump:
            requested_offsets = live_motor_offsets(trace, counts, (fill_ids, empty_ids), dt, groups["spike_step_s"], i)
            fill_offsets, empty_offsets = previous_offsets if causal_feeding else requested_offsets
            previous_offsets = requested_offsets
            efforts = pump.spike_efforts(dt, fill_offsets_s=fill_offsets, empty_offsets_s=empty_offsets,
                                         activation_s=groups["activation_s"])
            if trace.get("fill_active") is not any(filling for _, filling, _ in efforts):
                raise ValueError(f"Pharyngeal muscle activity disagrees with spike timing at sample {i}")
        swallowed = 0.0
        delivered = [0.0] * len(foods)
        for duration, filling, emptying in efforts:
            liquid_before = pump.liquid_in_chamber
            aspirated_before = pump.aspirated
            expelled = pump.advance(duration, fill_effort=filling, empty_effort=emptying, mouth_wet=inlet_wet)
            swallowed += expelled
            drawn = pump.aspirated - aspirated_before
            inventory[source] += drawn
            intake[source] += drawn
            # Compression expels the same fraction of every source present in the mixed chamber.
            if expelled:
                fraction = expelled / liquid_before
                for serving, amount in enumerate(inventory):
                    out = amount * fraction
                    delivered[serving] += out
                    inventory[serving] -= out
        for key, value in (
            ("chamber", pump.chamber),
            ("liquid_in_chamber", pump.liquid_in_chamber),
            ("swallowed", swallowed),
        ):
            if not math.isclose(trace[key], value, rel_tol=0, abs_tol=1e-12):
                raise ValueError(f"Live pharyngeal {key} disagrees with replay at sample {i}")
        if physical_inlet and not math.isclose(
            trace["swallowed_from_serving"], delivered[source], rel_tol=0, abs_tol=1e-12,
        ):
            raise ValueError(f"Swallow source disagrees with conserved chamber volume at sample {i}")
        deliveries.append(delivered)
        wet_steps.append(wet)

    total = manifest["metrics"]["pharyngeal_transport_chambers"]
    if any(
        not math.isclose(total[key], getattr(pump, key), rel_tol=0, abs_tol=1e-12)
        for key in ("aspirated", "swallowed")
    ):
        raise ValueError("Pharyngeal totals disagree with live trace")
    steps = math.ceil(round(cfg["eat_s"] / dt, 9))
    bouts = []
    for time_s in meals:
        i = round(time_s / dt)
        source = rows[i]["food_index"]
        wet_count = sum(wet_steps[i : i + steps])
        amount = math.fsum(volume[source] for volume in deliveries[i : i + steps])
        bouts.append(
            {
                "start_s": time_s,
                "serving": source,
                "wet_steps": wet_count,
                "swallowed_from_serving": amount,
                "transport_verified": wet_count == steps and amount > MIN_VERIFIED_SWALLOW,
            }
        )
    return {
        "samples": len(rows),
        "wet_samples": sum(wet_steps),
        "aspirated_by_serving": intake,
        "swallowed_by_serving": [math.fsum(col) for col in zip(*deliveries, strict=True)],
        "bouts": bouts,
        "transport_verified_bouts": sum(bout["transport_verified"] for bout in bouts),
    }


def audit_contact_physics(folder, bouts=None):
    """Replay scored labellar contact at every native physics step from the recorded commands."""
    import numpy as np

    from fly_reembodiment.physics import FlyGymBody
    from fly_reembodiment.stride_geometry import fit_reflected_strides

    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    cfg = manifest["config"]
    rows = read_rows(folder / "trace.jsonl")
    if (
        manifest["status"] != "complete" or not cfg.get("neural_control")
        or not cfg.get("native_labellar_inlet") or not cfg.get("native_labellar_surface_contact")
        or not rows or len(rows) != round(cfg["max_duration_s"] / cfg["coupling_s"])
    ):
        raise ValueError("Physics contact audit requires a complete native trial with articulated surface and inlet geometry")
    dt = cfg["coupling_s"]
    if bouts is None:
        surface_windows = {i for i, row in enumerate(rows) if row["pharynx"]["mouth_wet"]}
    else:
        duration = round(cfg["eat_s"] / dt)
        surface_windows = {
            i for bout in bouts if bout["transport_verified"]
            for i in range(round(bout["start_s"] / dt), round(bout["start_s"] / dt) + duration)
        }
    inlet_windows = {
        i for i, row in enumerate(rows)
        if row["pharynx"]["inlet_wet"] and row["pharynx"].get("fill_active", row["pharynx"]["fill_effort"])
    }
    checked = surface_windows | inlet_windows
    output = {
        "surface_windows_checked": len(surface_windows),
        "inlet_fill_windows_checked": len(inlet_windows),
        "interrupted_surface_windows_s": [],
        "interrupted_inlet_fill_windows_s": [],
        "replayed_body_windows": 0,
    }
    if not checked:
        return output
    if not all(0 <= i < len(rows) for i in checked):
        raise ValueError("Scored contact extends beyond the recorded body trace")
    radius, height = cfg["food_radius_mm"], cfg["proboscis_touch_height_mm"]
    causal = cfg.get("native_motor_timing") == "next_window"
    pitch = bool(cfg.get("neural_neck_pitch"))
    reflected = None
    if cfg.get("reflected_stride_turns"):
        with FlyGymBody() as calibration:
            reflected = fit_reflected_strides(calibration)
    with FlyGymBody(
        seed=cfg["seed"], proboscis=True, head_aim=pitch,
        anatomical_hinge=bool(cfg.get("proboscis_anatomical_hinge")),
        spawn_yaw_deg=cfg.get("spawn_yaw_deg", 0.0), reflected_stride_curves=reflected,
        labellar_floor_contact=bool(cfg.get("native_labellar_floor_contact")), labellar_abduction=True,
        labellar_inertial_partition=bool(cfg.get("native_labellar_inertial_partition")),
    ) as body:
        original_step = body.sim.step
        previous_extension = 0.0
        for i, row in enumerate(rows[:max(checked) + 1]):
            logged = row["pharynx"]
            surfaces = body.labellar_contact_geometry()
            inlet = body.labellar_inlet_geometry()
            if surfaces != logged["labellar_surfaces_mm"]["start"] or inlet != logged["inlet_geometry_mm"]["start"]:
                raise ValueError(f"Physics replay differs from the starting labellar geometry at sample {i}")
            command = row["neural_motor"]["proboscis"]
            body.set_proboscis(previous_extension if causal else command)
            previous_extension = command
            if pitch:
                body.set_aim(0.0, row["applied_neck_pitch_rad"], 0.0)
            body.set_labellar_abduction(row["labella"]["motor_activation"])
            food = row["food_mm"]
            uninterrupted_surface = i in checked and labellar_surface_wet(surfaces, food, radius, height)
            uninterrupted_inlet = (
                uninterrupted_surface and i in inlet_windows and inlet_contacts_liquid(inlet, food, radius, height)
            )

            def inspect_step(center=food, check_inlet=i in inlet_windows):
                nonlocal uninterrupted_surface, uninterrupted_inlet
                original_step()
                if uninterrupted_surface:
                    uninterrupted_surface = labellar_surface_wet(body.labellar_contact_geometry(), center, radius, height)
                if check_inlet and uninterrupted_inlet:
                    uninterrupted_inlet = uninterrupted_surface and inlet_contacts_liquid(
                        body.labellar_inlet_geometry(), center, radius, height,
                    )

            if i in checked:
                with patch.object(body.sim, "step", inspect_step):
                    body.advance(dt, tuple(row["drive"]))
            else:
                body.advance(dt, tuple(row["drive"]))
            seen = body.observe()
            if (
                not np.allclose(seen.position_mm, row["position_mm"], rtol=0.0, atol=1e-8)
                or not math.isclose(seen.yaw_rad, row["yaw_rad"], rel_tol=0.0, abs_tol=1e-8)
                or body.labellar_contact_geometry() != logged["labellar_surfaces_mm"]["end"]
                or body.labellar_inlet_geometry() != logged["inlet_geometry_mm"]["end"]
            ):
                raise ValueError(f"Physics replay differs from the recorded trajectory or mouth geometry at sample {i}")
            if i in surface_windows and not uninterrupted_surface:
                output["interrupted_surface_windows_s"].append(row["input_time_s"])
            if i in inlet_windows and not uninterrupted_inlet:
                output["interrupted_inlet_fill_windows_s"].append(row["input_time_s"])
            output["replayed_body_windows"] += 1
        output["physics_step_s"] = body.timestep
    return output


def audit_confirmation_transport(registration, root):
    """Cross-check the held-out native benchmark against source-attributed swallowing."""
    from brain_food_benchmark import ARMS, NATIVE_CONFIRMATION, comparison, feeding_summary

    frozen = json.loads(registration.read_text(encoding="utf-8"))
    seeds = frozen["seeds"]
    if (
        frozen["endpoint"] != "eat-both"
        or seeds != list(NATIVE_CONFIRMATION)
        or frozen["minimum_active_meals"] != 9
        or any(
            config.get("connectome") != "malecns-v1.0"
            or not config.get("neural_control")
            or not config.get("native_pharyngeal_transport")
            for config in frozen["settings"].values()
        )
    ):
        raise ValueError("Physical confirmation requires the registered native two-serving matrix with live transport")

    registered = feeding_summary(registration, root)
    outcomes = {arm: {} for arm in ARMS}
    problems = {}
    for arm, scored in registered["results"].items():
        for seed, trial in scored.items():
            label = f"{arm}-{seed}"
            try:
                physical = audit_live(root / label)
            except (KeyError, ValueError, FileNotFoundError) as exc:
                problems[label] = str(exc)
                continue
            per_serving = [0, 0]
            for bout in physical["bouts"]:
                if bout["transport_verified"]:
                    per_serving[bout["serving"]] += 1
            config = frozen["settings"][label]
            portion = config["food_meals_per_patch"]
            credited = all(time is not None for time in trial["servings_finished_s"]) and per_serving == [portion, portion]
            continuity = None
            if credited and config.get("native_labellar_surface_contact") and config.get("native_labellar_inlet"):
                try:
                    continuity = audit_contact_physics(root / label, physical["bouts"])
                except (KeyError, ValueError, FileNotFoundError) as exc:
                    problems[label] = str(exc)
                    continue
                credited = not (continuity["interrupted_surface_windows_s"] or continuity["interrupted_inlet_fill_windows_s"])
            outcomes[arm][seed] = {
                "both_servings_physically_verified": credited,
                "transport_verified_bouts_by_serving": per_serving,
                "swallowed_by_serving": physical["swallowed_by_serving"],
            }
            if continuity is not None:
                outcomes[arm][seed]["contact_at_physics_cadence"] = continuity

    report = {
        "registered_benchmark_passed": registered.get("passed"),
        "pending": registered["pending"],
        "physical_audit_problems": problems,
        "physical_outcomes": outcomes,
    }
    if any(registered["pending"].values()) or problems:
        return report

    satisfied = {
        arm: [outcomes[arm][seed]["both_servings_physically_verified"] for seed in seeds]
        for arm in ARMS
    }
    counts = {arm: sum(values) for arm, values in satisfied.items()}
    paired = {arm: comparison(satisfied["active"], satisfied[arm]) for arm in ARMS[1:]}
    report.update(
        physically_verified_trials=counts,
        physical_paired=paired,
        passed=(
            registered["passed"]
            and counts["active"] >= frozen["minimum_active_meals"]
            and all(result["p_value"] < 0.05 for result in paired.values())
        ),
    )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", nargs="+", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--audit-live", action="store_true", help="Audit live transport by serving.")
    mode.add_argument("--audit-contact-physics", action="store_true", help="Replay contact between reported samples.")
    mode.add_argument(
        "--audit-confirmation", metavar="REGISTRATION", type=Path,
        help="Audit physical ingestion across one registered native confirmation run directory.",
    )
    mode.add_argument(
        "--include-published-leading",
        action="store_true",
        help="Include the recorded, published MaleCNS MN12V match in the offline replay.",
    )
    parser.add_argument(
        "--spike-activation-ms", type=float, nargs="+", default=(),
        help="Replay exact motor times with the given assumed muscle activation durations.",
    )
    args = parser.parse_args()
    if args.spike_activation_ms and (
        args.audit_live or args.audit_contact_physics or args.audit_confirmation
        or any(not math.isfinite(value) or value <= 0 for value in args.spike_activation_ms)
    ):
        parser.error("Spike activation durations must be positive, finite and used only in offline replay")
    if args.audit_confirmation:
        if len(args.folders) != 1:
            parser.error("Provide one run directory with --audit-confirmation")
        print(json.dumps(audit_confirmation_transport(args.audit_confirmation, args.folders[0]), indent=2))
        return
    for folder in args.folders:
        if args.audit_contact_physics:
            result = audit_contact_physics(folder)
        elif args.audit_live:
            result = audit_live(folder)
        else:
            result = replay(folder, include_published_leading=args.include_published_leading,
                            spike_activation_s=[value / 1000 for value in args.spike_activation_ms])
        print(json.dumps({"trial": folder.name, **result}))


if __name__ == "__main__":
    main()
