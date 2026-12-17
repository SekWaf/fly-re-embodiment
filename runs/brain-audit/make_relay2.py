"""relay_settle.py = relay_fit.py started from its own result, with 1.2 s runs and a penalty on drift between 0.4 s and 1.2 s."""
from pathlib import Path
s = Path("runs/brain-audit/relay_fit.py").read_text()
def rep(a, b):
    global s
    assert s.count(a) == 1, (a, s.count(a)); s = s.replace(a, b)
rep("opt = torch.optim.Adam([", """Z = torch.load(OUT / f"relay{SEED}.pt", weights_only=False)
with torch.no_grad(): lg.copy_(Z["log_gain"]); lo.copy_(Z["log_out"]); oo.copy_(Z["log_out_orn"]); b.copy_(Z["bias"])
opt = torch.optim.Adam([""")
rep('"lr": .02}', '"lr": .01}'); rep('"lr": .1}', '"lr": .05}')
rep("def forward(steps=80, last=20):", "def forward(steps=240, last=20, mid=False):")
rep("acc = 0\n    for k in range(steps):", "acc = 0; m_ = 0\n    for k in range(steps):")
rep("        if k >= steps - last: acc = acc + r / last\n    return acc", "        if 60 <= k < 80: m_ = m_ + r / 20\n        if k >= steps - last: acc = acc + r / last\n    return (acc, m_) if mid else acc")
rep("R = forward(); l, rep = loss(R); l.backward()", "R, M = forward(mid=True); l, rep = loss(R); l = l + .02 * ((R - M) / 5).square().sum(0).mean(); l.backward()")
rep("R2 = forward(400, 40)", "R2 = forward(800, 40)"); rep("drift if run 2 s", "drift 1.2 to 4 s")
rep('OUT / f"relay{SEED}.pt")\n', 'OUT / f"relay{SEED}.pt")\n') if False else None
i = s.rindex('f"relay{SEED}.pt"'); s = s[:i] + 'f"settled{SEED}.pt"' + s[i + len('f"relay{SEED}.pt"'):]
Path("runs/brain-audit/relay_settle.py").write_text(s, newline="\n"); compile(s, "x", "exec")
