"""Second evaluation by partition ratios and recorded first-exit weights."""
import math
from itertools import combinations

def check(c,b,cache,pc,base,rule,edge,got,leaf,masks):
    errors=[]
    def same(x,y):
        diff=abs(x-y)
        if not diff<=1e-10:raise ArithmeticError("independent")
        errors.append(diff)
    def z(h,ids):
        vals=[cache[h][t] for t in ids]
        pivot=max(vals)
        return pivot+math.log(sum(math.exp(x-pivot) for x in vals))
    dropped=set()
    for e in base["exits"]:
        g=tuple(e["h"])
        if e["kind"]=="shell" and (rule=="J2" or (g[:-1],g[-1])==edge):dropped.add(g)
    assert dropped=={h+(t,) for h,v in masks.items() for t in v}
    ratios={}
    for h,ids in c.A.items():
        valid=[t for t in cache[h] if h+(t,) not in dropped]
        denom=z(h,valid)
        ratios[h]=(z(h,ids)-denom,z(h,cache[h])-denom)
    def product(path,side):
        return math.exp(math.fsum(ratios[path[:i]][side] for i in range(len(path))))
    reconstructed=[0.]*c.n
    for path,index in c.paths.items():
        reconstructed[index]=pc[index]*product(path,0)
        same(reconstructed[index],leaf[index])
        same(base["k"][index]*product(path,1),leaf[index])
    rest=[]
    for e in base["exits"]:
        g=tuple(e["h"])
        if g not in dropped:rest.append((e["w"]*product(g,1),set(e["R"])))
    same(sum(w for w,r in rest),got["r"])
    same(1-sum(reconstructed),got["r"])
    universe=set(range(c.n))
    def floor(a):
        return sum(reconstructed[j] for j in a)+sum(w for w,r in rest if r<=a)
    low=high=0.
    for n in range(c.n+1):
        for s in combinations(universe,n):
            ref=sum(pc[i] for i in s)
            low=max(low,floor(set(s))-ref)
            high=max(high,1-floor(universe.difference(s))-ref)
    same(low,got["tv_lo"]);same(high,got["tv_hi"])
    hist=()
    while True:
        reach=b.state(hist)[0]
        if len(reach)==1 or hist not in cache:break
        order=sorted(cache[hist],key=lambda u:(-cache[hist][u],u))
        hist+=(next(u for u in order if hist+(u,) not in dropped),)
    assert sorted(reach)==got["reach"]
    return max(errors)
