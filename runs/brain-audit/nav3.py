"""nav2.py with the left-out contacts in (left-out-connections-PLAN.md, 'The refit'). Env SHUF=1: PFG contacts dealt to random hDeltaK cells. usage: nav3.py SEED IN.pt OUT.pt [STEPS]"""
import os, sys; sys.path.insert(0, "src"); sys.path.insert(0, "runs/brain-audit"); ARGV = list(sys.argv); sys.argv = sys.argv[:1]
import repair as RP; sys.argv = ARGV
s = open("runs/brain-audit/nav2.py").read()
def sub(a, b, n=1): global s; assert s.count(a) >= 1, a; s = s.replace(a, b) if n == 0 else s.replace(a, b, n)
sub("idx = lambda pre", '''_c = RP.contacts(); ki = torch.as_tensor(np.flatnonzero(np.char.startswith(tc, "hDeltaK"))); RC = []
assert all(np.isin(RP.st(*t), cx).all() for t in RP.CLASS.values())
for j_, c_ in enumerate(("PFG", "ExR3", "FB6AD")):
    D_ = _c[c_][cx][:, cx].toarray()[ki.cpu().numpy()]
    if c_ == "PFG" and os.environ.get("SHUF") == "1": g_ = np.random.default_rng(0); D_ = np.stack([g_.permutation(q) for q in D_.T], 1)
    RC.append(torch.as_tensor((D_ / np.maximum(tot[cx][ki.cpu().numpy()], 1)[:, None]).astype(np.float32)) * float(scale.exp()))
dr = torch.nn.Parameter(torch.tensor([.7, 0., 0.])); PUSH = [(t, k) for t in ("FB6M", "FB5V", "ExR3", "FB6AD") for k in (1, 5)]; np0 = E.shape[1]; hk = [k for t, k in PUSH]
E = torch.cat([E, E[:, hk]], 1); V0 = torch.cat([V0, V0[:, hk]], 1); z_ = torch.zeros(len(cx), len(PUSH)); MASK = torch.cat([MASK, z_.bool()], 1); FV = torch.cat([FV, z_], 1); EX = torch.zeros(len(cx), E.shape[1])
for n_, (t, k) in enumerate(PUSH):
    c_ = torch.as_tensor(np.flatnonzero(np.any([np.char.startswith(tc, q) for q in RP.CLASS.get(t, (t,))], 0)))
    if t in RP.CLASS: EX[c_, np0 + n_] = 40.
    else: MASK[c_, np0 + n_] = True; FV[c_, np0 + n_] = V0[c_, k].clamp(0) + 40
V0 = torch.where(MASK, FV, V0)
def forward(steps=100, last=20, v=None):
    g, b, o = (G0 + dg).exp()[tl, None], (B0 + db)[tl, None], (O0 + do).exp()[tl, None]; v = V0.clone() if v is None else v; acc = 0; drv = b + g * E; Y = sum(dr[j].exp() * RC[j] for j in range(3)); gr_ = torch.is_grad_enabled()
    for k in range(steps):
        r = v.clamp(0, 200) + (.1 * (v - v.detach()) if gr_ else 0); v = v + .25 * (-v + drv + g * (Wr @ (r * o)).index_add(0, ki, Y @ (r + EX))); v = torch.where(MASK, FV, v)
        if k >= steps - last: acc = acc + (v.clamp(0, 200) + (.1 * (v - v.detach()) if gr_ else 0)) / last
    global LASTV; LASTV = v; return acc, v
gi = torch.as_tensor(np.flatnonzero(np.char.startswith(tc, "PFG"))); BR = [torch.as_tensor(np.flatnonzero(np.char.startswith(tc, t))) for t in ("FB5V", "FB6M")]
def extra(R):
    d = {}; D = {t: (LASTV[ki][:, np0 + 2 * i:np0 + 2 * i + 2] - LASTV[ki][:, [1, 5]]).mean() for i, t in enumerate(("FB6M", "FB5V", "ExR3", "FB6AD"))}; u = D["FB6M"]
    h = lambda x: 2 * ((1 + x ** 2).sqrt() - 1)   # grows in a straight line when far off, so the push tests do not drown the other recordings (trial run)
    d["push"] = h((D["FB5V"] - .83 * u) / 5) + h((D["ExR3"] + .53 * u) / 5) + h((D["FB6AD"] + .64 * u) / 5) + h(torch.relu(5 + u) / 2) + h(torch.relu(-u - 30) / 10)
    c = lambda a: a - a.mean(1, keepdim=True); q = 0
    for k in ("w45", "s45"): a, b = c(R[ki][:, C[k]]), c(RC[0][:, gi] @ R[gi][:, C[k]]); q = q + (torch.relu(.8 - (a * b).sum(1) / (a.norm(dim=1) * b.norm(dim=1) + 1e-3)) ** 2).mean() * 2
    d["shared"] = q; d["brake"] = sum((torch.relu(5 - R[i][:, C["none"]].mean()) / 3) ** 2 + (torch.relu(R[i][:, C["s45"]].mean() - .5 * R[i][:, C["none"]].mean().clamp(min=5.)) / 3) ** 2 for i in BR); extra.D = {k: round(float(v), 1) for k, v in D.items()}; return d
idx = lambda pre''')
sub("R[PF, base_n:]", "R[PF, base_n:base_n + NG]"); sub('''d["reg"] = ''', '''d.update(extra(R)); d["reg"] = '''); sub("P_ = [dg, db, do]", "P_ = [dg, db, do, dr]"); sub('"params": [dg, do]', '"params": [dg, do, dr]')
sub('torch.save({k:', 'new["ring"] = dr.detach().clone(); print("ring strengths PFG, ExR3, FB6A/D", dr.exp().detach().cpu().numpy().round(2).tolist(), "push effects on hDeltaK", extra.D, "brakes clean / smell", [(round(float(R[i][:, C["none"]].mean()), 1), round(float(R[i][:, C["s45"]].mean()), 1)) for i in BR]); torch.save({k:')
exec(compile(s, "nav3", "exec"))
