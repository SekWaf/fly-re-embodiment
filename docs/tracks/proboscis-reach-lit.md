# Proboscis reach, head yaw, and turning toward leg-touched sugar: literature lookup (2026-11-29)

Method: Europe PMC full-text XML was read (not only abstracts) for the papers marked READ. Nothing below was taken from an abstract alone. Figure images could not be viewed, only legends and text.

## 1. Extended proboscis length and reach

Result: NO millimetre value for the extended proboscis (rostrum + haustellum + labellum) was found in any text I could read.

- McKellar, Siwanowicz, Dickson, Simpson 2020, eLife 9:e54978 (READ, full text, PMC7316511). The text and legends give joint angles and anatomy, not lengths. The only scale given is a 200 micrometre bar on the Fig 2C measurement picture, so the pixel lengths in the images would be needed to get mm (not done). Anatomy described: retracted, the rostrum sits near the brain inside the head and the haustellum is folded against it (Fig 1A). Extended, the rostrum pivots at a joint on the front of the head and the haustellum pivots near the rostrum-haustellum junction (Videos 1, 3, 4). The labella (two lobes) then open and extend at the tip (Fig 9).
- Vaxenburg et al. 2025, Nature, "Whole-body physics simulation of fruit fly locomotion" (flybody; READ, PMC12310536). The model has 4 proboscis segments, but the main text gives no proboscis lengths or angle limits. These would be in the Methods tables, Extended Data or the released model files (not looked at). To get the model's proboscis geometry, read the flybody XML/mesh files directly.
- UNVERIFIED (general knowledge only): an adult female is about 2.5 mm long and the head is roughly 1 mm across; an extended proboscis is a few tenths of a mm beyond the head, probably 0.5 to 1 mm total. Do not use these as sourced numbers.

## 2. Sideways aim of the proboscis and head yaw

Proboscis sideways deflection:
- McKellar 2020 (READ): the authors state they studied only two dimensions in the vertical plane, reaching up and down relative to the body axis. So the paper gives no lateral deflection angle. The proboscis joints described (rostrum and haustellum) are measured as sagittal-plane angles. Whether a real fly can aim the proboscis sideways was not found. This is a gap, not a "no".
- Same paper, Fig 2 (READ, text and legends): the head angle, rostrum angle and haustellum angle were measured when males reached downward to food on the chamber wall versus forward to a courted female. Reaching is aimed up or down by moving the head, rostrum and haustellum, and the paper reports flies mis-aiming (too high to low targets, too low to high targets, Fig 2L). Numeric angles are only in the figure images (not read).
- McKellar 2020 cites Dethier 1976 (The Hungry Fly) for directed reaching toward a food target using taste from the legs. Dethier's book was not read (UNVERIFIED for its details).

Head yaw range:
- Cellini, Salem, Mongeau 2022, eLife, "Nested mechanosensory feedback actively damps visually guided head movements in Drosophila" (READ, PMC9651946, Fig 3C text and legend): in body-fixed flies the head was often driven to the anatomical limits of the neck joint, about plus and minus 15 degrees. This was never reached in body-free flies. The study is of tethered flight, head yaw; I counted yaw used 21 times in the text but the quoted sentence does not itself say "yaw", so check that the 15 degrees is the yaw axis before relying on it.
- Fox and Frye 2014, J Exp Biol (READ, PMC3922834): head and wing responses to visual motion in flight; I did not find a yaw range in degrees. No feeding-time head yaw value was found anywhere.
- Neck motor studies (Strausfeld et al. 1987, in blowflies, cited in flybody) were not read. UNVERIFIED.

## 3. Do free-walking flies turn toward a sugar spot touched by a foreleg?

Not found. Several Europe PMC searches (leg taste, foreleg contact, orient or turn toward food) returned nothing that reports it. McKellar 2020 (READ) searched for "turn" and "orient" in its text and says nothing about the body or head turning. This is a gap in what I searched, not evidence that flies do not turn. Candidates not yet read: Dethier 1976; local-search papers after sugar ingestion (not checked); Thoma et al. 2016 (already in the project folder, not re-read here).

## Summary of what the sim can and cannot cite
- Safe to cite: proboscis motion is vertical-plane only in the published measurements; three joints (rostrum, haustellum, labella); head neck limit about 15 degrees each way in tethered flight (axis check pending).
- Not citable yet: any mm length, any sideways angle, any turn-toward-sugar report.
