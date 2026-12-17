"""Not fitted (left-out-connections-PLAN.md): the smell-caused turn toward the wind, same conditions and measure as step 3: 8 headings x wind 45, -45, 90, -90 x clean / vinegar, heading peak in, walking legs, fly held still. Wind sides mirrored by design.
Run through with_ring.py. usage: lo_turn.py OUT FILE..."""
import sys; NAME, LIST = sys.argv[1], sys.argv[2:]; sys.argv = ["s3_swap.py", "", "", "x"]
src = open("runs/brain-audit/s3_swap.py").read(); exec(src[:src.index("G = 0\n")].replace('SRC, HOST, NAME = sys.argv[1].split(","), sys.argv[2].split(","), sys.argv[3]; sys.argv', "sys.argv"))
out = {}
for f in LIST:
    m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)); t = turns(run((epg, bump))); out[f.split("/")[-1]] = t; print(f.split("/")[-1], {k: (round(v, 2) if isinstance(v, float) else [round(x, 1) for x in v]) for k, v in t.items()}, flush=True)
(OUT / f"{NAME}.json").write_text(json.dumps(out, indent=1))
