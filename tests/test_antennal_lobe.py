import numpy as np
import pandas as pd

from fly_reembodiment.brain import antennal_lobe as al
from fly_reembodiment.brain import malecns

# Synthetic neurons and rows, not biological data.
TABLE = pd.DataFrame(
    {
        "cell_class": ["olfactory", "olfactory", "ALLN", "ALLN", "ALPN", "ALPN", "ALPN", "LHLN"],
        "cell_type": [
            "ORN_DM1",
            "ORN_VA2",
            "lLN1_bc",
            "lLN2F_a",
            "DM1_lPN",
            "VA2_adPN",
            "M_l2PNl20",
            "LHAV1",
        ],
        "top_nt": ["acetylcholine", "acetylcholine", "acetylcholine", "acetylcholine"]
        + ["acetylcholine"] * 3
        + ["gaba"],
    },
    index=["orn1", "orn2", "eln", "iln", "pn_dm1", "pn_va2", "pn_multi", "lhn"],
)
EDGES = [
    ("orn1", "pn_dm1", 1),  # feedforward receptor output
    ("orn1", "orn2", 1),  # receptor to receptor
    ("eln", "pn_dm1", 1),  # local to relay, excitatory
    ("iln", "pn_dm1", -1),  # local to relay, inhibitory
    ("eln", "iln", 1),  # local to local
    ("eln", "orn1", 1),  # onto receptor terminal, excitatory
    ("iln", "orn1", -1),  # onto receptor terminal, inhibitory
    ("pn_dm1", "pn_va2", 1),  # relay, different glomeruli
    ("pn_dm1", "pn_dm1", 1),  # relay, same glomerulus
    ("pn_multi", "pn_va2", 1),  # multiglomerular relay
    ("pn_dm1", "lhn", 1),  # leaves the antennal lobe
]
ROWS = pd.DataFrame(
    {
        "pre": [e[0] for e in EDGES],
        "post": [e[1] for e in EDGES],
        "excitatory": [e[2] > 0 for e in EDGES],
        "synapses": [10] * len(EDGES),
    }
)


def selected(mask):
    return [f"{a}>{b}" for (a, b, _), m in zip(EDGES, mask, strict=True) if m]


def test_excitatory_feedback_keeps_receptor_output_and_inhibition():
    assert selected(al.excitatory_feedback(ROWS, TABLE)) == [
        "orn1>orn2",
        "eln>pn_dm1",
        "eln>iln",
        "eln>orn1",
        "pn_dm1>pn_va2",
        "pn_dm1>pn_dm1",
        "pn_multi>pn_va2",
    ]


def test_measured_exclusions_remove_only_the_measured_cases():
    masks = al.measured_exclusions(ROWS, TABLE)
    assert selected(masks["local_to_relay"]) == ["eln>pn_dm1"]
    assert selected(masks["relay_to_relay_other_glomerulus"]) == ["pn_dm1>pn_va2"]
    assert selected(masks["onto_receptors"]) == ["orn1>orn2", "eln>orn1"]


def test_receptor_rows_and_glomerulus_names():
    assert selected(al.from_receptors(ROWS, TABLE)) == ["orn1>pn_dm1", "orn1>orn2"]
    names = al.glomerulus(pd.Series(["DM1_lPN", "M_l2PNl20", None, "VA2_adPN", "VP1m+VP5_ilPN"]))
    assert names.tolist() == ["DM1", "", "", "VA2", ""]


def test_measured_calibration_preserves_relays_with_explicit_multiple_glomeruli():
    table = TABLE.copy()
    table.loc["pn_multi", "cell_type"] = "DM1+VA2_ilPN"
    removed = al.measured_exclusions(ROWS, table)["relay_to_relay_other_glomerulus"]
    assert selected(removed) == ["pn_dm1>pn_va2"]


def test_resign_local_flips_only_local_neurons_that_disagree():
    assert selected(al.resign_local(ROWS, TABLE)) == ["iln>pn_dm1", "iln>orn1"]


def test_variant_factors_scale_receptors_and_remove_the_named_rows():
    factors, report = al.variant_factors(ROWS, TABLE, "cut", 0.5)
    assert dict(zip(selected([True] * len(EDGES)), factors.tolist(), strict=True)) == {
        "orn1>pn_dm1": 0.5,
        "orn1>orn2": 0.0,
        "eln>pn_dm1": 0.0,
        "iln>pn_dm1": 1.0,
        "eln>iln": 0.0,
        "eln>orn1": 0.0,
        "iln>orn1": 1.0,
        "pn_dm1>pn_va2": 0.0,
        "pn_dm1>pn_dm1": 0.0,
        "pn_multi>pn_va2": 0.0,
        "pn_dm1>lhn": 1.0,
    }
    assert report["removed_rows"] == {"excitatory_feedback": 7}
    measured, _ = al.variant_factors(ROWS, TABLE, "measured")
    assert selected(measured == 0) == ["orn1>orn2", "eln>pn_dm1", "eln>orn1", "pn_dm1>pn_va2"]
    source, _ = al.variant_factors(ROWS, TABLE, "source")
    assert (source == 1).all()


def test_feedback_scale_multiplies_only_the_remaining_feedback():
    factors, report = al.variant_factors(ROWS, TABLE, "measured", 0.5, feedback_scale=0.1)
    by_row = dict(zip(selected([True] * len(EDGES)), factors.tolist(), strict=True))
    assert by_row["eln>iln"] == 0.1  # local to local: kept, scaled
    assert by_row["pn_dm1>pn_dm1"] == 0.1  # same glomerulus: kept, scaled
    assert by_row["eln>pn_dm1"] == 0.0  # measured exclusion
    assert by_row["orn1>orn2"] == 0.0  # onto receptors: excluded, not 0.05
    assert by_row["orn1>pn_dm1"] == 0.5  # feedforward receptor output
    assert by_row["iln>pn_dm1"] == 1.0  # inhibition untouched
    assert report["feedback_scale"] == 0.1


def test_malecns_calibrates_the_original_signed_edge_rows(monkeypatch):
    class Brain:
        def scale_weight_rows(self, rows, factors, *, label):
            self.factors = np.ones(len(ROWS))
            self.factors[rows] = factors

        def add_gap_junctions(self, pairs, strengths, *, label):
            self.coupling = (pairs, strengths)

    table = TABLE.rename(columns={"cell_class": "class"})
    pre = table.index.get_indexer(ROWS.pre)
    post = table.index.get_indexer(ROWS.post)
    counts = ROWS.synapses.where(ROWS.excitatory, -ROWS.synapses).to_numpy()
    brain = Brain()
    monkeypatch.setattr(malecns, "EDGE_BLOCK_ROWS", 3)

    malecns._configure_antennal_lobe(
        brain,
        table,
        pre,
        post,
        counts,
        variant="measured",
        receptor_factor=0.5,
        feedback_scale=1.0,
        gap_total=4.0,
    )

    expected, _ = al.variant_factors(ROWS, TABLE, "measured", receptor_factor=0.5)
    assert brain.factors.tolist() == expected.tolist()
    pairs, strengths = brain.coupling
    assert pairs == [("eln", "pn_dm1")]
    assert strengths.tolist() == [4.0]
