# Leg-sugar to proboscis route: FlyWire root ID lookup (2026-11-29)

Result: NO exact FlyWire (v783) root IDs found for any neuron on the route. Nothing below is a confirmed match.

## What the preprint says (Tastekin et al. 2025, bioRxiv 10.1101/2025.08.25.671814, full text read via bioRxiv page)
- Leg sugar GRN LgLG4 connects to Bract neurons in two hops via the cholinergic ascending neuron AN01B004 (Fig 9B). AN01B004 also feeds Sink/Synch (S&S) directly and Foxglove (GABAergic, suppresses forward walking).
- Bract II -> Sink and Synch -> Roundup -> MN9 (rostrum protraction). Bluebell (induces stopping) is reached from DNg103 via cholinergic AN01B004 and GABAergic GNG250.
- AN05B106 connects LgLG4 to MN11D (Fig S14B) and CEM (S14C).
- No synapse counts in the text (only in the figures); no root IDs; no supplementary tables or Codex/GitHub links found in the text. The supplementary-material page was rate-limited (HTTP 429) and not read. Names are written as maleCNS names; other neurons in the paper get a FAFB-FlyWire AN_ name, but AN01B004 does not.

## Matching attempts
- Our flywire_annotations.tsv: no cell_type, hemibrain_type, synonyms or matching_notes contain AN01B004, AN05B106, Bract, Sink, Synch, Roundup, Foxglove, Bluebell, GNG250 or MN9. (Only 3 AN types have synonyms, all Lillvis/Cachero names.) These names are newer than the v783 table.
- Sturner, Brooks 2025 Nature (PMC12222017) data: GitHub flyconnectome/2023neckconnective. Its MANC file (file 11) and FANC/MANC match table (combined_annotations.tsv) list AN01B004 (6 MANC bodyids: 101563, 12866, 12577, 12600, 12809, 12940) and AN05B106 (13588, 14442) with FANC matches, but the FAFB AN file (file 8) has no MANC type names, and file 12 (AN identification, codex name column) does not include either type. So the published FAFB<->MANC link for these two types is not in that repo.
- Unverified inference only: DNg103 (L 720575940635179871, R 720575940606866377, GABA) sends its strongest cholinergic AN output to AN_GNG_30 (R 720575940632648868, 14 synapses; L 720575940655014049, 7). AN_GNG_30 also receives heavy labellar sugar-GRN input (245 / 93 synapses). This is consistent with, but does not show, AN01B004; its other partners (CB0051, CB0881, CB0872) do not clearly match Bract. Treat AN01B004 = AN_GNG_30 as a guess (low confidence), not a match.
- Bract, Sink, Synch, Roundup, Foxglove, Bluebell, GNG250, MN9: not matched. (Table motor class includes CEM, MN10 but MN9/MN11D are not named in it.)
- AN01B004 -> Bract II synapse counts: not given in the text; figure only.

## Not tried / next
Codex (codex.flywire.ai, JS app, needs browser) cell-type pages; bioRxiv supplementary page; Fig 9 / S14 images (hold the weights and possibly IDs); the male CNS / BANC type tables.

## Downloaded files (all in C:\Users\chese\.cache\fly-reembodiment\data\leg-sugar-route\, from https://raw.githubusercontent.com/flyconnectome/2023neckconnective/main/)
- Supplemental_file8_FAFB_ANs_SAs.tsv (Supplemental_files/..., 319,062 bytes)
- Supplemental_file11_MANC_ANs.tsv (Supplemental_files/..., 212,119 bytes)
- Supplemental_file12_AN_identification.tsv (Supplemental_files/..., 931 bytes)
- combined_annotations.tsv (Rint/..., 1,355,491 bytes)
