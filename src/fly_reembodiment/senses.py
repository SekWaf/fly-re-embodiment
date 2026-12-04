"""Vision and taste input for the whole-brain food scene (hand-made encoders).

Neuron identities come from ``configs/circuits/senses_v783.json`` (real FlyWire
v783 IDs, see ``scripts/build_senses_manifest.py``). How light and taste become
spike rates is hand-made and stated here:

* Vision: FlyGym renders each compound eye as 721 ommatidia. Two encoders:
  - bands (2026-11-23): the ommatidia of an eye are split into the same number of
    elevation bands as the photoreceptors (equal counts, top first); every photoreceptor
    in a band is driven at ``vision_rate_max_hz * mean brightness`` of that band;
  - per ommatidium (``eye_map``, 2026-11-26): every photoreceptor is driven at
    ``vision_rate_max_hz * brightness`` of its own ommatidium, from
    configs/circuits/eye_map_v783.json (scripts/build_eye_map.py).
  Ocellar photoreceptors get the top band of both eyes (the ocelli face upward).
  - lamina, sign-corrected (``lamina``, 2026-11-26): real photoreceptors release histamine,
    which inhibits L1-L3 (the model's transmitter labels call most of them excitatory), and
    real L1-L3 are graded cells with a resting level that rises when light dims. So the
    photoreceptors (compound eye and ocelli) are left silent, and every L1-L3 is driven at
    ``lamina_rest_hz * clip(1 + lamina_gain * (B_eye - B) / B_eye, 0, 2)``: B is the
    brightness it sees (its R1-6 inputs' ommatidia, weighted by synapses), B_eye the eye's
    mean. Rest rate and gain are hand-set.
  - Native MaleCNS uses mapped lamina columns and the positive part of the same
    dark contrast. Its approximation maps uniform illumination to zero drive.
    The temporal option filters each mapped facet using a lamina-specific response.
* Taste: while the fly is on food, every sugar and water taste neuron is driven
  at ``taste_rate_hz``; otherwise they receive no input.
"""

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

SENSES = ("smell", "vision", "taste")
LAMINA_FLASH_FILTERS = (
    Path(__file__).resolve().parents[2] / "configs/circuits/native_lamina_flash_filters.json"
)


def validate_senses(senses) -> tuple[str, ...]:
    senses = tuple(senses)
    unknown = set(senses) - set(SENSES)
    if unknown or "smell" not in senses or len(set(senses)) != len(senses):
        raise ValueError(f"senses must include smell and come from {SENSES}; got {senses}")
    return senses


def ommatidium_bands(id_map: np.ndarray, bands: int) -> np.ndarray:
    """Band index (0 = top) for each ommatidium, from its mean image row; equal counts."""
    count = int(id_map.max())
    rows, _ = np.nonzero(id_map)
    ids = id_map[id_map > 0] - 1
    centre = np.bincount(ids, weights=rows, minlength=count) / np.bincount(ids, minlength=count)
    order = np.argsort(centre, kind="stable")
    band = np.empty(count, dtype=int)
    for index, chunk in enumerate(np.array_split(order, bands)):
        band[chunk] = index
    return band


class LaminaTemporalFilter:
    """Causal local-contrast filters for the mapped native L1, L2 and L3 cells."""

    def __init__(self, types: tuple[str, ...]):
        if not types or set(types) - {"L1", "L2", "L3"}:
            raise ValueError("Temporal lamina needs mapped L1, L2 or L3 cells")
        data = json.loads(LAMINA_FLASH_FILTERS.read_text(encoding="utf-8"))
        self.dt_s = float(data["sampling_s"])
        self.size = len(types)
        kinds = np.asarray(types)
        self._channels = [
            (np.flatnonzero(kinds == name), np.array(bank["dark"]), np.array(bank["light"]))
            for name, bank in data["kernels"].items()
            if name in types
        ]
        self._lags = np.arange(max((len(dark) for _, dark, _ in self._channels), default=1))
        self._l3 = np.flatnonzero(kinds == "L3")
        self._l3_alpha = -math.expm1(-self.dt_s / float(data["l3_tau_s"]))
        self._history = None
        self._l3_level = None
        self._head = 0

    def step(self, contrast: np.ndarray, dt_s: float | None) -> np.ndarray:
        if dt_s is None or not math.isclose(dt_s, self.dt_s, rel_tol=0, abs_tol=1e-10):
            raise ValueError("Temporal lamina requires 20 ms coupling")
        sample = np.clip(contrast, -1.0, 1.0)
        if sample.shape != (self.size,):
            raise ValueError("Temporal lamina contrast must match the mapped cells")
        if self._history is None:
            self._history = np.tile(sample, (len(self._lags), 1))
            self._l3_level = sample[self._l3].copy()
        self._history[self._head] = sample
        lagged = (self._head - self._lags) % len(self._lags)
        self._head = (self._head + 1) % len(self._lags)

        response = np.empty(self.size)
        for ids, dark, light in self._channels:
            values = self._history[np.ix_(lagged[: len(dark)], ids)]
            response[ids] = (
                np.einsum("k,ki->i", dark, np.maximum(values, 0.0))
                + np.einsum("k,ki->i", light, np.maximum(-values, 0.0))
            )
        self._l3_level += self._l3_alpha * (sample[self._l3] - self._l3_level)
        response[self._l3] = self._l3_level
        return response


@dataclass
class ExtraSenses:
    manifest: dict
    senses: tuple[str, ...]
    ommatidium_band: np.ndarray | None = None
    vision_rate_max_hz: float = 50.0
    taste_rate_hz: float = 100.0
    eye_light: list = field(default_factory=lambda: [[], []])  # per eye, per band, 0..1
    taste_on: bool = False
    eye_map: dict | None = None  # photoreceptor id -> [eye "left"/"right", ommatidium index]
    lamina: dict | None = None  # L1-L3 id -> [eye, [[ommatidium, synapses], ...]]
    lamina_rest_hz: float = 30.0
    lamina_gain: float = 1.0
    lamina_contrast_only: bool = False
    lamina_temporal_types: tuple[str, ...] = ()

    def __post_init__(self):
        self.senses = validate_senses(self.senses)
        for value in (self.vision_rate_max_hz, self.taste_rate_hz):
            if not math.isfinite(value) or value <= 0:
                raise ValueError("Sense rates must be finite and positive")
        if "vision" in self.senses:
            bands = self.manifest["vision"]["bands"]
            if self.ommatidium_band is None or self.ommatidium_band.max() + 1 != bands:
                raise ValueError("Vision needs an ommatidium band map with matching bands")
            if self.eye_map is not None:
                self._map_ids = list(self.eye_map)
                self._map_eye = np.array(
                    [0 if self.eye_map[i][0] == "left" else 1 for i in self._map_ids]
                )
                self._map_omm = np.array([int(self.eye_map[i][1]) for i in self._map_ids])
            if self.lamina is not None:
                self._lam_ids = list(self.lamina)
                if self.lamina_temporal_types:
                    if len(self.lamina_temporal_types) != len(self._lam_ids):
                        raise ValueError("Temporal lamina types must align with the mapped cells")
                    self._lamina_temporal = LaminaTemporalFilter(self.lamina_temporal_types)
                self._lam_eye = np.array(
                    [0 if self.lamina[i][0] == "left" else 1 for i in self._lam_ids]
                )
                count = len(self.ommatidium_band)
                facets = [self.lamina[i][1] for i in self._lam_ids]
                self._lam_facet = None
                if facets and all(len(f) == 1 and 0 < float(f[0][1]) < math.inf for f in facets):
                    self._lam_facet = np.array([int(f[0][0]) for f in facets])
                    if (self._lam_facet >= count).any() or (self._lam_facet < -count).any():
                        raise IndexError("Lamina ommatidium index is outside the eye")
                else:
                    self._lam_w = np.zeros((len(self._lam_ids), count))
                    for row, points in enumerate(facets):
                        for o, w in points:
                            self._lam_w[row, int(o)] += float(w)
                    total = self._lam_w.sum(1, keepdims=True)
                    if (total <= 0).any():
                        raise ValueError("Every lamina cell needs at least one ommatidium")
                    self._lam_w /= total

    @property
    def vision(self) -> bool:
        return "vision" in self.senses

    @property
    def taste(self) -> bool:
        return "taste" in self.senses

    def encode(
        self, readouts: np.ndarray | None, eating: bool, *, dt_s: float | None = None
    ) -> dict[str, float]:
        """Poisson rates for this coupling window. ``readouts``: (2 eyes, 721, 2)."""
        rates: dict[str, float] = {}
        if self.vision:
            if readouts is None or readouts.shape[0] != 2:
                raise ValueError("Vision needs ommatidia readouts for two eyes")
            brightness = np.clip(np.asarray(readouts, float).max(axis=2), 0.0, 1.0)
            bands = self.manifest["vision"]["bands"]
            light = [
                [float(brightness[eye, self.ommatidium_band == b].mean()) for b in range(bands)]
                for eye in (0, 1)
            ]
            if self.lamina is not None:
                eye_mean = brightness.mean(axis=1)
                facets = getattr(self, "_lam_facet", None)
                seen = (
                    brightness[self._lam_eye, facets]
                    if facets is not None
                    else (self._lam_w * brightness[self._lam_eye]).sum(1)
                )
                ref = eye_mean[self._lam_eye]
                contrast = np.divide(ref - seen, ref, out=np.zeros_like(seen), where=ref > 0)
                if self.lamina_temporal_types:
                    contrast = self._lamina_temporal.step(contrast, dt_s)
                baseline = 0.0 if self.lamina_contrast_only else 1.0
                values = self.lamina_rest_hz * np.clip(
                    baseline + self.lamina_gain * contrast, 0, 1 + baseline
                )
                silent = [
                    i
                    for side in self.manifest["vision"]["eye_ids"].values()
                    for b in side
                    for i in b
                ]
                silent += self.manifest["vision"]["ocellar_ids"]
                rates.update(dict.fromkeys(silent, 0.0))
                rates.update(zip(self._lam_ids, values.tolist(), strict=True))
                self.eye_light = light
            elif self.eye_map is None:
                for eye, side in enumerate(("left", "right")):
                    for band, ids in enumerate(self.manifest["vision"]["eye_ids"][side]):
                        rates.update(dict.fromkeys(ids, self.vision_rate_max_hz * light[eye][band]))
            else:
                values = self.vision_rate_max_hz * brightness[self._map_eye, self._map_omm]
                rates.update(zip(self._map_ids, values.tolist(), strict=True))
            if self.lamina is None:
                sky = (light[0][0] + light[1][0]) / 2
                rates.update(
                    dict.fromkeys(
                        self.manifest["vision"]["ocellar_ids"], self.vision_rate_max_hz * sky
                    )
                )
                self.eye_light = light
        if self.taste:
            self.taste_on = bool(eating)
            rate = self.taste_rate_hz if eating else 0.0
            taste = self.manifest["taste"]
            rates.update(dict.fromkeys(taste["sugar_ids"] + taste["water_ids"], rate))
        return rates


# Johnston's organ wind zones (Yorozu et al. 2009 Nature, PMC2755041, Fig. 4): frontal
# wind excites zone E on both antennae, wind from behind zone C; wind from the side
# excites zone C on the windward antenna and zone E on the other one.
MEASURED_WIND_AXIS_DEG = 22.0  # Normal to the resting arista, Suver et al. 2019, Figure 2.
JO_WIND_ZONES = {
    "C": ("JO-CA1", "JO-CA2", "JO-CL", "JO-CM"),
    "E": (
        "JO-ED1",
        "JO-ED2_a",
        "JO-ED2_b",
        "JO-ED2_c",
        "JO-EV1",
        "JO-EV2",
        "JO-EV3",
        "JO-EV4",
        "JO-EV5",
        "JO-EV6",
    ),
}


def jo_wind_ids(table) -> dict:
    """{(zone, side): sorted root IDs} from the FlyWire annotation table."""
    return {
        (zone, side): sorted(table.index[table.cell_type.isin(types) & (table.side == side)])
        for zone, types in JO_WIND_ZONES.items()
        for side in ("left", "right")
    }


@dataclass
class WindSense:
    """Wind felt by the antennae, as Johnston's organ zone C/E rates (hand-made encoder).

    ``bearing`` = direction the wind comes from relative to the heading (radians, + =
    from the left). Each antenna has a preferred axis toward the other side, with
    opposite signs on the left and right. For ``s = cos(bearing - axis)``, zone E fires at
    ``rate_hz * max(0, s)``, zone C at ``rate_hz * max(0, -s)``. This reproduces the four
    directions Yorozu et al. 2009 report (front: E both; behind: C both; from the left:
    C left and E right); the cosine shape between them and the rate are hand-set.
    """

    ids: dict
    rate_hz: float = 110.0
    last_hz: dict = field(default_factory=dict)
    axis_deg: float = 45.0

    def __post_init__(self):
        if not (math.isfinite(self.rate_hz) and self.rate_hz >= 0):
            raise ValueError("wind rate must be finite and nonnegative")
        if not (math.isfinite(self.axis_deg) and 0 < self.axis_deg < 90):
            raise ValueError("wind axis must be finite and between 0 and 90 degrees")
        for key in (("C", "left"), ("C", "right"), ("E", "left"), ("E", "right")):
            if not self.ids.get(key):
                raise ValueError(f"no Johnston's organ zone {key[0]} neurons on the {key[1]}")

    def rates(self, bearing_rad: float) -> dict:
        out = {}
        offset = math.radians(self.axis_deg)
        for side, axis in (("left", -offset), ("right", offset)):
            s = math.cos(bearing_rad - axis)
            out["E", side] = self.rate_hz * max(0.0, s)
            out["C", side] = self.rate_hz * max(0.0, -s)
        return out

    def stimulus(self, upwind_rad: float, yaw_rad: float) -> dict:
        """Poisson rates by root ID for wind coming from ``upwind_rad`` (world frame)."""
        return self.stimulus_from_bearing(upwind_rad - yaw_rad)

    def stimulus_from_bearing(self, bearing_rad: float, magnitude: float = 1.0) -> dict:
        """Drive each zone from the direction and magnitude projected into its plane."""
        rates = {key: hz * magnitude for key, hz in self.rates(bearing_rad).items()}
        self.last_hz = {f"{z} {s}": round(r, 2) for (z, s), r in rates.items()}
        stimulus = {}
        for key, rate in rates.items():
            stimulus.update(dict.fromkeys(self.ids[key], rate))
        return stimulus


def merge_rates(*stimuli: dict) -> dict:
    """Combine Poisson stimuli; a neuron driven by several gets the highest rate."""
    out: dict = {}
    for stimulus in stimuli:
        for key, rate in stimulus.items():
            out[key] = max(rate, out.get(key, 0.0))
    return out
