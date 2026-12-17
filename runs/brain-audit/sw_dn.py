"""OBSERVATION. Does any descending type carry smell x wind-side with one sign in all brains? usage: sw_dn.py Q31 ..."""
import sys
from common import *
from fly_reembodiment.brain.ratemodel import load_wiring
w=load_wiring("left_orns+even"); ty=w.table.type.fillna("").astype(str).to_numpy().astype("U40"); sd=w.side; sup=w.table.superclass.fillna("").astype(str).to_numpy()
con=lambda y: np.mean([(y[...,2*i]-y[...,2*i+1])/2 for i in range(3)],0).mean(-1)
T=[t for t in np.unique(ty[sup=="descending_neuron"]) if t and ((ty==t)&(sd=="left")).any() and ((ty==t)&(sd=="right")).any()]; O=[]
for l in sys.argv[1:]:
    q=np.load(OUT/f"sw_{l}.npz"); R=np.zeros((2,len(ty),56),np.float32); R[:,q["keep"]]=q["A"][:,1]; R=R.reshape(2,len(ty),8,7)
    O.append([[con(R[s][(ty==t)&(sd=="left")].mean(0)-R[s][(ty==t)&(sd=="right")].mean(0)) for s in (0,1)] for t in T])
O=np.array(O); W=O[:,:,0]; X=O[:,:,1]-W
for n,V in (("X",X),("W",W)):
    same=abs(np.sign(V).sum(0))==len(O); m=abs(V).min(0)*same
    print(n,"descending types",len(T),"| same sign and >=1 Hz in all",int((m>=1).sum()),"| any brain >=1 Hz",int((abs(V)>=1).any(0).sum()))
    for i in np.argsort(-m)[:8]: print("   ",T[i],V[:,i].round(2).tolist())
for t in ("DNa02","DNa01","DNa03","DNb05","DNg13","DNb06","DNae005","DNp09"):
    if t in T: i=T.index(t); print(t,"W",W[:,i].round(2).tolist(),"X",X[:,i].round(2).tolist())
