"""Small field diagnostics, early/late. No CUDA."""

import os

os.environ.update(
    OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", NUMEXPR_NUM_THREADS="1"
)
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent


def main():
    table = pd.read_pickle("runs/new-approach/table_left_orns_even.pkl")
    typ = table.type.fillna("").to_numpy(str)
    side = table.side.to_numpy()
    sel = {
        k: np.flatnonzero(typ == k)
        for k in [
            "DNa02",
            "DNa01",
            "DNg97",
            "DNg100",
            "MN11D",
            "MN11V",
            "CvN7",
            "MN9",
            "MN6",
            "MN4a",
            "PFNa",
            "LAL138",
        ]
    }
    for name in sys.argv[1:]:
        for j, R in enumerate(np.load(HERE / f"{name}.fields.npy")):

            def pool(*ks, R=R):
                return R[np.concatenate([sel[k] for k in ks])].sum(0)

            def d(k, R=R):
                ix = sel[k]
                return R[ix[side[ix] == "left"]].mean(0) - R[ix[side[ix] == "right"]].mean(0)

            print(
                name,
                j,
                "global",
                np.round(R.mean(), 3),
                "saturation",
                np.unique(typ[R[:, 0] >= 199], return_counts=True)[1].sum(),
            )
            for k, v in {
                "yaw": 4 * d("DNa02") + d("DNa01"),
                "dn": pool("DNa02") / 2,
                "speed": pool("DNg97", "DNg100") * 7 / (4 * 6.296875),
                "ext": pool("MN9", "MN6", "MN4a"),
                "neck": pool("CvN7"),
                "pump": pool("MN11D", "MN11V"),
                "PFNa": d("PFNa"),
                "WL": pool("LAL138") / 2,
            }.items():
                print(k, " ".join(f"{x:.1f}" for x in v))
            if name == "30":
                print(pd.Series(typ[R[:, 0] >= 199]).value_counts().head(8).to_dict())


if __name__ == "__main__":
    main()
