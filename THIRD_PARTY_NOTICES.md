# Third-party attribution

The project does not vendor large connectome data, FlyGym meshes or neural engines.
Installed packages retain their distributed license files. Model equations and
parameter adaptation are attributed to Eon and Shiu; scientific citations and
dataset reuse terms are separately recorded in docs/UPSTREAM_AUDIT.md.

| Component | Version/source | License observed |
|---|---|---|
| Eon fly-brain source/data mirror | `a3db62f9436074e485c0278290c2164ed6150808` | GPL-2.0-or-later code; no inferred data relicensing |
| Shiu Drosophila brain model | `91bdd1e7dcf193f3e7ca5a8933497fcef63b7960` | MIT code |
| FlyGym | 2.1.0 / tag commit `ca65a510c2afe6ac61c51df4f274c8d190c2f95f` | Apache-2.0 |
| MuJoCo | 3.9.0 | Apache-2.0; bundled third-party notices retained by package |
| Brian2 | 2.10.1 | CeCILL-2.1 |
| BANC-project audit only | `e31a2e26b9937dca72e5ca1c1960df6454d76114` | CC BY 4.0 declared upstream |
| CadQuery, isolated mechanical design environment | 2.6.1 | Apache-2.0 in installed metadata |
| ROBOTIS X330 reference CAD/drawings | File hashes in `hardware/single_leg_v0/vendor/download_manifest.json` | Manufacturer rights retained; no explicit attachment redistribution license found |

Other dependency versions and artifact hashes are in `uv.lock`; their package
metadata, license texts and attribution obligations are not superseded here.
No Eon imitation controller, learned motor policy or reinforcement-learning
weights are included. The small circuit manifest contains original source IDs
and provenance, with one stale historical sensory root explicitly excluded.

The mechanical package has its own `hardware/single_leg_v0/uv.lock`. Manufacturer
assets and assemblies/previews incorporating them are local reference outputs,
excluded from Git; use `cad/fetch_vendor.py` to retrieve the pinned files.
The locally prepared design ZIP does not grant a redistribution license for
embedded manufacturer geometry. Custom source and parts remain separate.
