# ROBOTIS X330 vendor CAD and drawings

Downloaded and visually checked on 2026-10-12. Files in this directory are
unchanged vendor originals unless named `renders/`, `*_drawing.txt`, or
`verified_dimensions.json`. They are reference CAD, not locally certified
manufacturing drawings or evidence of a physical fit test.

## Source chain and reuse

The [official ROBOTIS drawing index](https://en.robotis.com/service/downloadpage.php?ca_id=70)
and [XC330-T288 e-Manual](https://emanual.robotis.com/docs/en/dxl/x/xc330-t288/)
provide the download IDs below. ROBOTIS's `download.php` pages redirect via their
own `call_url(...)` JavaScript to the Dropbox URLs recorded in
[download_manifest.json](download_manifest.json). Those redirected originals
were downloaded directly and checked for STEP/PDF magic, not inferred from
filenames. All five STEP files declare millimetre length units.

**Third-party rights are retained. Do not apply this repository's GPL to these
vendor originals.** The ROBOTIS website footer states CC BY 4.0 for website work,
but the downloaded STEP/PDF files contain no explicit per-file reuse license.
The scope of the website license for the linked CAD attachments has not been
established. These downloads are kept for engineering reference; redistribution,
modified CAD publishing and commercial reuse require checking ROBOTIS's terms.
Each drawing is explicitly marked **FOR REFERENCE ONLY** and **Nonescale**.
Dimensions below are read from callouts, never from pixel scaling.

| Local original | Official source | Bytes | SHA256 |
|---|---|---:|---|
| [x330_cad.step](x330_cad.step) | [ROBOTIS download 1987](https://www.robotis.com/service/download.php?no=1987) | 791,238 | `e2f7b060801a1d6a21f23bca2554f29a402f7d73b8498cb201c9e6adf3139eb6` |
| [x330_drawing.pdf](x330_drawing.pdf) | [ROBOTIS download 1986](https://www.robotis.com/service/download.php?no=1986) | 149,731 | `948b707cb26a64501c03fc45b1a9557b69a554dd5d6934f02e8e6f86cf2b46c2` |
| [hnx330-n101_cad.step](hnx330-n101_cad.step) | [ROBOTIS download 2164](https://www.robotis.com/service/download.php?no=2164) | 216,163 | `ba3b0cb98bc66ee69d3c57891c3c169f54e2e270ffc235427220c1d5dfa6b692` |
| [hnx330-n101_drawing.pdf](hnx330-n101_drawing.pdf) | [ROBOTIS download 2163](https://www.robotis.com/service/download.php?no=2163) | 196,067 | `41b69529bcc290f8ee3e3d7ae1270c15cccffb39b2d2e5439cd6ae618b520a36` |
| [fpx330-h101_cad.step](fpx330-h101_cad.step) | [ROBOTIS download 2017](https://www.robotis.com/service/download.php?no=2017) | 1,134,483 | `c284cc3a0d420c3ac8096ab4c74e8b3e01ec3379e5d565b409a3fea654170a21` |
| [fpx330-h101_drawing.pdf](fpx330-h101_drawing.pdf) | [ROBOTIS download 2016](https://www.robotis.com/service/download.php?no=2016) | 113,037 | `3a2fea7f8002adc2e7e76b3f170a72aec9309e2bf5f26ee63b769980c34e775a` |
| [fpx330-s101_cad.step](fpx330-s101_cad.step) | [ROBOTIS download 2021](https://www.robotis.com/service/download.php?no=2021) | 933,875 | `4ffee845a49fadf7b91862ebecee8debfe3801e7213f35bebc3d9007cc25300e` |
| [fpx330-s101_drawing.pdf](fpx330-s101_drawing.pdf) | [ROBOTIS download 2020](https://www.robotis.com/service/download.php?no=2020) | 86,902 | `177c5f3ea6803cd1f68dc1342c5ba6f687e3580eeb8c8d90f53b523e1606c357` |
| [fpx330-s102_cad.step](fpx330-s102_cad.step) | [ROBOTIS download 2025](https://www.robotis.com/service/download.php?no=2025) | 595,462 | `2a29d92d7a56bf977031191fdd14ec168bca6480632b2518cd4a879c70b5d904` |
| [fpx330-s102_drawing.pdf](fpx330-s102_drawing.pdf) | [ROBOTIS download 2024](https://www.robotis.com/service/download.php?no=2024) | 74,158 | `b9e4cfa2986fb362b83eac0ae385a1ef53b400ea7730a51802d59bad8f320f27` |

Source-page snapshots: `robotis_download_center.html`,
`xc330-t288_emanual.html`, and the three `fpx330-*_product.html` files. These are
unexecuted reference snapshots. `source_pages.json` records their URLs/hashes.
Renders were made with Poppler `pdftoppm -scale-to 2200 -png`; every PDF's complete
page was visually inspected. The companion text extractions are convenience
copies and do not replace the original drawings.

## Identity and purchasing distinctions

- **FPX330-H101 is a hinge frame, not an output horn.** Official SKU
  `903-0302-000`: [product page](https://en.robotis.com/shop_en/item.php?it_id=903-0302-000).
  The four-piece set contains four hinge frames, four idlers, four idler caps,
  eight BHS M2.6x6 TAP idler screws, twenty M2 nuts, twenty PHS M2x4 screws,
  and thirty-six PHS M2x4 TAP screws for fastening the horns.
- **FPX330-S101** is the longer side frame, SKU `903-0301-000`:
  [product page](https://en.robotis.com/shop_en/item.php?it_id=903-0301-000).
  **FPX330-S102** is the shorter side frame, SKU `903-0300-000`:
  [product page](https://en.robotis.com/shop_en/item.php?it_id=903-0300-000).
- **HNX330-N101** is the separately offered aluminum output horn. It has M2x0.4
  tapped holes; it must not be confused with the plastic horn/idler's 1.6 mm
  tapping pilot holes in the X330 drawing. Its figure specifies different center
  screws for XC330 and XL330; do not infer the screw from the external envelope.
- `x330_cad.step` is an assembly named `DC15_A01_DUMMY_ASSY_IDLE_ASM`. It includes
  identifiable front/back casing, horn, idler horn, idler cap, fasteners and
  connector parts. The included idler is therefore already available in this
  vendor assembly, not fabricated as a placeholder.

## Verified dimensions and hole patterns (mm)

### X330 assembly, drawing dated 28-May-20

- Main casing: front-view width **20**, height **34**, casing depth **23**.
  The shown plastic front horn protrudes **3** beyond the casing.
- Output shaft center is **9.5 below the casing top**, on the width symmetry
  line. Define a **drawing-derived front frame** with origin at the upper-left
  casing corner, x right, z down, shaft direction normal to that face: the axis
  is `(x,z)=(10,9.5)`. `x=10` is the midpoint inference from width 20 and drawing
  symmetry, not an extra dimension independently printed on the drawing.
- Four front casing attachment holes have center spacing **16 horizontal × 30
  vertical**. From the centered pattern and body dimensions, inferred coordinates
  in that same front frame are `(2,2), (18,2), (2,32), (18,32)`. These are distinct
  from the visible casing assembly screws. Use the official STEP to establish
  orientation/transforms when importing; this front frame is not claimed to be
  the STEP assembly's original coordinate system.
- Front horn and the shown rear idler are **diameter 16**, with **four diameter
  1.6 pilot holes** on **PCD diameter 12**, depth **3.0 maximum**, marked **M2
  tapping screw**. The four cardinal hole centers are at radius 6 relative to
  the shaft: `(±6,0),(0,±6)` in the face plane, rotated with horn angle.
- In the **X330 IDLER** assembly view the face-to-face outside span is **29**:
  **23 casing + 3 front + 3 rear**. This is a different envelope from the casing
  alone or a bare actuator without idler.
- Casing attachment details A/B show stepped diameter **2 / 1.6** features with
  lengths **3.5 (A)** and **4.5 (B)**. They do not specify that every screw may
  penetrate that far; use the complete section view and the correct frame screw.

### FPX330-H101, drawing dated Mar-19-21

- Inner clear span **29**, outer span **34.6**, total height **25**, top plate
  thickness **3**, plate width **20**.
- Top flange: **18 × diameter 2.05 through**, **4 × diameter 1.6 through**, center
  opening **diameter 8**, PCD references **12 and 16**. The drawing supplies
  additional **12, 9, 8, 6, 3** offsets. Do not treat every hole as a single
  equally spaced bolt circle; use the STEP geometry or original projection.
- Side flange: **4 × diameter 2.05 through** on **PCD 12** around a **diameter 6**
  opening, plus **3 × diameter 1.6 through**. Top three-hole row uses **6 mm**
  horizontal spacing; its center row is **10 mm** above the pivot opening center.
  The drawing does not directly label pivot-to-outside-top offset. No fabricated
  value for that missing offset is supplied here.

### FPX330-S101, drawing dated Mar-19-21

- Long side frame: overall plate length **34**, internal span **23**, external
  span **28.6**, height **7**. End attachment pair spacing **30**, diameter **2.05**,
  with its axis **5** from the shown outer top reference.
- Main face: **20 × diameter 2.05 through**, **4 × diameter 1.6 through**, two
  **diameter 8** center openings **15** apart, PCD references **12 and 16**.
  The original drawing/STEP defines the mixed pattern, including **9, 8, 3.5, 3**
  offsets; no simplified substitute pattern is asserted.

### FPX330-S102, drawing dated Mar-19-21

- Short side frame: overall plate length **20**, internal span **23**, external
  span **28.6**, height **7**, plate thickness **3**. End attachment pair spacing
  **16**, diameter **2.05**, axis **5** from the shown outer top reference;
  relief curve **diameter 16.6**.
- Main face: **12 × diameter 2.05 through**, **4 × diameter 1.6 through**, one
  **diameter 8** center opening, PCD references **12 and 16**; the drawing labels
  **9, 8 and 3** offsets. Preserve the actual mixed STEP pattern.

### HNX330-N101 aluminum horn, drawing dated 21-Dec-22

- Outside **diameter 16**; **4 × M2x0.4 tapped through**, **PCD diameter 12**.
- Section A-A gives total horn axial length **5.6**, flange-side length **2.7**,
  section thickness **1.65**, and hub **diameter 7.4**. Part of the horn engages
  the shaft; **5.6 is not an installed protrusion dimension**.
- X330/DC15 serration: **20 teeth**, indicated diameters **4.95 / 4.5** and
  **92-degree tooth feature**. This is not a license or recommendation to print
  a torque-carrying spline; use the real supplied horn for the bench prototype.
- Assembly figure specifies **PHS M2x04** horn screws; center screw is
  **XC330: BHS M2.5x06 NYLOC**, **XL330: BHS M2.6x06 TAP**.

## Boundaries for the first physical prototype

The sources establish envelope and fastening references, not material strength,
allowable bearing loads, torque-life rating, interference-free travel, wire
bend radius, or acceptable printed-part tolerances. The mixed flange patterns
should be imported from the vendor STEP or checked against it. The reference
PDFs contain no usable general tolerance block; printed adapters and fastener
engagement must be checked on a single unpowered physical joint before a
loaded leg run. No device was connected, moved, or purchased during this audit.

## Horn replacement datum audit (2026-10-12)

**The metal horn's installed face-to-casing distance is not established by the
available files.** Do not substitute its total length 5.6 mm, the original
plastic horn's installed projection 3 mm, or an alignment of STEP origins for
that missing assembly dimension. The eManual assembly diagrams show frame and
idler screw installation but do not dimension HNX330-N101 seating on the shaft.

The original X330 STEP contains a separate product
`DC15_A01_HORN_DUMMY` (`PRODUCT #11715`, solid `#11700`). A geometry-preserving
standalone extraction is in
[`derived/x330_plastic_horn_local.step`](derived/x330_plastic_horn_local.step),
with dependency-closure method, original/derived SHA256, and validation status
in its adjacent `.provenance.json`. The extraction preserves native part
coordinates and excludes the assembly transform. It retains the vendor's
rights; it is not a newly licensed model.

The following coordinates are from STEP plane/cylinder entities, in mm. The
local horn rotation axis is **Y**; the front face normal points along **+Y**.
They are part datums, not installed distances.

| Native part datum | Plastic `DC15_A01_HORN_DUMMY` | Metal `HN15_N101` |
| --- | ---: | ---: |
| Front mounting plane | Y = +2.9 (`PLANE #11079`) | Y = +2.7 (`PLANE #2198`) |
| Rear-most plane | Y = -2.7 (`PLANE #11290`) | Y = -2.9 (`PLANE #3358`) |
| Total axial length | 5.6 | 5.6 |
| Central recess internal plane | Y = +1.3 (`PLANE #11181`) | Y = +1.05 (`PLANE #2326`) |
| Four PCD12 hole-axis locations (X,Z) | (0,-6), (6,0), (0,6), (-6,0) | same |
| Fastener meaning from official PDF | Diameter1.6 pilot, M2 tapping | M2×0.4 tapped through |

STEP simplifies the metal threaded holes as radius0.8 cylinders; use the PDF's
**M2×0.4** specification, not a conclusion that these are plain 1.6 mm holes.
The internal plane listed above is a geometric feature, **not a verified shaft
seating datum**. The metal spline is modeled; the plastic part is explicitly a
DUMMY and does not establish the real male shaft mating geometry.

For the plastic part only, the original assembly placement is defined by
`#11722` through `#11727`: native `(x,y,z)` maps to assembly
`(-x, z, y+3.6)`. Therefore its front plane is assembly Z=6.5, while the front
casing reference plane is Z=3.5 (`PLANE #3769`), consistent with the plastic
assembly drawing's 3 mm projection. Applying this same transform to the metal
part would give a front projection of 2.8 mm, **but no source says the metal
part must share the plastic part's origin**. That is an unvalidated placement,
not a measurement and not a recommended design dimension.

The STEP product list comprises casing parts, the plastic horn, LED cap,
fasteners, rear idler/cap, and connectors. It has **no separately identified
output shaft or output gear product**. Consequently an actual shaft cannot be
isolated as a named part from this envelope assembly, and the missing metal
horn axial seating relationship cannot be recovered by a documented mating
constraint. A custom PCD12 bracket can be defined relative to the metal horn's
front plane; its transform relative to the actuator casing must remain a
measured/confirmed assembly parameter before manufacture or physical fit is
claimed.

Official supplementary assembly images inspected:

- [`x330_horn_screw.png`](https://emanual.robotis.com/assets/images/dxl/x/x330/x330_horn_screw.png)
  (local file of same name): a 3 mm frame plus original 3 mm horn, M2×6 tapping
  screw versus excessive M2×8 tapping screw. This is not a metal-horn seating
  dimension.
- [`xl330_assembly_integrated.png`](https://emanual.robotis.com/assets/images/dxl/x/x330/xl330_assembly_integrated.png):
  front/back frame and rear idler assembly diagrams, with no axial dimensions.

Their exact download URLs, SHA256 and sizes are recorded in
`assembly_image_sources.json`. Website reuse language does not establish a
separate attachment license; retain vendor attribution and the license caveat
above.

OpenCascade kernel validation succeeded using `STEPControl_Reader` and
`BRepCheck_Analyzer`: the extracted plastic horn is one valid solid, the metal
horn is one valid solid, and the original X330 assembly contains 15 valid
solids. See `horn_cad_kernel_validation.json`. This validates CAD topology,
not the unresolved installed metal-horn offset or physical fit. Kernel bounding
boxes include import tolerances; the explicit plane entities above provide the
nominal part coordinates.
