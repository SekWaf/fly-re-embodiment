"""Diagram: what must be true (implementation) for the goal, and what works now. Status from project records as of
2026-12-08 (DECISIONS.md D-FLY-1..6, STATUS.md, docs/tracks/*-PLAN.md results)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

GREEN, AMBER, RED = ("#d8efd9", "#2e7d32"), ("#fff1cc", "#b7791f"), ("#fbdada", "#c62828")
W, H = 4.3, 1.35
X = {"sense": 0.3, "brain": 5.3, "order": 10.3, "body": 15.3}
boxes = {
    # key: (column, y, status, title, detail)
    "smell": ("sense", 9.6, GREEN, "1  Smell reaches the brain", "plume -> smell cells on both antennae,\nmeasured rates; missing right cell added"),
    "wind": ("sense", 7.9, AMBER, "2  Wind reaches the brain", "built and checked, but OFF by default;\nright antenna partly traced (male map)"),
    "taste": ("sense", 6.2, GREEN, "3  Taste reaches the brain", "sugar and bitter on legs and mouth\n-> taste cells"),
    "hunger": ("sense", 4.5, GREEN, "4  Hunger as real chemistry", "measured 1-day-hungry gains on\nsweet and smell (D-FLY-2)"),
    "map": ("brain", 9.6, AMBER, "5  Full two-sided wiring map", "mouth cells and one smell cell mirrored\n(approved); wind path lopsided"),
    "rest": ("brain", 7.9, RED, "6  Cells have their real resting\n    activity while walking", "model cells silent unless a sense drives\nthem; 'walking mode' built, OFF (D-FLY-5)"),
    "balance": ("brain", 6.2, RED, "7  Equal input = no turn", "smell alone tilts the brain ~15 deg/s left;\nleft brake cells rest 2x the right"),
    "start": ("order", 9.6, AMBER, "8  Brain starts walking when it\n    smells food (uses 1, 4)", "walks 8-17 mm per 30 s with smell, ~1-2\nwithout; real hungry fly 6-12 mm per s"),
    "steer": ("order", 7.9, RED, "9  Brain turns toward\n    the food", "turns ~1 deg/s either way in the arena;\nwind turns it one way only; smell no help"),
    "stop": ("order", 6.2, GREEN, "10  Brain stops when a foot\n     touches sugar (uses 3)", "seen in video (2026-11-29)"),
    "eat": ("order", 4.5, GREEN, "11  Brain orders feeding,\n     refuses bitter (uses 3, 4)", "mouth on sugar, whole serving in 6 s;\nbitter refused"),
    "legs": ("body", 7.9, GREEN, "12  Legs carry out the\n     brain's walk and turn orders", "measured turn decoder (checked against\nreal two-cell recordings)"),
    "mouth": ("body", 4.5, GREEN, "13  Meal = mouth on sugar\n     + brain's feeding order", "audited frame by frame"),
}
fig, ax = plt.subplots(figsize=(21, 12.2))
ax.set_xlim(0, 25.2)
ax.set_ylim(1.0, 12.6)
ax.text(0.3, 3.75, "Senses feed every column to the right; boxes 8, 10 and 11 say which ones they use.", fontsize=9.5, color="#555")
ax.axis("off")
for col, lab in (("sense", "SENSES INTO THE BRAIN"), ("brain", "THE BRAIN ITSELF"), ("order", "BRAIN'S OWN ORDERS"),
                 ("body", "BODY")):
    ax.text(X[col] + W / 2, 11.4, lab, ha="center", fontsize=12.5, weight="bold", color="#333")
pos = {}
for k, (col, y, (fc, ec), title, detail) in boxes.items():
    x = X[col]
    ax.add_patch(FancyBboxPatch((x, y), W, H, boxstyle="round,pad=0.05,rounding_size=0.15", fc=fc, ec=ec, lw=2))
    ax.text(x + 0.15, y + H - 0.12, title, ha="left", va="top", fontsize=10.5, weight="bold", color="#222")
    ax.text(x + 0.15, y + 0.12, detail, ha="left", va="bottom", fontsize=8.8, color="#333")
    pos[k] = (x, y)


def arrow(a, b, color="#888", lw=1.4):
    xa, ya = pos[a]
    xb, yb = pos[b]
    ax.add_patch(FancyArrowPatch((xa + W + 0.05, ya + H / 2), (xb - 0.05, yb + H / 2), arrowstyle="-|>", mutation_scale=13,
                                 color=color, lw=lw, connectionstyle="arc3,rad=0.0", zorder=0))


for a, b in (("smell", "map"), ("wind", "map"), ("map", "steer"), ("rest", "steer"), ("balance", "steer"),
             ("start", "legs"), ("steer", "legs"), ("stop", "legs"), ("eat", "mouth")):
    arrow(a, b, "#c62828" if b == "steer" and a in ("rest", "balance", "map") else "#999",
          2.2 if b == "steer" and a in ("rest", "balance", "map") else 1.3)
# goal boxes
gx = 20.4
for y, (fc, ec), t, d in ((8.6, RED, "GOAL A: finds the food\nby smell and wind", "needs 1, 2, 5-9, 12\nblocked at 6, 7, 9"),
                          (4.5, GREEN, "GOAL B: decides to eat\nonce on the food", "needs 3, 4, 10, 11, 13\nall work")):
    ax.add_patch(FancyBboxPatch((gx, y), 4.5, 1.9, boxstyle="round,pad=0.05,rounding_size=0.2", fc=fc, ec=ec, lw=3))
    ax.text(gx + 0.2, y + 1.75, t, ha="left", va="top", fontsize=12, weight="bold", color="#222")
    ax.text(gx + 0.2, y + 0.15, d, ha="left", va="bottom", fontsize=9.5, color="#333")
for (k, ty) in (("legs", 8.6 + 0.95), ("mouth", 4.5 + 0.95)):
    x, y = pos[k]
    ax.add_patch(FancyArrowPatch((x + W + 0.05, y + H / 2), (gx - 0.05, ty), arrowstyle="-|>", mutation_scale=15,
                                 color="#666", lw=1.6))
# legend and notes
ly = 2.4
for i, ((fc, ec), lab) in enumerate(((GREEN, "works (seen in a picture or video, or checked by a second agent)"),
                                     (AMBER, "partly works, or built but switched off pending your decision"),
                                     (RED, "does not work yet"))):
    ax.add_patch(FancyBboxPatch((0.3 + i * 8.6, ly), 0.6, 0.45, boxstyle="round,pad=0.02", fc=fc, ec=ec, lw=1.8))
    ax.text(1.1 + i * 8.6, ly + 0.22, lab, va="center", fontsize=9.5)
ax.text(0.3, 1.55, "Red arrows: the three reasons the brain cannot turn toward food. Fixing 6 needs your answer on D-FLY-5 (walking mode); "
        "the lopsided wiring behind 5 and 7 is D-FLY-6.\nOvernight (2026-12-08): the one-sided wind turn sits inside the male brain map (a crossing link and the left brake "
        "cells' resting rate), not in the antenna.", fontsize=9.5, color="#333", va="top")
ax.text(0.3, 12.45, "What must be true in the simulation for the goal: a hungry fly finds food by smell and wind and decides to eat it, "
        "with senses entering the brain as in a real fly and the brain's own cells giving the orders.",
        fontsize=12, color="#111", va="top")
fig.savefig("docs/results/2026-12-08-goal-criteria.png", dpi=110, bbox_inches="tight")
print("ok")
