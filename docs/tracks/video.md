# Track: video (what people watch)

## Decision card: how should the watching video look?

**Question.** The old video put about ten text lines, two charts, the eye pictures and a big brain picture over the fly, from a fixed angle. Which calmer look do you want as the default?

All three below use the same 14 s of the same run (seed 134, 30 s run, fly eats food 1 at about 5 s, then heads for food 2). Contact sheet (old video on top, then A, B, C, six moments each, 0.3 / 2.0 / 4.8 / 6.0 / 9.0 / 13.5 s):
`runs/video-variants/contact-sheet.png`

Clips (14 s each): `runs/video-variants/A-minimal-chase.mp4`, `B-brain-chase-intro.mp4`, `C-minimal-side.mp4`. Single stills: `runs/video-variants/<variant>-stills/`.

**A. Clean chase.** Fly and food fill the picture. Top left: one small card with a title, what the fly is doing now (SEEKING FOOD / GROOMING / EATING), which food and how many mm away, and a thin progress bar. Top right: the time. The camera sits behind and above the fly, looks toward the current food, pulls back when the food is far, comes in closer when it eats or grooms, and swings smoothly when the target food changes.

**B. Chase + small brain, opening overhead shot (★ default).** Same as A, plus a small live brain picture in the bottom right corner (the eye pictures appear bottom left only when sight is on). The video opens with a slow overhead view of fly and food that glides down into the chase view in 3.5 s.

**C. Side view.** Same cards as A. The camera is lower and to the side of the line between fly and food, so you see the fly's body and legs more and the floor less. Wider and busier motion; a strip of horizon shows at the top.

**Default (★): B.** The fly and food are what you see; the brain, the point of the project, stays visible but small in one corner, and the opening shot says where the fly and food are.

**Why not the others.** A has no brain at all (add it back with `--layout minimal`). C is the most "cinematic" but shows the horizon strip and loses sight of the food more often.

**Honest gaps.**
- Right after the fly finishes eating one food the camera needs about 0.5 s to pull back and turn toward the next food; for that moment the new food is not in frame yet (A, B, C all). Tightening this would need the camera to start moving before the food switches.
- Checked with the run's numbers: the fly and the current food are inside the picture in all but about 2 % of 20 ms windows for chase, 3 % for side. Camera turn is limited to 50 degrees per second, zoom to about 40 mm per second when pulling back.
- Checked only on this one run (no sight, so the eye pictures in the corner were not exercised). Not tried in the live window; only offscreen stills and MP4.

## How to use

```
uv run --frozen python scripts/watch_fly.py --replay RUN --layout brain --camera chase-intro --fps 60 --video OUT.mp4
```

- `--layout detail` (default, the old full-detail look), `minimal`, `brain`.
- `--camera classic` (default, old fixed views), `chase`, `chase-intro`, `side`.
- `--clip FROM TO` (only part of the run), `--fps`, `--size W H`, `--stills-at S ...` with `--preview`.
- Friendly looks run in real time (speed 1) unless `--speed` is given.
- Camera math (pure, tested): `src/fly_reembodiment/camera.py`, `tests/test_camera.py`.
- Contact sheet: `scripts/video_contact_sheet.py`.

## Result

Default rendered as a full 30 s MP4 (60 frames per second, 1280 x 720): `docs/results/2026-11-28-fly-video-new-camera.mp4` (not in git).
