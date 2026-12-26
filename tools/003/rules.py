"""Offline finite-tree interventions. Never request a score for a different history."""
from math import exp,fsum,log,isfinite
from collections import defaultdict

EPS=1e-10
def need(value,label="invariant"):
    if not value:raise ValueError(label)
def close(a,b):
    need(isfinite(a) and isfinite(b) and abs(a-b)<=EPS,"tolerance")
def distribution(scores,allowed):
    ids=sorted(allowed)
    need(ids and all(t in scores and isfinite(scores[t]) for t in ids),"coverage")
    peak=max(scores[t] for t in ids)
    weights=[exp(scores[t]-peak) for t in ids]
    total=fsum(weights)
    return {t:w/total for t,w in zip(ids,weights)}
def choose(scores,allowed):
    need(allowed and allowed<=scores.keys(),"winner coverage")
    return min(allowed,key=lambda t:(-scores[t],t))
def on_shell(b,h,reach):
    need(reach)
    end=len(b.raw(h))
    return all(end<=b.spans()[i][0] for i in reach)
def deleted(c,b,h,strategy,common):
    if h not in c.A:return set()
    ordinary=b.state(h)[1]
    need(c.A[h]<=ordinary)
    eligible=ordinary-c.A[h]
    if strategy=="J1":
        need(common is not None,"unidentified J1")
        prefix,t=common
        eligible={t} if h==prefix and t in eligible else set()
    else:need(strategy=="J2")
    return {t for t in eligible if on_shell(b,h+(t,),b.state(h+(t,))[0])}
def constrained(c,b,h,strategy,common):
    return b.state(h)[1]-deleted(c,b,h,strategy,common)
def condition(c,b,scores,base):
    # A mandatory prefix need not be the longest common prefix.
    starts={x[0] for x in b.spans()}
    if len(starts)!=1:return None
    stop=next(iter(starts))
    h=()
    survival=1.
    while len(b.raw(h))<stop:
        if len(c.A.get(h,()))!=1:return None
        t,=c.A[h]
        extra=b.state(h)[1]-{t}
        if any(not on_shell(b,h+(u,),b.state(h+(u,))[0]) for u in extra):return None
        survival*=distribution(scores[h],b.state(h)[1])[t]
        h+=(t,)
    if len(b.raw(h))!=stop or len(c.R[h])!=c.n or survival<=0:return None
    outside=[]
    for x in base["exits"]:
        g=tuple(x["h"])
        shell=on_shell(b,g,b.state(g)[0])
        if shell!=(x["kind"]=="shell"):raise ValueError("region")
        if not shell:
            need(g[:len(h)]==h,"mandatory chain")
            outside.append(x["w"])
    return dict(survival=survival,prediction=fsum(outside)/survival)
def greedy(c,b,scores,strategy,common):
    h=()
    touched=diverted=0
    while True:
        reachable,allowed=b.state(h)
        if len(reachable)==1 or h not in scores:
            return dict(reach=sorted(reachable),visited=touched,diverted=diverted,
                        complete=not allowed,missing=len(reachable)>1,off_tree=h not in c.R)
        block=deleted(c,b,h,strategy,common)
        touched+=bool(block)
        diverted+=choose(scores[h],allowed) in block
        h+=(choose(scores[h],allowed-block),)
def certificate(r,kg,m):
    return r+EPS<kg,r+EPS<2.**(-m)
def resolve(g,observation,certs):
    ids=observation["reach"]
    need(ids and (not any(certs) or g in ids),"certificate conflict")
    if len(ids)==1:return ids[0],"direct"
    if any(certs):return g,"certificate"
    return None,"unknown"
def frontier(k,exits,pc):
    settled=k.copy()
    pending=[]
    for w,ids in exits:
        if len(ids)==1:settled[next(iter(ids))]+=w
        else:pending.append((w,ids))
    close(fsum(settled)+fsum(w for w,_ in pending),1)
    low=high=0.
    n=len(pc)
    for mask in range(1<<n):
        subset={i for i in range(n) if mask&(1<<i)}
        gap=fsum(settled[i]-pc[i] for i in subset)
        low=max(low,gap+fsum(w for w,ids in pending if ids<=subset))
        high=max(high,gap+fsum(w for w,ids in pending if ids&subset))
    return low,min(1.,high),fsum(w for w,_ in pending)
def calculate(c,b,scores,pc,base,g,strategy,common):
    m=c.n
    need(len(c.paths)==m and sorted(c.paths.values())==list(range(m)) and not set(c.paths)&set(c.A))
    close(fsum(pc),1)
    need(pc[g]+EPS>=2.**(1-m),"canonical bound")
    arrival={():1.}
    k=[0.]*m
    exits=[]
    masks={}
    removed=locations=0
    for h in sorted(c.A,key=lambda p:(len(p),p)):
        edges=c.A[h]
        full=b.state(h)[1]
        need(h in scores and set(scores[h])==set(full) and edges<=full,"canonical coverage")
        mask=deleted(c,b,h,strategy,common)
        need(mask<=full-edges)
        masks[h]=mask
        locations+=bool(mask);removed+=len(mask)
        prob=distribution(scores[h],full-mask)
        for t,p in prob.items():
            child=h+(t,)
            w=arrival[h]*p
            if t not in edges:exits.append((w,b.state(child)[0]))
            elif child in c.paths:k[c.paths[child]]=w
            else:arrival[child]=w
    r=fsum(x for x,_ in exits)
    conservation=abs((1-fsum(k))-r)
    close(r,1-fsum(k))
    need(0<=r<=base["epsilon"]+EPS,"mass monotonicity")
    for kb,kj,p in zip(base["k"],k,pc,strict=True):
        need(0<=kb<=kj+EPS and 0<=kj<=p+EPS,"leaf monotonicity")
    lower,upper,uncertain=frontier(k,exits,pc)
    need(lower<=upper+EPS and upper<=r+EPS,"TV cap")
    upper=max(lower,min(r,upper))
    obs=greedy(c,b,scores,strategy,common)
    certs=certificate(r,k[g],m)
    pick,status=resolve(g,obs,certs)
    return dict(pick=pick,status=status,trigger=bool(removed),locations=locations,removed=removed,
                r=r,kg=k[g],leaf_cert=certs[0],count_cert=certs[1],residual=uncertain,
                tv_lo=lower,tv_hi=upper,conservation=conservation,**obs),k,masks

def pair_interval(c_tv,rs,rt):
    return max(0.,c_tv-rs-rt),min(1.,c_tv+rs+rt)
def change_bounds(left,right):
    a={left["pick"]} if left["pick"] is not None else set(left["reach"])
    b={right["pick"]} if right["pick"] is not None else set(right["reach"])
    return int(a.isdisjoint(b)),int(len(a|b)>1)
