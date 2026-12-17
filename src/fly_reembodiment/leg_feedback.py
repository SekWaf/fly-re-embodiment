"""Adapt completed FlyGym steps to the frozen MaleCNS leg encoder."""

import numpy as np

from .leg_senses import CLASSES, LEG_NAMES, LegSample, bind_cells, encode_window
from .pipeline import Provenance

SIDES = ("left", "right")
TARGETS = ("DNa02", "AN03A008", "AN04B003")


class LegSampler:
    def __init__(self, body):
        import mujoco
        from flygym.anatomy import BodySegment

        self.model = model = body.sim.mj_model
        self.data = body.sim.mj_data
        self.geometry = mujoco.MjData(model)
        self.kinematics = mujoco.mj_kinematics
        dofs = {dof.name: dof for dof in body.fly.get_jointdofs_order()}
        self.knees = np.array([
            model.joint(body.fly.jointdof_to_mjcfjoint[
                dofs[f"{leg}_trochanterfemur-{leg}_tibia-pitch"]
            ].name).id for leg in LEG_NAMES
        ])
        self.velocities = model.jnt_dofadr[self.knees]
        self.links = np.array([
            [model.body(f"{body.fly.name}/{leg}_{segment}").id for leg in LEG_NAMES]
            for segment in ("trochanterfemur", "tibia", "tarsus1")
        ])
        self.front_tarsi = {
            model.geom(geom.name).id: leg
            for leg in ("lf", "rf")
            for segment in range(1, 6)
            for geom in body.fly.bodyseg_to_mjcfgeom[BodySegment(f"{leg}_tarsus{segment}")]
        }
        self.ground = {model.geom(geom.name).id for geom in body.sim.world.ground_geoms}
        self.contacts = set()

    def record_contact(self):
        # These are the constraints used by the just-completed MuJoCo substep.
        for contact in self.data.contact:
            if contact.exclude or contact.efc_address < 0:
                continue
            if contact.geom1 in self.ground:
                leg = self.front_tarsi.get(contact.geom2)
            elif contact.geom2 in self.ground:
                leg = self.front_tarsi.get(contact.geom1)
            else:
                continue
            if leg is not None:
                self.contacts.add(leg)

    def samples(self):
        # mj_step leaves transforms from before integration. Refresh only geometry
        # on scratch data to pair the included angle with the completed qvel.
        data = self.geometry
        data.qpos[:] = self.data.qpos
        self.kinematics(self.model, data)
        hip, knee, ankle = data.xpos[self.links]
        femur, tibia = hip - knee, ankle - knee
        cross = np.cross(femur, tibia)
        norm = np.linalg.norm(cross, axis=1)
        angle = np.degrees(np.arctan2(norm, np.sum(femur * tibia, axis=1)))
        # Projection of the named pitch axis onto the angle's signed normal.
        projection = np.divide(
            np.sum(cross * data.xaxis[self.knees], axis=1), norm,
            out=np.zeros_like(norm), where=norm > 0,
        )
        rate = np.degrees(projection * self.data.qvel[self.velocities])
        samples = {
            leg: LegSample(float(a), float(v), leg in self.contacts)
            for leg, a, v in zip(LEG_NAMES, angle, rate, strict=True)
        }
        self.contacts.clear()
        return samples


class LegMechanosensation:
    name = "leg_mechanosensation"
    provenance = Provenance(
        "stand-in", "FlyGym FeTi angle, signed rate and prior-window front tarsus contact. "
        "Measured claw shape and bristle train with borrowed scales and subtype assumptions.",
        "docs/tracks/leg-senses-PLAN.md",
    )

    def __init__(self, bindings):
        self.bindings = bindings
        self.history = {}
        self.samples = None

    def sample_body(self, body):
        self.samples = body.leg_samples()

    def stimulus(self, ctx):
        if self.samples is None:
            self.sample_body(ctx.body)
        rates, self.history = encode_window(self.bindings, self.samples, self.history, enabled=True)
        return rates

    def row(self):
        return {}

    def reset(self):
        # A food-source change is not a trial boundary for the legs.
        pass


class LegSpikeMonitor:
    name = "leg_spike_monitor"
    provenance = Provenance("brain", "Bilateral spike counts for mapped leg afferents and relays.")

    def __init__(self, annotations, bindings=None):
        bindings = bind_cells(annotations) if bindings is None else bindings
        self.groups = {
            **{
                name: [tuple(cell for leg in LEG_NAMES if leg.startswith(side[0])
                             for typ in types for cell in bindings[leg][typ]) for side in SIDES]
                for name, types in CLASSES.items()
            },
            **{
                name: [tuple(annotations.index[annotations.type.eq(name) & annotations.side.eq(side)])
                       for side in SIDES]
                for name in TARGETS
            },
        }
        self.readout_ids = list(dict.fromkeys(
            cell for sides in self.groups.values() for cells in sides for cell in cells
        ))
        self.reset()

    def counts(self, spikes):
        return {name: [sum(spikes[cell] for cell in cells) for cells in sides]
                for name, sides in self.groups.items()}

    def read(self, rates, ctx):
        self.spikes = self.counts(ctx.spike_counts)
        return {}

    def row(self):
        return {"leg_spikes": self.spikes}

    def reset(self):
        self.spikes = {}
