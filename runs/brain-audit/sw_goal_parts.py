"""OBSERVATION. Turn asked for by each PFL3 input type: how well its drive fits the heading drive, left minus right, wind left minus wind right. Negative = toward the wind (right minus left cells turn)."""
import sys
from common import *
from fly_reembodiment.brain.ratemodel import load_wiring
w=load_wiring("left_orns+even"); ty=w.table.type.fillna("").astype(str).to_numpy().astype("U40"); sd=w.side; tot=np.asarray(abs(w.W).sum(1)).ravel()
F=np.exp(-2j*np.pi*np.arange(8)/8); P=np.flatnonzero(ty=="PFL3"); L=sd[P]=="left"
for l in sys.argv[1:]:
    z=torch.load(OUT/(f"{l}.pt" if l[0]=="Q" else f"v6/{l}.pt"),map_location="cpu",weights_only=True); g,o=(np.exp(z[k].numpy()[w.type_index]) for k in ("log_gain","log_out"))
    q=np.load(OUT/f"sw_{l}.npz"); R=np.zeros((2,len(ty),56),np.float32); R[:,q["keep"]]=q["A"][:,1]; M=w.W[P].multiply((g[P]/tot[P])[:,None]).tocsr(); out={}
    for v in (0,1):
        dr=lambda c:np.einsum("cha,h->ca",np.asarray(M[:,np.flatnonzero(c)]@(R[v]*o[:,None])[np.flatnonzero(c)]).reshape(len(P),8,7),F)/4
        h=dr(np.isin(ty,["EPG","Delta7","PEN_a(PEN1)","PEN_b(PEN2)","EPGt"]))
        for t in ("FC2A","FC2B","FC2C","hDeltaC","hDeltaH","hDeltaG","hDeltaJ","hDeltaA","hDeltaI","hDeltaM","PFNp_a","PFNp_b","PFNp_c","FC1A"):
            G=dr(ty==t); a=abs(G)*np.cos(np.angle(G*np.conj(h))); c=a[L].mean(0)-a[~L].mean(0); out.setdefault(t,[]).append((round(float(np.mean([c[0]-c[1],c[2]-c[3]])/2),1),round(float(abs(G).mean()),1)))
    print(l,{t:v for t,v in out.items() if max(x[1] for x in v)>=1})
