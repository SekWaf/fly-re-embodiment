"""Body-independent MaleCNS leg input for the held-still replay assay."""

from dataclasses import dataclass

import numpy as np

LEG_NAMES = ("lf", "lm", "lh", "rf", "rm", "rh")
LEG_BY_NERVE = {
    "ProLN": "f", "ProAN": "f", "VProN": "f", "DProN": "f",
    "MesoLN": "m", "MetaLN": "h",
}
CLASSES = {
    "hook": ("SNpp39", "SNpp41"),
    "claw": ("SNpp50", "SNpp51"),
    "club": ("SNpp40", "SNpp47", "SNpp56", "SNpp57", "SNpp60"),
    "touch": ("SNta29",),
}
DRIVEN_TYPES = {cell_type: name for name, types in CLASSES.items() for cell_type in types}
LEG_MECHANOSENSATION = False  # Assay opt-in only, per docs/tracks/leg-senses-PLAN.md.
WINDOW_MS = 20  # Existing brain coupling window, fixed by the PLAN.

# BORROWED threshold: Dallmann et al. (2025), Extended Data Fig. 2 calcium fit.
MOVEMENT_DEG_S = 50.0
# BORROWED hook floor (0 Hz) and active rate: Zill (1985), locust FeCO, Figs. 7–8.
HOOK_HZ = 50.0
# BORROWED club floor (0 Hz) and active rate: DiCaprio et al. (2002), stick-insect FeCO, Fig. 1.
CLUB_HZ = 21.0
# BORROWED claw floor (0 Hz) and cap: Matheson, ch. 3 Fig. 1C, locust tonic FeCO.
CLAW_HZ = 40.0
# MEASURED 50-ms bins from Tuthill & Wilson (2016), Fig. 3C femur bristle raster,
# via answer-E-legcurves.md. BORROWED rest (0 Hz) and transfer to SNta29.
TOUCH_BIN_MS = 50
TOUCH_HZ = (280.0, 60.0, 40.0, 20.0, 40.0, 20.0, 20.0, 20.0, 20.0, 20.0)

# MEASURED shape, digitized from Mamiya et al. (2018), Fig. 5D thick mean lines.
# https://faculty.washington.edu/tuthill/docs/mamiya_2018.pdf#page=9
# Read line centers at the listed degrees and rounded to 0.01 of the plotted
# normalized scale. Outside each curve's plotted interval hold its nearest
# endpoint (left red ~15–180°, left black ~15–170°, right blue ~15–180°,
# right black ~30–180°). Columns: degrees, flexion-preferring after flexion
# (red) and extension (left black), extension-preferring after flexion
# (right black) and extension (blue).
CLAW_CURVE = np.array([
    (15, 0.95, 0.93, 0.10, 0.07),
    (30, 0.79, 0.75, 0.10, 0.07),
    (45, 0.55, 0.38, 0.08, 0.03),
    (60, 0.34, 0.17, 0.05, 0.02),
    (72, 0.20, 0.08, 0.03, 0.01),
    (90, 0.05, 0.03, 0.03, 0.02),
    (108, 0.01, 0.03, 0.03, 0.08),
    (120, 0.02, 0.04, 0.07, 0.20),
    (135, 0.02, 0.08, 0.26, 0.44),
    (150, 0.05, 0.12, 0.59, 0.75),
    (162, 0.08, 0.17, 0.83, 0.94),
    (166, 0.08, 0.19, 0.88, 0.95),
    (170, 0.07, 0.19, 0.86, 0.92),
    (180, 0.10, 0.19, 0.84, 0.86),
])


@dataclass(frozen=True)
class LegSample:
    angle_deg: float
    rate_deg_s: float
    tarsus_contact: bool = False


@dataclass(frozen=True)
class LegHistory:
    direction: int = 0
    contact_ms: int | None = None


def bind_cells(annotations):
    """Return leg -> exact MaleCNS type -> tuple of body IDs."""
    groups = {leg: {typ: [] for typ in DRIVEN_TYPES} for leg in LEG_NAMES}
    candidates = annotations.loc[
        annotations.type.isin(DRIVEN_TYPES)
        & annotations.superclass.eq("vnc_sensory")
        & annotations.rootSide.isin(("L", "R"))
        & annotations.entryNerve.isin(LEG_BY_NERVE),
        ["type", "rootSide", "entryNerve"],
    ]
    for cell_id, typ, side, nerve in candidates.itertuples():
        leg = side.lower() + LEG_BY_NERVE[nerve]
        if typ != "SNta29" or leg.endswith("f"):
            groups[leg][typ].append(str(cell_id))
    return {leg: {typ: tuple(ids) for typ, ids in groups[leg].items()} for leg in LEG_NAMES}


def _touch_rate(start_ms):
    """Average the measured rectangular bins across the 20-ms brain window."""
    end_ms = start_ms + WINDOW_MS
    spike_ms_hz = sum(
        hz * max(0, min(end_ms, (i + 1) * TOUCH_BIN_MS) - max(start_ms, i * TOUCH_BIN_MS))
        for i, hz in enumerate(TOUCH_HZ)
    )
    return spike_ms_hz / WINDOW_MS


def encode_window(bindings, samples, history=None, *, enabled=LEG_MECHANOSENSATION, classes=CLASSES):
    """Return (positive Hz by cell, next history), with no mutation or random draws.

    Samples and history are keyed by leg. Start a measured contact with no prior
    contact age. A caller can supply prehistory for an already planted foot.
    """
    if not enabled:
        return {}, {}
    history = {} if history is None else history
    rates, next_history = {}, {}
    for leg, sample in samples.items():
        previous = history.get(leg, LegHistory())
        speed = sample.rate_deg_s
        direction = 1 if speed > 0 else -1 if speed < 0 else previous.direction
        front_contact = leg.endswith("f") and sample.tarsus_contact
        contact_ms = (previous.contact_ms or 0) if front_contact else None
        next_history[leg] = LegHistory(direction, None if contact_ms is None else contact_ms + WINDOW_MS)

        # BORROWED claw preferences: antagonist wiring in docs/tracks/brain-food-benchmark.md.
        # The transfer to all six legs is UNVERIFIED. Average branches for unknown history.
        claw = np.array([np.interp(sample.angle_deg, CLAW_CURVE[:, 0], CLAW_CURVE[:, col])
                         for col in range(1, 5)]).reshape(2, 2)
        claw_hz = CLAW_HZ * (claw[:, (direction + 1) // 2] if direction else claw.mean(axis=1))
        by_type = {
            # BORROWED signs: wiring inference in the PLAN, UNVERIFIED physiologically.
            "SNpp39": HOOK_HZ if speed > MOVEMENT_DEG_S else 0.0,
            "SNpp41": HOOK_HZ if -speed > MOVEMENT_DEG_S else 0.0,
            "SNpp50": float(claw_hz[0]),
            "SNpp51": float(claw_hz[1]),
            **dict.fromkeys(CLASSES["club"], CLUB_HZ if abs(speed) > MOVEMENT_DEG_S else 0.0),
            "SNta29": _touch_rate(contact_ms) if contact_ms is not None else 0.0,
        }
        for typ, hz in by_type.items():
            if hz > 0 and DRIVEN_TYPES[typ] in classes:
                rates.update(dict.fromkeys(bindings[leg][typ], hz))
    return rates, next_history
