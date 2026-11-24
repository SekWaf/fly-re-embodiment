"""Behavior tests for the simulated MCU boundary; no physical devices are opened."""

import json
import math
import tempfile
import unittest
from pathlib import Path

from fly_reembodiment.hardware import (
    Command,
    CommandError,
    HardwareState,
    SimulatedHardware,
    decode_command,
    decode_status,
    encode_command,
    encode_status,
    load_hardware_config,
)

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "hardware.toml"


class Clock:
    def __init__(self):
        self.now = 10.0

    def __call__(self):
        return self.now


class HardwareTests(unittest.TestCase):
    def setUp(self):
        self.config = load_hardware_config(CONFIG)
        self.clock = Clock()
        self.device = SimulatedHardware(self.config, clock=self.clock)

    def frame(self, sequence, kind, **kwargs):
        return encode_command(Command(sequence=sequence, kind=kind, **kwargs), self.config)

    def arm(self):
        return self.device.receive(self.frame(1, "arm"))

    def test_startup_is_disarmed_and_rejects_position_command(self):
        self.assertEqual(self.device.snapshot().state, HardwareState.DISARMED)
        self.assertFalse(self.device.snapshot().outputs_enabled)
        with self.assertRaises(CommandError):
            self.device.receive(self.frame(1, "position", positions=self.config.neutral))
        self.assertEqual(self.device.snapshot().last_sequence, -1)

    def test_explicit_arm_then_position_roundtrips_eighteen_targets(self):
        self.assertTrue(self.arm().outputs_enabled)
        target = list(self.config.neutral)
        target[0] = 0.2
        self.clock.now += 0.1
        command = self.frame(2, "position", positions=target)
        self.assertEqual(decode_command(command, self.config).positions, tuple(target))
        result = self.device.receive(command)
        self.assertEqual(result.positions, tuple(target))
        self.assertFalse(result.physical_actuation)
        self.assertEqual(decode_status(encode_status(result), self.config), result)

    def test_watchdog_uses_local_receive_time_not_future_host_timestamp(self):
        self.device.receive(self.frame(1, "arm", host_time_s=1e30))
        self.clock.now += self.config.watchdog_s
        status = self.device.tick()
        self.assertEqual(status.state, HardwareState.FAILSAFE)
        self.assertFalse(status.outputs_enabled)

    def test_valid_positions_refresh_watchdog_but_do_not_clear_latch(self):
        self.arm()
        self.clock.now += self.config.watchdog_s * 0.75
        self.device.receive(self.frame(2, "position", positions=self.config.neutral))
        self.clock.now += self.config.watchdog_s * 0.75
        self.assertEqual(self.device.tick().state, HardwareState.ARMED)
        self.clock.now += self.config.watchdog_s
        with self.assertRaises(CommandError):
            self.device.receive(self.frame(3, "position", positions=self.config.neutral))
        self.assertEqual(self.device.snapshot().state, HardwareState.FAILSAFE)

    def test_out_of_order_and_duplicate_commands_do_not_refresh_watchdog(self):
        self.arm()
        self.clock.now += self.config.watchdog_s * 0.8
        for seq in (1, 0):
            with self.assertRaises(CommandError):
                self.device.receive(self.frame(seq, "position", positions=self.config.neutral))
        self.clock.now += self.config.watchdog_s * 0.21
        self.assertEqual(self.device.tick().state, HardwareState.FAILSAFE)
        self.assertEqual(self.device.snapshot().last_sequence, 1)

    def test_invalid_position_cannot_refresh_watchdog_or_change_target(self):
        self.arm()
        self.clock.now += self.config.watchdog_s * 0.8
        raw = json.loads(self.frame(2, "position", positions=self.config.neutral))
        raw["positions"][0] = 99
        with self.assertRaises(CommandError):
            self.device.receive((json.dumps(raw) + "\n").encode())
        self.assertEqual(self.device.snapshot().positions, self.config.neutral)
        self.clock.now += self.config.watchdog_s * 0.21
        self.assertEqual(self.device.tick().state, HardwareState.FAILSAFE)

    def test_nonfinite_values_rejected_by_encoder_and_decoder(self):
        for value in (math.nan, math.inf, -math.inf):
            positions = list(self.config.neutral)
            positions[0] = value
            with self.subTest(value=value):
                with self.assertRaises(CommandError):
                    self.frame(1, "position", positions=positions)
                raw = {
                    "version": 1,
                    "sequence": 1,
                    "kind": "position",
                    "host_time_s": 0.0,
                    "positions": positions,
                    "reset_confirmed": False,
                }
                with self.assertRaises(CommandError):
                    decode_command((json.dumps(raw) + "\n").encode(), self.config)

    def test_strict_schema_and_framing(self):
        base = json.loads(self.frame(1, "arm"))
        bad = [
            dict(base, version=True),
            dict(base, version=2),
            dict(base, sequence=-1),
            dict(base, sequence=1.5),
            dict(base, sequence=True),
            dict(base, kind="unknown"),
            dict(base, host_time_s=-1),
            dict(base, extra=1),
            dict(base, reset_confirmed="true"),
            dict(base, positions=[0] * 18),
        ]
        for raw in bad:
            with self.subTest(raw=raw), self.assertRaises(CommandError):
                decode_command((json.dumps(raw) + "\n").encode(), self.config)
        for raw in (
            b"{}",
            b"{}\n{}\n",
            b"x" * 5000 + b"\n",
            b"[]\n",
            b'{"version":1,"version":1}\n',
            b"\xff\n",
        ):
            with self.subTest(raw=raw[:40]), self.assertRaises(CommandError):
                decode_command(raw, self.config)

    def test_joint_limits_are_checked_instead_of_silently_clamped(self):
        for index, joint in enumerate(self.config.joints):
            for value in (joint.minimum - 0.01, joint.maximum + 0.01):
                positions = list(self.config.neutral)
                positions[index] = value
                with self.assertRaises(CommandError):
                    self.frame(1, "position", positions=positions)
        with self.assertRaises(CommandError):
            self.frame(1, "position", positions=[0.0] * 17)

    def test_watchdog_reset_requires_acknowledgment_then_separate_arm(self):
        self.arm()
        self.clock.now += 1
        self.device.tick()
        for kind in ("arm", "disarm", "reset"):
            with self.assertRaises(CommandError):
                self.device.receive(self.frame(2, kind))
        status = self.device.receive(self.frame(2, "reset", reset_confirmed=True))
        self.assertEqual(status.state, HardwareState.DISARMED)
        self.assertFalse(status.outputs_enabled)
        self.assertTrue(self.device.receive(self.frame(3, "arm")).outputs_enabled)

    def test_estop_is_latched_and_cannot_reset_while_pressed(self):
        self.arm()
        self.device.set_estop(True)
        self.assertEqual(self.device.snapshot().state, HardwareState.ESTOP)
        self.assertFalse(self.device.snapshot().outputs_enabled)
        with self.assertRaises(CommandError):
            self.device.receive(self.frame(2, "reset", reset_confirmed=True))
        self.device.set_estop(False)
        self.assertEqual(self.device.snapshot().state, HardwareState.ESTOP)
        with self.assertRaises(CommandError):
            self.device.receive(self.frame(2, "arm"))
        self.device.receive(self.frame(2, "reset", reset_confirmed=True))
        self.assertEqual(self.device.snapshot().state, HardwareState.DISARMED)

    def test_remote_estop_latches_without_physical_input(self):
        self.arm()
        self.assertEqual(self.device.receive(self.frame(2, "estop")).state, HardwareState.ESTOP)
        self.assertFalse(self.device.snapshot().outputs_enabled)

    def test_shutdown_is_terminal_and_preserves_last_target_without_moving(self):
        self.arm()
        before = self.device.snapshot().positions
        status = self.device.shutdown()
        self.assertEqual(status.state, HardwareState.SHUTDOWN)
        self.assertFalse(status.outputs_enabled)
        self.assertEqual(status.positions, before)
        with self.assertRaises(CommandError):
            self.device.receive(self.frame(2, "arm"))
        self.device.set_estop(True)
        self.assertEqual(self.device.snapshot().state, HardwareState.SHUTDOWN)

    def test_joint_calibration_converts_radians_without_wrapping(self):
        left, right = self.config.joints[0], self.config.joints[9]
        self.assertEqual(left.to_ticks(0.5), 2374)
        self.assertEqual(right.to_ticks(0.5), 1722)
        self.assertAlmostEqual(left.from_ticks(2374), 0.5000777369, places=8)
        with self.assertRaises(CommandError):
            left.to_ticks(10.0)

    def test_config_rejects_duplicate_servo_ids_and_unbounded_timeout(self):
        original = CONFIG.read_text()
        for altered in (
            original.replace("servo_id = 2\n", "servo_id = 1\n", 1),
            original.replace("watchdog_s = 0.2", "watchdog_s = inf"),
        ):
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "hardware.toml"
                path.write_text(altered, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_hardware_config(path)

    def test_status_decoder_rejects_impossible_enabled_disarmed_report(self):
        raw = json.loads(encode_status(self.device.snapshot()))
        raw["outputs_enabled"] = True
        with self.assertRaises(CommandError):
            decode_status((json.dumps(raw) + "\n").encode(), self.config)

    def test_invalid_local_clock_cannot_leave_device_armed(self):
        self.arm()
        self.clock.now = math.nan
        with self.assertRaises(CommandError):
            self.device.tick()
        self.clock.now = 10.01
        self.assertEqual(self.device.snapshot().state, HardwareState.FAILSAFE)
        self.assertFalse(self.device.snapshot().outputs_enabled)

    def test_configuration_boolean_is_not_a_protocol_version(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "hardware.toml"
            path.write_text(
                CONFIG.read_text(encoding="utf-8").replace("version = 1", "version = true"),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                load_hardware_config(path)

    def test_estop_input_is_remembered_even_when_clock_is_invalid(self):
        self.arm()
        self.clock.now = math.nan
        with self.assertRaises(CommandError):
            self.device.set_estop(True)
        self.clock.now = 10.01
        status = self.device.snapshot()
        self.assertTrue(status.estop_input)
        self.assertEqual(status.state, HardwareState.ESTOP)
        with self.assertRaises(CommandError):
            self.device.receive(self.frame(2, "reset", reset_confirmed=True))

    def test_clock_regression_cannot_weaken_estop_latch(self):
        self.arm()
        self.device.set_estop(True)
        self.clock.now = 5.0
        status = self.device.tick()
        self.assertEqual(status.state, HardwareState.ESTOP)
        self.assertEqual(decode_status(encode_status(status), self.config), status)


if __name__ == "__main__":
    unittest.main()
