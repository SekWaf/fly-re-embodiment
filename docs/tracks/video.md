# Track: video (what people watch)

## Decision card: how should the watching video look?

**Question.** The old video put about ten text lines, two charts, the eye pictures and a big brain picture over the fly, from a fixed angle. Which calmer look do you want as the default?

All three below use the same 14 s of the same run (seed 134, 30 s run, fly eats food 1 at about 5 s, then heads for food 2). Contact sheet (old video on top, then A, B, C, six moments each, 0.3 / 2.0 / 4.8 / 6.0 / 9.0 / 13.5 s):
`runs/video-variants/contact-sheet-v2.png` (now with 5.6 s, just after the meal)

Clips (14 s each): `runs/video-variants/A-minimal-chase.mp4`, `B-brain-chase-intro.mp4`, `C-minimal-side.mp4`. Single stills: `runs/video-variants/<variant>-stills/`.

**A. Clean chase.** Fly and food fill the picture. Top left: one small card with a title, what the fly is doing now (SEEKING FOOD / GROOMING / EATING), which food and how many mm away, and a thin progress bar. Top right: the time. The camera sits behind and above the fly, looks toward the current food, pulls back when the food is far, comes in closer when it eats or grooms, and swings smoothly when the target food changes.

**B. Chase + brain, opening overhead shot (★ default).** Same as A, plus a whole-brain activity map in the bottom right. Outlines of inactive areas stay visible. Labeled compound-eye views sit above the fly, with a matching arrow to each eye. When vision was disabled, the eye panel labels the views as reconstructed from replay. The default camera opens overhead and glides down into the chase view in 3.5 s.

**C. Side view.** Same cards as A. The camera is lower and to the side of the line between fly and food, so you see the fly's body and legs more and the floor less. Wider and busier motion; a strip of horizon shows at the top.

**Default (★): B.** The fly and food are what you see; the brain, the point of the project, stays visible but small in one corner, and the opening shot says where the fly and food are.

**Why not the others.** A has no brain at all (add it back with `--layout minimal`). C is the most "cinematic" but shows the horizon strip and loses sight of the food more often.

**Honest gaps.**
- Fixed (v2): while the fly eats, the camera now looks ahead and turns toward the next food, so the next food is in frame at 5.6 s. Stepping the whole 30 s at 1 frame per second (`runs/video-variants/final-grid-1fps.png`), nothing was cut off or overlapping.
- Fly and current food are inside the picture in nearly all windows; turn limited to 50 degrees per second.
- The earlier corner layout is archived in `runs/video-variants/sight-stills/`. The replay layout places the eye views above the fly with arrows, per the owner's November 27 instructions.
- Title is neutral ("Simulated fly searching for food, steered by its brain"); change with `--title`.
- Not tried in the live window; only offscreen stills and MP4.

## How to use

```
uv run --frozen python scripts/watch_fly.py --replay RUN --layout brain --camera chase-intro --fps 60 --video OUT.mp4
```

- `--layout detail`, `minimal`, `brain`; `--camera classic`, `chase`, `chase-intro`, `side`. For `--video` of a food run the default is B (`brain` + `chase-intro`, 60 fps); everything else keeps the old look (`detail` + `classic`). `--title TEXT` sets the title line.
- `--clip FROM TO` (only part of the run), `--fps`, `--size W H`, `--stills-at S ...` with `--preview`.
- Friendly looks run in real time (speed 1) unless `--speed` is given.
- Camera math (pure, tested): `src/fly_reembodiment/camera.py`, `tests/test_camera.py`.
- Contact sheet: `scripts/video_contact_sheet.py`.

## Result

Default rendered as a full 30 s MP4 (60 frames per second, 1280 x 720): `docs/results/2026-11-28-fly-video-new-camera.mp4` (not in git).

The native MaleCNS replay retains the recorded neck joints and stores
the matching brain soma coordinates alongside the spike windows. The
brain panel plots MaleCNS IDs in their own anatomical coordinates.
The eye views remain labeled as replay images when vision was disabled
in the simulated trial. A 0.24 s MaleCNS smoke clip verified both labeled
eye views and the outlined brain activity panel at 1280 × 720. That clip
checks rendering. The three native verification videos require the
held-out feeding benchmark to pass.

The native benchmark saves poses and whole-brain spike windows from the
same simulation for the three preselected active seeds 24100, 24101 and
24102. These files allow the final videos to be rendered from the scored
runs. The replay uses the native labellar joint and contact settings,
including the two independent distal mouth hinges. A short offscreen
fixture with the articulated 80-coordinate body rendered at 1280 × 720
and 60 fps with the eye labels and brain outlines visible. The fixture
checks rendering and does not measure feeding performance.

A separate live recording check on development seed 24405 compared
normal and recorded 0.12-second runs. All six scored trace windows
were identical. The recorded arm preserved 61 body poses and spike
windows indexed to the 166,700-cell connectome. Reconstructing the
trace's readout counts from the saved spike windows matched exactly.
The saved run rendered offscreen with the native articulated mouth.
