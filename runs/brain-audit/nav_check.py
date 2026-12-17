import sys; sys.path.insert(0, "runs/brain-audit")
from nav_numbers import *
M, L = Book("mussells_source.xlsx"), Book("lanz_source.xlsx")
def tab(b, n): return np.array([[np.nan if not isinstance(x, float) else x for x in (q + [None] * 8)[:8]] for q in b.rows(n)[1:] if q])
t = tab(M, "ED_Fig_6e")[:, :3]; t = t[np.isfinite(t[:, 0])]; c = [t[t[:, 0] == i, 2] for i in np.unique(t[:, 0])]; lo = np.array([np.nanmin(x) for x in c]); hi = np.array([np.nanmax(x) for x in c])
print("PFL3 cells", len(c), "trough %.2f+-%.2f peak %.2f+-%.2f diff %.2f+-%.2f" % (lo.mean(), lo.std(ddof=1), hi.mean(), hi.std(ddof=1), (hi - lo).mean(), (hi - lo).std(ddof=1)))
al = []   # shape around the peak, 15 deg bins
for i in np.unique(t[:, 0]): y = t[t[:, 0] == i][np.argsort(t[t[:, 0] == i][:, 1]), 2]; al.append(np.roll(y, 12 - int(np.nanargmax(y)))) if len(y) == 24 else None
print("mean tuning aligned to peak", np.round(np.nanmean(al, 0), 1))
print("stim turn", M.rows("Fig_5h")[:25])
for n in ("Fig 1f", "Fig 1g"): x = np.array([q[:3] for q in L.rows(n)[1:] if len(q) >= 3 and all(isinstance(v, float) for v in q[:3])]); print(n, x.mean(0).round(3), "wind/base %.2f odor/wind %.2f +- %.2f" % ((x[:, 1] / x[:, 0]).mean(), (x[:, 2] / x[:, 1]).mean(), (x[:, 2] / x[:, 1]).std(ddof=1)))
m = sio.loadmat(D + "ConjDataBridge.mat"); np.set_printoptions(linewidth=200); print(m["conjspikesLbridge"].round(1)); print(m["conjspikesRbridge"].round(1))
