# Central-complex (CX) model survey for the walking fly (2026-11-28)

Method: read source code and paper full text (Europe PMC XML, GitHub API) where marked READ; anything else is UNVERIFIED.
Repos downloaded (all small, public, under 100 MB) to C:\Users\chese\.cache\fly-reembodiment\data\cx-models\ :
- DiscreteRingAttractor\            (4.7 MB, MIT)   Noorman 2024 MATLAB
- eLife_Pisokas_Heinze_Webb_2019\   (1.5 MB, MIT)   Pisokas 2020 + Kakaria 2017 MATLAB
- WesteindeWilson_AnalysisCode\     (5.7 MB, no licence file)  Westeinde 2024 model notebook (Python)
- Mathesonetal2022\                 (1.5 MB, BSD-2) Matheson 2022 MATLAB
Nothing else saved. No project files edited.

## Key finding
No single published model does "wind + self-motion -> compass -> goal -> PFL3 -> DNa02". The pieces exist separately:
compass dynamics (Noorman / Pisokas / Kakaria / Turner-Evans), wind->compass (Okubo, STATIC only, no dynamics),
goal+steering with wind (Matheson, but it is GIVEN the heading as a number, no compass dynamics),
PFL3->DNa02 (Westeinde, static, hemibrain weights optional). Nobody published a model where wind input moves a ring-attractor bump.
So some glue is unavoidable; the question is how little.

## 1. Compass (ring attractor) models

### A. Noorman et al. 2024 Nat Neurosci (Hermundstad lab)  -- READ (paper text + repo)
- Variables: N rate units (threshold-linear, phi=[x]+), minimum N=4, tested N=6..20; tau = 0.1 s, constant feedforward drive c_ff = 1.
  Dynamics tau*dh/dt = -h + (1/N) sum_k (Wsym + v_in*Wasym) phi(h_k) + c_ff. Wsym = local excitation/global inhibition tuned
  analytically; Wasym = sin(theta_j - theta_k) velocity-modulated shift (stands in for P-EN side rings; paper says this is the fast-side-ring limit).
- Connectome weights: NO. Abstract/hand-tuned (J_E* analytic). Not hemibrain/FlyWire.
- Real data: EPG GCaMP imaging in tethered walking flies; bump velocity vs fly angular velocity sampled 10 Hz; fly-to-fly gain of angular integration
  (fits left/right turns separately); drift/diffusion of bump (error variance grows linearly after ~10 s; 2D = (aN+b)/sigma^2). Specific numbers: UNVERIFIED (not extracted).
- Inputs: v_in (angular velocity, signed scalar) -> exactly the self-motion input we want. Output: bump phase psi (via DFT) and per-unit rates.
- No wind/landmark input in the code; a cue would have to be added as extra input current (hand-built).
- Code: https://github.com/HermundstadLab/DiscreteRingAttractor, MATLAB (main.m, auxFunctions/simM.m uses ode45), MIT; Zenodo 10.5281/zenodo.12789923 [from paper]; data Janelia figshare 10.25378/janelia.26169355.
- Drive at 20 ms: trivial. It is ~10 ODEs; port to numpy in ~30 lines (Euler at 20 ms is stable for tau=0.1 s). Cheapest, most robust bump holder. Persistent bump with no input: yes by design (tuned line-attractor).

### B. Pisokas, Heinze & Webb 2020 eLife  -- READ (repo README, XML data statement)
- Built on Kakaria & de Bivort 2017 (spiking LIF model of whole PB; E-PG, P-EN, P-EG, Delta7). Pisokas compares fly vs locust connectivity topologies:
  fly = global (Delta7) inhibition, locust = local inhibition; shows recurrent PB<->EB loop yields ring attractor dynamics in either.
- Spiking (LIF), neuron-class connectivity matrices (.mat in repo, 'connectivity_matrix_drosophila_mine_case_5...'); from anatomy of
  fly/locust, hand-built from literature (pre-hemibrain). Not FlyWire weights.
- Tested against: qualitative bump stability, response time, heading-change rate (their Figs 6-14); no direct fit to recordings. Numbers UNVERIFIED.
- Inputs: injected current to a bump position / angular velocity via P-EN side. No wind input.
- Code: https://github.com/johnpi/eLife_Pisokas_Heinze_Webb_2019 MATLAB (needs Matlab 2016b/2020a), MIT. Spiking sim with small dt; heavier and slower than Noorman.
- Drive at 20 ms: possible but awkward (Matlab, spiking, dt probably <=1 ms). Not recommended over A.

### C. Kakaria & de Bivort 2017 Front Behav Neurosci -- partly READ (README + file list)
- Spiking model of whole PB (~ E-PG, P-EN, P-EG, Delta7 counts from anatomy). Code ships inside Pisokas repo (Kakaria_deBivort_2017\, original at KakariaPBSimulationCode.v2). Licence of original: UNVERIFIED. Same verdict as B.

### D. Turner-Evans et al. 2017 eLife (Janelia) -- READ (repo listing/README only)
- Mean-field/rate ring-with-shift model + Ornstein-Uhlenbeck analysis of EPG imaging and ephys (angular velocity integration, gain). Repo https://github.com/hrouault/ang_veloc_integr (Python, licence NOASSERTION, last push 2017).
  Model fitted to the paper's own recordings. Supplanted by A for our purposes. 2020 Neuron paper (Turner-Evans): connectome-informed matrix but no public simulation code found. UNVERIFIED.

### E. Goulard, Heinze & Webb 2023 PLoS CB "Emergent spatial goals..." -- READ (paper text partly) + repo listing
- Discrete-time rate model, EPG/PEG/PEN/Delta7 + PFN/hDelta/PFL + FBt + MB; PFL populations summed into SteerCmd = k(sum PFL1-8 - sum PFL9-16) + noise (sigma 10 deg).
  Weights "derived from connectome" but NOT a specific connectome. No recordings fitted (behaviour only).
  Repos: github.com/RomanGoulard/CXModel_SpaceRep_Data (Python, single 138 KB file + 64 MB exe, no licence) and ModelCX_code-data. Python, no wind. Useful only as a reference wiring for PFL steering sums.

### F. Connectome-constrained rate/ANN versions
- Yad & Nabila arXiv 2610.29205 (2026): trained RNNs on 4 connectomes (hemibrain, FlyWire, male CNS, BANC) to hold a cued heading; they found a 1% weight change raises heading error from <1 deg to 10-28 deg
  and models do not transfer between connectomes (READ abstract only). Code github.com/donti507/chessfly (UNVERIFIED, not opened). Lesson: do NOT expect raw FlyWire-weight CX to hold a bump without retuning; supports using a tuned abstract ring.

## 2. Wind input to the compass

### Okubo, Patella, D'Alessandro & Wilson 2020 Neuron -- READ (PMC text, first 100k chars; supplement NOT read)
- Model is STATIC: each E-PG is a binary unit (1 if summed R-neuron input above threshold). R1 tuning: f(theta) = w_i*d_i(theta) - w_c*d_c(theta),
  d_i / d_c = measured ipsi/contra antennal displacement; w_i, w_c >= 0 are the only free params. R->E-PG weights/thresholds tuned (R weights <= 0, GABAergic).
- Numbers: R1 rest 4.5 +/- 1.7 spikes/s (n=9); ipsilateral wind suppresses, contralateral wind excites R1 (no Hz given in text I read); WL-L (feeds R1) rest 31 +/- 12.6 spikes/s (n=11).
  Compass phase vs wind: phi = a*theta + phi0 (mod 360), significant circular-linear fit in 13/17 flies, slope a ~ 1, positive in most; offset phi0 varies per fly; 4/17 flies slope ~0 or negative. Left/right wind used 120 deg apart.
  NOTE for sign: paper text says clockwise wind shift -> clockwise bump rotation (a>0). Your statement "rightward wind shift rotates the compass as if the fly turned left" must be checked against their figure convention (UNVERIFIED which frame).
- No code released ("data and software on reasonable request" per statement) -- so the R->E-PG mapping must be re-implemented from the description. No dynamics (no tau, no bump-attractor interaction).
- Currier 2020 eLife (PMC7793622): PFN wind encoding; code statement not found (UNVERIFIED; recordings only).

## 3. Goal and steering

### Matheson, Lanz, ... Nagel 2022 Nat Commun -- READ (code + paper methods)
- Rate model; dt = 0.05 s Euler (paper methods: "time step of 0.05 s"; code dt=0.05). N=8 FB columns.
  hDeltaC (wind-sinusoid goal, 20 columns->8, gated by odour: gain_wind * input), mutual-inhibition circuit u with slow adaptation (tau_a = 100, g = 0.5, wii=1.1), noise (tau_n 10),
  PFL3 R/L and PFL2 (tau_pfl = 1, sigmoid thresholds), heading_new = heading + m1*(sum PFL3R - sum PFL3L) (m1 = 0.03/step), forward = vbase + m2*sum(PFL2).
- Connectome weights: motif-based, not weights (hand-set). The compass is NOT modelled: heading_inputs_*.m make PFL heading sinusoids instantaneously from heading_angle
  (PFL3 R peak 270 - heading, L peak 90 - heading, PFL2 -heading). hDeltaC wind sinusoid from wind_angle with PFN-like -45 deg offset (Currier).
- Tested against: its own behavioural data (upwind tracking trajectories, hDeltaC activation curvature, Fig 7 and S7) -- qualitative; numbers UNVERIFIED.
- Code: https://github.com/nagellab/Mathesonetal2022 (MATLAB, BSD-2) folder "Model Code"; data Dryad doi 10.5061/dryad.qnk98sfj1. Addendum 2024 notes hDeltaK differs from hDeltaC.
- Drive at 20 ms: easy. State is ~8x5 numbers; rewrite in 60 lines numpy (dt 0.05 -> use 0.02 with same ODE). FB5AB / odour gate = gain_wind scalar. Easy to make odour-gated.

### Westeinde et al. 2024 Nature (Wilson lab) PFL3 -- READ (XML + notebook)
- Static rate model, ELU/sigmoid/ReLU option; PFL2 & PFL3L/R = S*(HD sinusoid + goal sinusoid) -> nonlinearity -> DNa03 -> DNa02; DNa02 sums direct PFL3 and indirect via DNa03.
  Option connectivity_option 'data' uses hemibrain counts; 'abstract' default. Steering = difference of DNa02R-L; sum PFL3R - sum PFL3L predicted to track rotational velocity.
- Fitted/compared qualitatively to: 2p imaging 23 flies (PFL2+3 split) + 33 (PFL2), whole-cell 11 PFL2 + 15 PFL3 (tuning), IPSP 12 PFL3+10 PFL2 (22 flies). No numeric gain given in text I read.
- Code: https://github.com/wilson-lab/WesteindeWilson_AnalysisCode (Westeinde_et_al_model\*.ipynb Python, 1.5 MB notebook, NO licence file -- reuse needs permission; treat as reference, re-derive). Data on request.
- Static: needs the compass bump as input; perfect for the PFL3 stage.

### Mussells Pires et al. 2024 Nature (Turner-Evans/Wilson?) -- READ code statement only
- Data zenodo 10.5281/zenodo.10145317, analysis code zenodo 10.5281/zenodo.10232698. Experimental (FC2/PFL3 with bar); a model is in the paper but code for it not confirmed. UNVERIFIED.

### Rayshubskiy et al. 2025 eLife 102230 (published; was preprint) -- READ (code listing)
- Experimental: DNa01/DNa02 firing vs steering, 'see-saw' (one DN excited while contralateral inhibited), DNa02 higher gain and more transient than DNa01; bilateral DNa02 difference best predicts turning.
  Code https://github.com/wilson-lab/rayshubskiy_elife_102230_secondary_analysis_code and SashaRayshubskiy/eLife_102230_analysis_code (MATLAB, MIT). Contains EPG_osmotropotaxis_analysis.m (odour/osmotropotaxis EPG data!) -- a check target for our own bump. No simulation model. Actual DN rates/gain numbers: UNVERIFIED.

### Lyu 2022, Lu 2022 (Maimon, Wilson) -- no public model code found (EuropePMC statements not retrievable; UNVERIFIED). FC2/hDeltaB conceptually: FC2 phase = allocentric travelling direction; hDeltaB = vector computation. Skip.

## Recordings you can check against (data availability)
- EPG imaging while walking: Noorman figshare 10.25378/janelia.26169355 (bump vs angular velocity, 10 Hz).
- EPG with odour: Rayshubskiy GitHub scripts (data location UNVERIFIED).
- Okubo wind -> compass: only on request from authors (no public data).
- Matheson Dryad: wind tunnel behaviour + hDeltaC/FB imaging with odour/wind from different directions.

## Recommendation (least invention)
Combine three, all rate models, all easy at 20 ms:
1. COMPASS = Noorman 2024 ring (N ~ 16 units, tau 0.1 s, threshold-linear, c_ff=1, J_E* analytic). It holds a bump with no input, integrates angular velocity via v_in (checkable: bump velocity vs fly velocity, gain and drift against their 10 Hz EPG data).
   Gives the "holds and turns with self-motion" part with zero invention. Feed v_in from the body's yaw rate (and, if wanted, the fly's own turn command).
2. WIND -> COMPASS = Okubo 2020 R1/R3a layer added on top of A: our antenna wind relays -> R1 left/right rates (rest 4.5 Hz; contralateral wind excites, ipsilateral suppresses; f = w_i*d_i - w_c*d_c from antenna deflection)
   -> per-column inhibitory drive (R weights <= 0) into the Noorman units. This is the only part nobody has published as a dynamic model; Okubo gives a static binary mapping, so the weight pattern must be chosen to make the bump phase follow phi = a*theta + phi0 with a ~ 1 (checkable against Okubo Fig 1F/2: 120 deg left/right wind separation moves the bump).
3. GOAL + STEERING = Matheson 2022 wiring (hDeltaC goal sinusoid gated by odour/FB5AB, PFL3 R/L from compass phase, PFL2) with Westeinde PFL3->DNa03/DNa02 stage (copy formulas, not code, since no licence): steering = DNa02R - DNa02L (or sum PFL3R - sum PFL3L) -> yaw command. Replace Matheson's "heading_angle" by the compass bump phase from step 1.
   Checkable against Westeinde (PFL3 R-L tracks rotational velocity; goal-heading error tuning) and Rayshubskiy (DNa02 difference predicts turn; see-saw).

Rejected: Pisokas/Kakaria (spiking, slow, Matlab, no wind, heading data only qualitative), Goulard (no recordings, no wind), FlyWire-weight CX (Yad & Nabila: not robust; the project's own LIF already failed to hold a bump).

## What would still have to be hand-set (be honest)
- R1/R3a -> compass weight pattern and gain, signs, and wind-frame convention (Okubo gave no weights/code). Sign check "rightward wind -> compass turns as if fly turned left" is UNVERIFIED against the paper's convention.
- Bump amplitude/phase to heading calibration (which column = north), per-fly offset phi0.
- Antenna relay rate -> R1 rate scale (our wind relays track direction, but absolute Hz mapping to 4.5 Hz rest is ours).
- Angular velocity -> v_in gain (Noorman fits per fly, gain varies; choose 1 and compare).
- Goal (hDeltaC) amplitude, odour gating from FB5AB, thresholds of PFL3/DNa02 nonlinearity and steering gain (m1 = 0.03 deg/step in Matheson is unitless, not a measured yaw rate); PFL3 -> yaw gain not published in numeric form in what I read.
- Interface to body: converting steering readout to yaw rate in deg/s at 20 ms.
- Noorman model has no wind or landmark cue; a vision cue would need extra input (only needed if the fly should also use the sun/bar).

## Unread / caveats
- Okubo supplement and figures not read; Okubo numbers only from main text first 100k chars.
- Westeinde/Noorman/Matheson full methods not fully read; per-parameter values for gains not extracted.
- Licences from GitHub API; Westeinde repo and Goulard repos have NO licence file (all rights reserved by default).
- Lyu/Lu/Currier code availability unverified. Mussells Pires model code unverified.
