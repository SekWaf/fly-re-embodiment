"""OBSERVATION, not planned before: does each goal-circuit type hold the wind's direction in the fly's compass frame?
Per cell the first harmonic over the 8 headings, at each wind angle. A heading cell does not move when the wind moves;
a cell holding world wind direction moves by the full wind angle. Shift from wind -45 to +45: 0 = heading only, +-90 = wind direction."""
import sys
from common import *
from fly_reembodiment.brain.ratemodel import load_wiring
w=load_wiring("left_orns+even"); ty=w.table.type.fillna("").astype(str).to_numpy(); sd=w.side
H=np.exp(-2j*np.pi*np.arange(8)/8)
G=["PFNa","PFNd","PFNv","PFNm","PFNp","hDeltaB","hDeltaC","hDeltaD","hDeltaE","hDeltaH","hDeltaJ","hDeltaK","PFG","vDeltaA","FC1","FC2A","FC2B","FC2C","FC3","PFL2","PFL3","PFR"]
LAB=sys.argv[1:]; D={}
for l in LAB:
    z=np.load(OUT/f"sw_{l}.npz"); R=np.zeros((2,len(ty),56),np.float32); R[:,z["keep"]]=z["A"][:,1]; D[l]=R.reshape(2,len(ty),8,7)
print("columns: shift -45->45, shift -90->90 (want +-180), [same-ness 0-1], mean first-harmonic size Hz; clean | vinegar")
for g in G:
    c=np.flatnonzero(np.char.startswith(ty.astype("U40"),g))
    if not len(c): continue
    out=[]
    for l in LAB:
        s=[]
        for v in (0,1):
            P=np.einsum("cha,h->ca",D[l][v][c],H)/4
            def sh(a,b):
                q=np.conj(P[:,b])*P[:,a]; return np.degrees(np.angle(q.sum())),abs(q.sum())/max(abs(q).sum(),1e-9)
            a1,k1=sh(0,1); a2,k2=sh(2,3); s.append(f"{a1:4.0f},{a2:4.0f} [{k1:.1f}] {abs(P[:,:6]).mean():4.1f}")
        out.append(" | ".join(s))
    print(f"{g:8s} n{len(c):3d}  "+"  ||  ".join(out))

