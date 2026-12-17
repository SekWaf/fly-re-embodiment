"""Persistent MaleCNS rate brain: receptor and effector ports, no navigator.

Uses the even-map v4 checkpoint convention. Rates are Hz throughout. Counts
for the oral readouts are *integrals* in spike equivalents, not sampled spikes.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import feeding, motor
from .brain.malecns import circuit
from .leg_senses import bind_cells
from .orn import OrnDynamics, type_responses
from .proboscis import NeckPitchReadout, ProboscisReadout
from .senses import JO_WIND_ZONES, WindSense

DT = 0.020
STEP = 0.005
SIDES = ("left", "right")
# de Bruyne males plus v4 fallback, exactly fit4.py
SPONT = {
    "DM1": 9,
    "VA2": 3,
    "V": 15,
    "DL1": 6,
    "DM4": 5,
    "DM5": 1,
    "DM2": 4,
    "VM5d": 8,
    "DL5": 14,
    "DA2": 3,
    "VA6": 9,
    "DM3": 2,
    "DC2": 14,
    "VA5": 6,
    "VM5v": 11,
    "VC4": 3,
}


class Ports:
    """One common sensor mask (including silent receptors) for fit, assay and walking."""

    def __init__(self, w, wind_hz=0.0):
        t = w.table
        self.typ = typ = t.type.fillna("").to_numpy(dtype=str)
        self.side = w.side
        self.index = t.index
        self.circuit = circuit(t)
        self.legs = bind_cells(t)
        self.orn = orn = np.flatnonzero(np.char.startswith(typ, "ORN_"))
        self.glom = [s[4:] for s in typ[orn]]
        acv = type_responses(
            json.loads(Path("configs/circuits/orn_responses_acv_v783.json").read_text())
        )
        sided = np.isin(w.side[orn], SIDES)
        self.rest = np.array([SPONT.get(g, 8.0) for g in self.glom]) * sided
        self.pattern = np.array([acv.get(g, 0.0) for g in self.glom]) * sided
        self.mask = [w.side[orn] == s for s in SIDES]
        ant = t.entryNerve.eq("AN").fillna(False).to_numpy(dtype=bool)
        self.antennal = ant[orn] & ant[w.twin[orn]] & sided
        self.jo = {
            (z, s): np.flatnonzero(np.isin(typ, types) & (w.side == s))
            for z, types in JO_WIND_ZONES.items()
            for s in SIDES
        }
        self.wind = WindSense({k: list(v) for k, v in self.jo.items()}, rate_hz=wind_hz)
        self.taste = {k: self.positions(v) for k, v in self.circuit["leg_sugar_ids"].items()}
        self.mouth = self.positions(self.circuit["sugar_ids"])
        self.mech = self.positions(
            [i for d in self.legs.values() for ids in d.values() for i in ids]
        )
        self.inputs = np.concatenate(
            [orn, *self.jo.values(), self.mouth, *self.taste.values(), self.mech]
        )
        if len(np.unique(self.inputs)) != len(self.inputs):
            raise ValueError("Overlapping receptor clamps")
        self.mech_pos = {t.index[i]: i for i in self.mech}
        self.groups = {}
        for j, s in enumerate(SIDES):
            for label, idx in [
                ("orn", orn),
                ("mouth", self.mouth),
                ("taste", np.concatenate(list(self.taste.values()))),
                ("legs", self.mech),
            ]:
                self.groups[label + "_" + s] = idx[w.side[idx] == s]
            for z in "CE":
                self.groups[z + "_" + s] = self.jo[z, s]
        self.reset()

    def positions(self, ids):
        p = self.index.get_indexer(ids)
        if len(p) == 0 or min(p) < 0:
            raise ValueError("Unmapped or absent cell")
        return p

    def reset(self):
        self.dynamics = [OrnDynamics(self.pattern[m]) for m in self.mask]

    def frame(
        self,
        smell=(0.0, 0.0),
        bearing=None,
        feet=(),
        mouth=False,
        *,
        dynamic=False,
        leg_hz=None,
        fictive=None,
    ):
        """Smell = two ACV fractions or, only for dynamic=True, raw puff concentrations.
        Bearing is sensory wind-from radians (left positive), None disconnects wind.
        """
        x = np.zeros(len(self.typ), np.float32)
        x[self.orn] = self.rest
        for j, (mask, value) in enumerate(zip(self.mask, smell, strict=True)):
            x[self.orn[mask]] += (
                self.dynamics[j].step(value, DT) if dynamic else value * self.pattern[mask]
            )
        if fictive is not None:
            x[self.orn[self.mask[SIDES.index(fictive)] & self.antennal]] += 30.0
        if bearing is not None:
            for k, hz in self.wind.rates(bearing).items():
                x[self.jo[k]] = hz
        for foot in feet:
            x[self.taste[foot]] = feeding.TARSAL_F5S_RATE_HZ
        if mouth:
            x[self.mouth] = feeding.LABELLAR_L8_RATE_HZ
        for cell, hz in (leg_hz or {}).items():
            x[self.mech_pos[cell]] = hz
        return np.maximum(x[self.inputs], 0.0)

    def audit(self, rates, expected, seconds=DT):
        """Check *returned* receptors, not merely the stimulus dictionary."""
        if not np.isfinite(rates).all() or not np.allclose(
            rates[self.inputs], expected, rtol=3e-5, atol=1e-5
        ):
            raise ValueError("Nonfinite activity or clamp delivery error")
        return {k: float(rates[i].sum(dtype=float) * seconds) for k, i in self.groups.items()}


class Stream:
    def __init__(self, model, ports):
        import torch

        self.model = model
        if model.dt != STEP:
            raise ValueError("Expected v4 integration step")
        self.ports = ports
        self.device = model.bias.device
        self.idx = torch.as_tensor(ports.inputs, device=self.device)
        self.zero = torch.zeros(model.n, 1, device=self.device)
        self.reset()

    def reset(self):
        self.voltage = None
        self.ports.reset()

    def step(self, frame, windows=1):
        import torch

        n = windows * round(DT / STEP)
        with torch.no_grad():
            rates, _, self.voltage = self.model(
                self.zero,
                n,
                clamp=(self.idx, torch.as_tensor(frame, device=self.device)[:, None]),
                avg_last=n,
                voltage=self.voltage,
                return_voltage=True,
            )
            r = rates[:, 0].cpu().numpy()
        return r, self.ports.audit(r, frame, DT * windows)


@dataclass(frozen=True)
class Counts:
    t: float
    spike_counts: dict
    dt: float = DT


@dataclass(frozen=True)
class Orders:
    drive: tuple = (0.0, 0.0)
    extension: float = 0.0
    pitch: float = 0.0
    eat: bool = False


class Effectors:
    """The only brain-to-body route. No location, smell, wind or contact arguments."""

    def __init__(self, p, calibration):
        c = p.circuit
        ids = {
            g: {s: list(p.index[(p.typ == g) & (p.side == s)]) for s in SIDES}
            for g in ("DNa01", "DNa02")
        }
        self.turn = motor.MeasuredSteeringReadout(c["steering_ids"], ids)
        self.speed = motor.WalkingCommandReadout.for_native(
            list(p.index[np.isin(p.typ, ["DNg97", "DNg100"])]), calibration
        )
        self.stationary = calibration["native_stationary_yaw_curve"]
        self.pump = feeding.FeedingReadout(
            c["pump_motor_ids"], feeding.PROBOSCIS_THRESHOLD, hold_s=0.0
        )
        self.proboscis = ProboscisReadout(c["proboscis_motor_ids"])
        self.neck = NeckPitchReadout(list(p.index[p.typ == "CvN7"]))
        self.ids = [
            i
            for part in (self.turn, self.speed, self.pump, self.proboscis, self.neck)
            for i in part.readout_ids
        ]
        self.idx = p.positions(self.ids)

    def decode(self, rates, t, *, cut_yaw=False):
        hz = dict(zip(self.ids, map(float, rates[self.idx])))
        ctx = Counts(t, {i: v * DT for i, v in hz.items()})
        delta = self.turn.read(hz, ctx)["turn_delta"]
        fwd = self.speed.read(hz, ctx)["forward"]
        drive = motor.reflected_turn_drive(fwd, delta, stationary_yaw_curve=self.stationary)
        if cut_yaw:
            drive = (sum(drive) / 2,) * 2
        return Orders(
            drive,
            self.proboscis.read(hz, ctx)["proboscis"],
            self.neck.read(hz, ctx)["neck_pitch_rad"],
            self.pump.read(hz, ctx)["eat"],
        )


def meal(applied, start_contact, end_contact):
    return bool(applied.eat and start_contact and end_contact)
