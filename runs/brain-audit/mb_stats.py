import json,numpy as np
from scipy.stats import t
d=json.load(open("runs/brain-audit/out/mb_test.json"));q=list(d)
for w in ("0-340 ms","340-1000 ms","1-2 s"):
    f=np.array([d[k]["as fitted"][w]["X"] for k in q]);r=np.array([d[k]["random cells"][w]["X"] for k in q])
    for a in d[q[0]]:
        x=np.array([d[k][a][w]["X"] for k in q]);h=t.ppf(.975,len(q)-1)*x.std(ddof=1)/len(q)**.5
        g=x-r;hg=t.ppf(.975,len(q)-1)*g.std(ddof=1)/len(q)**.5
        print(w,a,x.round(2),"mean %.2f (%.2f to %.2f)"%(x.mean(),x.mean()-h,x.mean()+h),"| minus random %.2f (%.2f to %.2f)"%(g.mean(),g.mean()-hg,g.mean()+hg))
