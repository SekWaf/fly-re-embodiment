"""OBSERVATION. What PFL3 receives: heading drive and goal (FC2) drive, their angle and size, and what turn they should give."""
import sys
from common import *
from fly_reembodiment.brain.ratemodel import load_wiring
w=load_wiring("left_orns+even"); ty=w.table.type.fillna("").astype(str).to_numpy().astype("U40"); sd=w.side; tot=np.asarray(abs(w.W).sum(1)).ravel()
F=np.exp(-2j*np.pi*np.arange(8)/8); st=lambda *q: np.any([np.char.startswith(ty,x) for x in q],0)
P=np.flatnonzero(ty=="PFL3"); L=sd[P]=="left"; fc=st("FC2"); self_=ty=="PFL3"; rest=~fc&~self_
WN=[45,-45,90,-90,120,-120]
for l in sys.argv[1:]:
    z=torch.load(OUT/(f"{l}.pt" if l[0]=="Q" else f"v6/{l}.pt"),map_location="cpu",weights_only=True); g,o,b=(np.exp(z["log_gain"].numpy()[w.type_index]),np.exp(z["log_out"].numpy()[w.type_index]),z["bias"].numpy()[w.type_index] if "bias" in z else np.zeros(len(ty)))
    q=np.load(OUT/f"sw_{l}.npz"); R=np.zeros((2,len(ty),56),np.float32); R[:,q["keep"]]=q["A"][:,1]
    M=w.W[P].multiply((g[P]/tot[P])[:,None]).tocsr()
    print("==",l,"PFL3 gain %.2f bias %.1f"%(g[P[0]],b[P[0]]),"| contacts share FC2 %.2f self %.2f"%tuple(np.asarray(abs(w.W[P]).sum(1)).ravel().sum()**-1*np.array([abs(w.W[P][:,np.flatnonzero(k)]).sum() for k in (fc,self_)])))
    for v,nm in ((0,"clean"),(1,"vinegar")):
        r=R[v]*o[:,None]; dr={k:np.asarray(M[:,np.flatnonzero(c)]@r[np.flatnonzero(c)]).reshape(len(P),8,7) for k,c in (("goal",fc),("self",self_),("other",rest))}
        h,G_,S_=(np.einsum("cha,h->ca",dr[k],F)/4 for k in ("other","goal","self"))
        act=R[v][P].reshape(len(P),8,7)
        al=np.cos(np.angle(G_*np.conj(h)))*abs(G_); con=[float(al[L,a].mean()-al[~L,a].mean()) for a in range(6)]
        act_=[float(act[L][:,:,a].mean()-act[~L][:,:,a].mean()) for a in range(6)]
        print(f" {nm:8s} peak drive Hz: other {abs(h).mean():5.1f} goal {abs(G_).mean():5.1f} self {abs(S_).mean():5.1f} | mean drive other {dr['other'].mean():6.1f} goal {dr['goal'].mean():5.1f} self {dr['self'].mean():5.1f} | goal-heading fit left-right, wind 45 -45 90 -90 120 -120",np.round(con,1).tolist(),"| PFL3 left-right Hz",np.round(act_,1).tolist(),"| rate",round(float(act.mean()),1))
    d=np.asarray(M.multiply((R[1]*o[:,None])[:,:42].mean(1)[None]).sum(0)).ravel(); c={t:round(float(d[ty==t].sum())/len(P),2) for t in np.unique(ty[np.abs(d)>0])}
    print("  biggest mean drives in vinegar",sorted(c.items(),key=lambda x:-abs(x[1]))[:8])
