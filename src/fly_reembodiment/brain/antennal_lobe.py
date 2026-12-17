"""Connection-row masks for antennal-lobe (AL) experiments: calibrations and diagnostics.

Each mask is a boolean array in connectivity-file row order, for use with
``FlyWireBrain.scale_all_weights``. Nothing here changes the data on disk, and no
runtime configuration uses these masks; they are recorded model variants.

Groups come from the pinned FlyWire annotation table (hash-checked):

- receptor neurons: ``cell_type`` starting with ``ORN_``;
- AL local and relay neurons: ``cell_class`` ``ALLN`` and ``ALPN``;
- AL excitatory feedback: excitatory rows from a local or relay neuron onto any AL
  neuron (receptor, local or relay), plus receptor-to-receptor excitation. The
  feedforward receptor output and all inhibition are not in this group.
"""

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from .symmetry import ANNOTATIONS, ANNOTATIONS_SHA256

AL_LOCAL_CLASSES = ("ALLN", "ALPN")
SIGN_BY_TRANSMITTER = {"acetylcholine": 1, "gaba": -1, "glutamate": -1}


def load_annotations(dataset_path: Path, annotations_path: Path = ANNOTATIONS) -> pd.DataFrame:
    """The pinned annotation table, restricted to neurons in the dataset, by root ID."""
    digest = hashlib.sha256(Path(annotations_path).read_bytes()).hexdigest()
    if digest != ANNOTATIONS_SHA256:
        raise ValueError(f"Annotation table hash mismatch: {digest}")
    ids = pd.read_csv(Path(dataset_path) / "2025_Completeness_783.csv", dtype=str).iloc[:, 0]
    table = pd.read_csv(annotations_path, sep="\t", dtype=str).set_index("root_id")
    return table[table.index.isin(set(ids))]


def load_rows(dataset_path: Path) -> pd.DataFrame:
    """Presynaptic and postsynaptic root IDs (strings) and source sign, per row."""
    rows = pd.read_parquet(
        Path(dataset_path) / "2025_Connectivity_783.parquet",
        columns=["Presynaptic_ID", "Postsynaptic_ID", "Excitatory", "Connectivity"],
    ).reset_index(drop=True)  # the file stores its own pandas index; use row positions
    return pd.DataFrame(
        {
            "pre": rows.Presynaptic_ID.astype(str),
            "post": rows.Postsynaptic_ID.astype(str),
            "excitatory": rows.Excitatory.to_numpy() > 0,
            "synapses": rows.Connectivity.to_numpy(),
        }
    )


def receptor_ids(table: pd.DataFrame) -> set[str]:
    return set(table.index[table.cell_type.fillna("").str.startswith("ORN_")])


# Antenna sense cells whose spikes start in the antenna and whose axon terminals sit in the
# antennal lobe: smell (ORN), humidity (HRN, sacculus) and temperature (TRN, arista).
ANTENNA_SENSOR_PREFIXES = ("ORN_", "HRN_", "TRN_")


def antenna_sensor_ids(table: pd.DataFrame) -> set[str]:
    return set(table.index[table.cell_type.fillna("").str.startswith(ANTENNA_SENSOR_PREFIXES)])


def from_receptors(rows: pd.DataFrame, table: pd.DataFrame) -> np.ndarray:
    """Rows whose presynaptic neuron is an olfactory receptor neuron."""
    return rows.pre.isin(receptor_ids(table)).to_numpy()


def excitatory_feedback(rows: pd.DataFrame, table: pd.DataFrame) -> np.ndarray:
    """Excitatory AL-internal rows other than the feedforward receptor output."""
    local = set(table.index[table.cell_class.isin(AL_LOCAL_CLASSES)])
    orns = receptor_ids(table)
    onto_al = rows.post.isin(local | orns).to_numpy()
    pre_local = rows.pre.isin(local).to_numpy()
    orn_to_orn = rows.pre.isin(orns).to_numpy() & rows.post.isin(orns).to_numpy()
    return rows.excitatory.to_numpy() & onto_al & (pre_local | orn_to_orn)


def glomerulus(cell_type: pd.Series) -> np.ndarray:
    """Glomerulus of a uniglomerular relay type ("DM1_lPN" -> "DM1"); "" otherwise."""
    s = cell_type.fillna("")
    name = s.str.split("_", n=1).str[0]
    multiglomerular = s.str.startswith("M_") | name.str.contains("+", regex=False)
    return np.where(multiglomerular, "", name)


def measured_exclusions(rows: pd.DataFrame, table: pd.DataFrame) -> dict[str, np.ndarray]:
    """Excitatory chemical rows that, by measurement, are not fast excitation in the fly.

    - local_to_relay: excitatory local neurons excite relay neurons through gap
      junctions, not chemical release (Yaksi & Wilson 2010, PMC2954501: abolished
      by a gap-junction mutation, not weakened by Cd2+ or mecamylamine). The model has
      no gap junctions, so this lateral excitation is absent, not replaced.
    - relay_to_relay_other_glomerulus: relay neurons of different glomeruli are not
      coupled (Kazama & Wilson 2009, PMC2751859); same-glomerulus and
      multiglomerular relay connections stay.
    - onto_receptors: receptor neuron spikes start in the antenna; synapses onto their
      axon terminals in the brain act presynaptically (GABA-mediated presynaptic
      inhibition, Olsen & Wilson 2008, Nature). Excitation onto terminals has
      no measured spiking effect, so it is removed; inhibition onto them stays as the
      model's stand-in for presynaptic inhibition. This one is an assumption.
      It covers every antenna sense cell with terminals here: smell, humidity and
      temperature receptor cells (owner 2026-12-06, "Yes, change it": without it the
      humidity/temperature cells fired 57-97 Hz from brain-side excitation alone).
    """
    kind = table.cell_class.fillna("")
    sensors = antenna_sensor_ids(table)
    exc = rows.excitatory.to_numpy()
    pre_class = rows.pre.map(kind).fillna("").to_numpy()
    post_class = rows.post.map(kind).fillna("").to_numpy()
    relay = (pre_class == "ALPN") & (post_class == "ALPN")
    glom = pd.Series(glomerulus(table.cell_type), index=table.index)
    pre_glom = rows.pre.map(glom).fillna("").to_numpy()
    post_glom = rows.post.map(glom).fillna("").to_numpy()
    return {
        "local_to_relay": exc & (pre_class == "ALLN") & (post_class == "ALPN"),
        "relay_to_relay_other_glomerulus": exc
        & relay
        & (pre_glom != "")
        & (post_glom != "")
        & (pre_glom != post_glom),
        "onto_receptors": exc & rows.post.isin(sensors).to_numpy(),
    }


VARIANTS = ("source", "measured", "cut")


def variant_factors(
    rows: pd.DataFrame,
    table: pd.DataFrame,
    variant: str,
    receptor_factor: float = 1.0,
    feedback_scale: float = 1.0,
) -> tuple[np.ndarray, dict]:
    """One weight factor per row for an AL variant and receptor output factor, and a report.

    ``source`` keeps the AL as in the data; ``measured`` removes ``measured_exclusions``;
    ``cut`` (diagnostic) removes all ``excitatory_feedback``. Every receptor neuron's
    output is multiplied by ``receptor_factor``, and the excitatory feedback rows that
    remain by ``feedback_scale`` (a fitted value, not a measurement).
    """
    if variant not in VARIANTS:
        raise ValueError(f"antennal-lobe variant must be one of {VARIANTS}")
    if not np.isfinite(receptor_factor) or receptor_factor <= 0:
        raise ValueError("receptor_factor must be finite and positive")
    if not np.isfinite(feedback_scale) or feedback_scale < 0:
        raise ValueError("feedback_scale must be finite and nonnegative")
    if variant == "measured":
        masks = measured_exclusions(rows, table)
    elif variant == "cut":
        masks = {"excitatory_feedback": excitatory_feedback(rows, table)}
    else:
        masks = {}
    factors = np.where(from_receptors(rows, table), receptor_factor, 1.0)
    if feedback_scale != 1.0:
        factors[excitatory_feedback(rows, table)] *= feedback_scale
    for mask in masks.values():
        factors[mask] = 0.0
    report = {
        "variant": variant,
        "receptor_factor": receptor_factor,
        "feedback_scale": feedback_scale,
        "removed_rows": {name: int(m.sum()) for name, m in masks.items()},
    }
    return factors, report


def resign_local(rows: pd.DataFrame, table: pd.DataFrame) -> np.ndarray:
    """Rows from AL local neurons whose annotated transmitter gives the other sign."""
    local = table.cell_class == "ALLN"
    wanted = table.top_nt[local].map(SIGN_BY_TRANSMITTER).dropna()
    target = rows.pre.map(wanted).to_numpy(dtype=float)
    source = np.where(rows.excitatory.to_numpy(), 1.0, -1.0)
    return ~np.isnan(target) & (target != source)


def gap_junction_pairs(rows: pd.DataFrame, table: pd.DataFrame):
    """Electrical coupling between excitatory local neurons and relay neurons.

    Measured: excitatory local neurons (eLNs) excite relay neurons (PNs) through gap junctions,
    not chemical release (Yaksi & Wilson 2010). Where the connectome has chemical excitation
    from an eLN onto a PN it marks a contact between the two, so the junction pattern is those
    pairs, with the synapse count as the relative size of the contact. The absolute strength
    (per synapse) is not measured and is set by the caller. Returns ``(pairs, synapses)``,
    one entry per eLN-PN pair, the eLN first.
    """
    mask = measured_exclusions(rows, table)["local_to_relay"]
    sub = rows[mask].groupby(["pre", "post"], as_index=False).synapses.sum()
    pairs = list(zip(sub.pre, sub.post, strict=True))
    return pairs, sub.synapses.to_numpy(dtype=float)


def gap_junction_strengths(rows: pd.DataFrame, table: pd.DataFrame, total: float):
    """``gap_junction_pairs`` with strengths (in leak conductances) set so that no neuron's
    summed coupling exceeds ``total``: pair strength = total x synapses / the larger of its
    two ends' synapse sums. Coupling a neuron to hundreds of silent partners would otherwise
    shunt it, which no real cell does at this size (the absolute strength is hand-set)."""
    pairs, synapses = gap_junction_pairs(rows, table)
    pre = pd.Series([p[0] for p in pairs])
    post = pd.Series([p[1] for p in pairs])
    s = pd.Series(synapses)
    by_pre = s.groupby(pre).transform("sum").to_numpy()
    by_post = s.groupby(post).transform("sum").to_numpy()
    return pairs, total * synapses / np.maximum(by_pre, by_post)
