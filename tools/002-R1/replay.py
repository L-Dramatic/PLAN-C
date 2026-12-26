"""Local private audit. Rebuild paths and greedy choices without model evaluation."""
import math,collections
from freeze import load
from language import Byte,strings,trees
from records import close,require,variation,distribution
def vocabularies(p):
    codes=[i for i in range(256) if 33<=i<=126 or 161<=i<=172 or 174<=i<=255]
    bytecodes=codes+[i for i in range(256) if i not in codes]
    inv=dict(zip(map(chr,codes+list(range(256,512-len(codes)))),bytecodes))
    vocab={i:bytes(inv[c] for c in s) for s,i in load(p)["model"]["vocab"].items()}
    return vocab,{v:k for k,v in vocab.items()}
def audit(q,pair,fmt,d,vocab,rev):
    r=d["result"]
    state=Byte(strings(q,fmt),vocab,rev)
    cs=trees(pair)
    scores={tuple(h):({int(i):x for i,x in z.items()},den) for h,z,den in d["raw"]["scores"]}
    require(len(scores)==len(d["raw"]["scores"]))
    seen=set(scores)
    near=set()
    def probs(h,A):
        z=scores[h][0]
        mx=max(z[i] for i in A)
        den=math.fsum(math.exp(z[i]-mx) for i in A)
        return {i:math.exp(z[i]-mx)/den for i in A}
    for h,logmass in d["legal_logmass"]:
        h=tuple(h)
        z,den=scores[h]
        require(set(z)==state.state(h)[1])
        require(math.isfinite(den) and all(math.isfinite(v) and v<=den+1e-10 for v in z.values()))
        for k,l in zip("CSB",(*cs,state)):
            A=l.state(h)[1] if k=="B" or h in l.A else None
            if not A:continue
            a=sorted((z[i] for i in A),reverse=True)
            close(logmass[k],a[0]+math.log(math.fsum(math.exp(v-a[0]) for v in a))-den)
            if len(a)>1 and a[0]-a[1]<=1e-4:near.add(h)
    require(near<={tuple(v["h"]) for v in d["raw"]["checks"]})
    for k,obj in zip("CSB",(*cs,state)):
        h=()
        gaps=[]
        while True:
            seen.add(h)
            reach,A=obj.state(h)
            if not A:break
            descending=sorted(A,key=lambda t:(-scores[h][0][t],t))
            if len(A)>1:gaps.append(scores[h][0][descending[0]]-scores[h][0][descending[1]])
            h+=(descending[0],)
        choice=r["choices"][k]
        require(reach=={choice["tool"]} and list(h)==choice["path"] and min(gaps,default=None)==choice["gap"])
    require(d["masks"]["counts"]["checked"]==len({h[:i] for h in seen for i in range(len(h)+1)}))
    for k,obj in zip("CS",cs):
        marginal=[0.]*obj.n
        queue=[((),1.)]
        while queue:
            h,p=queue.pop()
            reach,A=obj.state(h)
            if len(reach)==1:
                marginal[next(iter(reach))]+=p
                continue
            queue.extend((h+(t,),p*pr) for t,pr in probs(h,A).items())
        close(variation(marginal,r[k]),0)
    c=cs[0]
    paths=sorted(c.paths,key=c.paths.get)
    first=next(j for j,col in enumerate(zip(*paths)) if len(set(col))>1)
    for i,path in enumerate(paths):
        score=math.fsum(scores[path[:j]][0][path[j]]-scores[path[:j]][1] for j in range(first,len(path)))
        close(r["full"]["sums"][i],score)
        close(r["full"]["means"][i],score/(len(path)-first))
    for k in ("sum","mean"):
        vals=r["full"][k+"s"]
        terms=[math.exp(x-max(vals)) for x in vals]
        close(variation([v/math.fsum(terms) for v in terms],r["full"][k+"_p"]),0)
    for arm,target in [("S_first",cs[1]),("base",state)]:
        base=r[arm]
        weights={():1.}
        exits={tuple(v["h"]):v for v in base["exits"]}
        require(len(exits)==len(base["exits"]))
        for h in sorted(c.A,key=len):
            for t,u in probs(h,target.state(h)[1]).items():
                g=h+(t,)
                w=weights[h]*u
                if t in c.A[h]:
                    weights[g]=w
                    if g in c.paths:close(w,base["k"][c.paths[g]])
                else:
                    e=exits.pop(g)
                    close(e["w"],w)
                    ids=sorted(target.state(g)[0])
                    require(e["R"]==ids)
                    scale=math.fsum(r["C"][a] for a in ids)
                    if scale>1e-280:close(variation(e["f"],[r["C"][a]/scale for a in ids]),0)
        require(not exits)
    settled=r["base"]["k"].copy()
    hybrid=settled.copy()
    active={}
    is_m=set()
    def put(h,i,m):
        R=state.state(h)[0]
        if len(R)>1:active[h]=(i,m)
        else:
            t=next(iter(R))
            settled[t]+=m
            if i in is_m:hybrid[t]+=m
    for i,e in enumerate(r["base"]["exits"]):
        if e["kind"]=="name" and len(e["R"])>1:is_m.add(i)
        else:
            for t,v in zip(e["R"],e["f"]):hybrid[t]+=v*e["w"]
        put(tuple(e["h"]),i,e["w"])
    for step in d["trace"]:
        h=tuple(step["h"])
        require(math.fsum(x[1] for x in active.values())>.001-1e-10)
        i,m=active.pop(h)
        require(i==step["index"] and sorted(state.state(h)[0])==step["R"])
        close(step["mass"],m)
        require(all(v<=m+1e-10 for _,v in active.values()))
        for t,u in probs(h,state.state(h)[1]).items():put(h+(t,),i,m*u)
    require(len(active)==len(d["pending"]))
    for h,(i,w,ids) in d["pending"]:
        j,m=active.pop(tuple(h))
        require(i==j and sorted(state.state(tuple(h))[0])==ids)
        close(m,w)
    for k,p in [("B",settled),("H",hybrid)]:close(variation(p,d["snapshot"][k]["settled"]),0)
    return dict(near=len(near),histories=len(scores),checks=len(d["raw"]["checks"]),
                max_probability_error=max((x["p"] for x in d["raw"]["checks"]),default=0.))
