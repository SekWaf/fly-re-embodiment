#!/usr/bin/env python3
"""Outside-audit diagnostics for the left lean (plan: docs/tracks/lean-symmetry-PLAN.md).

Runs scripts/still_fly_smell_sides.py unchanged (same brain build, smell sense, seeds, arms,
replicate check) after applying ONE symmetric diagnostic to the brain or to the smell input.
Diagnostics only: nothing here changes a default, the data files or the model code.

    PYTHONPATH=src .venv/Scripts/python.exe scripts/lean_audit_run.py --diag balance \
        --manifest runs/hungry-pilot/active-24001/manifest.json --output runs/outside-audit/balance \
        --levels 0.17 --seeds 65 66 --arms none both left right --save-all

--diag values (comma-separated to combine):
  baseline          nothing changed
  balance           every two-sided cell type's left and right cells get the same mean input from
                    each presynaptic group (type; same/opposite/midline side; sign): rows rescaled
                    to the two sides' mean. Groups reaching one side only are kept as they are.
  balance_al        as balance, only rows whose receiving cell is a receptor or antennal-lobe cell
  balance_rest      as balance, only rows whose receiving cell is NOT a receptor/antennal-lobe cell
  balance_only:TYPE+TYPE  as balance, only rows whose receiving cell is one of these cell types
  drop_one_sided    input groups that reach a type's cells on one side only are switched off
  equal_receptors   for each receptor type the same number of cells is driven on each side
                    (the smaller side's count; the extra cells get no input, like the 409
                    receptor cells with no side label already do)
  silent_sensory    sense-organ cells that get no stimulus in this assay (every sensory cell that
                    is not a smell receptor) cannot fire
  silence:TYPE+TYPE switch these cell types off on both sides
  silence_left:TYPE+TYPE / silence_right:TYPE+TYPE   switch these cell types off on one side only
                    (mirrored pair of arms: which side's cells matter)
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))

AL_CLASSES = ("ALPN", "ALLN", "ALON", "ALIN")
MIRRORED = {"9000527409": "527409"}  # mirrored right CB0683 (malecns.mirror_missing_cells)


def extended_table(brain, dataset):
    """Annotations in the brain's neuron order, with the mirrored cell's row filled in."""
    from fly_reembodiment.brain import malecns

    table = malecns.annotations(dataset)
    extra = []
    for new, old in MIRRORED.items():
        if new in brain._index:
            row = table.loc[old].copy()
            row["side"] = {"left": "right", "right": "left"}[row["side"]]
            row.name = new
            extra.append(row)
    if extra:
        table = pd.concat([table, pd.DataFrame(extra)])
    return table.reindex(list(brain.neuron_ids))


def balance_factors(table, pre, post, w, *, balance=True, drop_one_sided=False, scope="all",
                    only_types=None):
    """One factor per connection row (see module docstring) and a report."""
    side = table.side.fillna("na").to_numpy(dtype=object)
    typed = table.type.notna().to_numpy()
    cls = table["class"].fillna("").to_numpy(dtype=object)
    label = np.where(typed, table.type.fillna("").to_numpy(dtype=object),
                     "untyped " + table.superclass.fillna("unknown").to_numpy(dtype=object) + " " + cls)
    code, names = pd.factorize(label)
    n_types = len(names)
    side_code = np.where(side == "left", 0, np.where(side == "right", 1, 2))
    receptor = np.array([str(x).startswith("ORN_") for x in label])
    in_al = receptor | np.isin(cls, AL_CLASSES)

    ps, qs = side_code[pre], side_code[post]
    lateral = (qs < 2) & typed[post] & (w != 0)
    if scope == "al":
        lateral &= in_al[post]
    elif scope == "rest":
        lateral &= ~in_al[post]
    if only_types is not None:
        missing = [x for x in only_types if x not in set(label)]
        if missing:
            raise ValueError(f"no cells of types {missing}")
        lateral &= np.isin(label, list(only_types))[post]
    rows = np.flatnonzero(lateral)
    relation = np.where(ps[rows] == qs[rows], 0, np.where(ps[rows] < 2, 1, 2))
    sign = (w[rows] > 0).astype(np.int64)
    key = ((code[post[rows]].astype(np.int64) * n_types + code[pre[rows]]) * 3 + relation) * 2 + sign
    uniq, inv = np.unique(key, return_inverse=True)
    strength = np.abs(w[rows])
    q_side = qs[rows]
    total = np.zeros((2, len(uniq)))
    for s in (0, 1):
        m = q_side == s
        total[s] = np.bincount(inv[m], weights=strength[m], minlength=len(uniq))
    members = np.zeros((2, n_types))
    for s in (0, 1):
        members[s] = np.bincount(code[typed & (side_code == s)], minlength=n_types)
    post_type = uniq // (n_types * 6)
    two_sided = (members[0][post_type] > 0) & (members[1][post_type] > 0)
    mean = np.divide(total, members[:, post_type], out=np.zeros_like(total), where=members[:, post_type] > 0)
    matched = two_sided & (mean[0] > 0) & (mean[1] > 0)
    one_sided = two_sided & ~matched
    target = (mean[0] + mean[1]) / 2
    group_factor = np.ones((2, len(uniq)))
    if balance:
        for s in (0, 1):
            group_factor[s] = np.where(matched, target / np.where(mean[s] > 0, mean[s], 1.0), 1.0)
    if drop_one_sided:
        group_factor[:, one_sided] = 0.0
    factors = np.ones(len(w))
    factors[rows] = group_factor[q_side, inv]
    report = {
        "rows": int(len(w)),
        "rows_in_scope": int(len(rows)),
        "rows_rescaled": int(np.sum(~np.isclose(factors, 1.0))),
        "strength_total": float(np.abs(w).sum()),
        "strength_in_matched_groups": float(strength[matched[inv]].sum()),
        "strength_in_one_sided_groups": float(strength[one_sided[inv]].sum()),
        "factor_percentiles_1_50_99": np.percentile(factors[rows], [1, 50, 99]).tolist() if len(rows) else [],
        "balance": balance, "drop_one_sided": drop_one_sided, "scope": scope,
        "only_types": list(only_types) if only_types is not None else None,
    }
    return factors, report


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--diag" not in argv:
        raise SystemExit("--diag is required (see module docstring)")
    k = argv.index("--diag")
    diags = argv[k + 1].split(",")
    del argv[k:k + 2]

    from fly_reembodiment import foraging
    from fly_reembodiment.orn import OrnSense

    make_brain = foraging.make_brain

    def diagnostic_brain(config, dataset, extra_readouts=()):
        import json

        brain, circuit = make_brain(config, dataset, extra_readouts)
        table = extended_table(brain, dataset)
        for d in diags:
            if d in ("baseline", "equal_receptors"):
                continue
            if d in ("balance", "balance_al", "balance_rest", "drop_one_sided") or d.startswith("balance_only:"):
                factors, report = balance_factors(
                    table, brain._pre, brain._post, brain._w,
                    balance=d != "drop_one_sided", drop_one_sided=d == "drop_one_sided",
                    scope={"balance_al": "al", "balance_rest": "rest"}.get(d, "all"),
                    only_types=d.split(":", 1)[1].split("+") if d.startswith("balance_only:") else None,
                )
                brain.scale_all_weights(factors, label=f"diagnostic {d}")
                print("DIAG", d, json.dumps(report), flush=True)
            elif d == "silent_sensory":
                kind = table.type.fillna("")
                ids = list(table.index[table.superclass.fillna("").str.contains("sensory")
                                       & ~kind.str.startswith("ORN_")])
                brain.silence(ids)
                print("DIAG silent_sensory: switched off", len(ids), "unstimulated sense-organ cells", flush=True)
            elif d.startswith(("silence:", "silence_left:", "silence_right:")):
                types = d.split(":", 1)[1].split("+")
                chosen = table.type.isin(types)
                if not d.startswith("silence:"):
                    chosen &= table.side == d.split(":", 1)[0].split("_")[1]
                ids = list(table.index[chosen])
                if not ids:
                    raise ValueError(f"no cells of types {types}")
                brain.silence(ids)
                print("DIAG", d.split(":", 1)[0], types, len(ids), "cells", flush=True)
            else:
                raise ValueError(f"unknown diagnostic {d!r}")
        return brain, circuit

    foraging.make_brain = diagnostic_brain

    if "equal_receptors" in diags:
        attach = OrnSense.attach

        def equal_attach(self, brain, body):
            attach(self, brain, body)
            rng = np.random.default_rng(20261206)
            dropped = {"left": 0, "right": 0}
            for i in range(len(self.types)):
                n = min(len(self.groups["left"][i]), len(self.groups["right"][i]))
                for side in ("left", "right"):
                    ids = self.groups[side][i]
                    if len(ids) > n:
                        keep = np.sort(rng.choice(len(ids), n, replace=False))
                        dropped[side] += len(ids) - n
                        self.groups[side][i] = ids[keep]
            driven = {s: int(sum(len(g) for g in self.groups[s])) for s in ("left", "right")}
            print("DIAG equal_receptors: driven cells", driven, "undriven extra", dropped, flush=True)

        OrnSense.attach = equal_attach

    import still_fly_smell_sides as base

    print("DIAG list:", diags, flush=True)
    return base.main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
