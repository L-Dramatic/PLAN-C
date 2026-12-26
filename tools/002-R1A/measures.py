"""Pure arithmetic and independent byte-prefix tests. No model imports."""
from math import fsum,isfinite
from itertools import combinations
import json
TOL=1e-10
def require(test,code="invariant"):
    if not test:raise ValueError(code)
def equal(x,y):
    require(isfinite(x) and isfinite(y) and abs(x-y)<=TOL,"numeric")
def relation(space_c,space_b,compact_c,compact_b):
    require(space_c==space_b,"space conflict")
    if compact_c==compact_b:return "a" if space_c==compact_c else "b"
    if space_c==compact_c:return "c"
    if space_c==compact_b:return "d"
    return "e"
def top(lo,hi):
    require(len(lo)==len(hi)>1 and all(0<=x<=y<=1+TOL for x,y in zip(lo,hi)))
    return next((i for i,x in enumerate(lo) if all(x>y for j,y in enumerate(hi) if i!=j)),None)
def category(start,end,spans,reachable):
    require(start>=0 and end>start and reachable)
    regions=set()
    for i in reachable:
        left,right=spans[i]
        if end<=left:regions.add("shell")
        elif start>=right:regions.add("tail")
        elif left<=start and end<=right:regions.add("name")
        else:regions.add("boundary")
    return regions.pop() if len(regions)==1 else "boundary"
def verify_order(names,pair,fmt,vocab):
    require(len(set(names))==len(names)==len(pair),"order")
    prefix=b'{"name":'+(b' ' if fmt=="space" else b'')+b'"'
    raw=[];spans=[]
    for name,(ids,alts) in zip(names,pair):
        encoded=json.dumps(name,ensure_ascii=False).encode()[1:-1]
        word=prefix+encoded+b'",'
        for path in [ids]+[p for p,_ in alts]:
            require(b"".join(vocab[t] for t in path)==word,"candidate order")
        raw.append(word)
        spans.append((len(prefix),len(prefix)+len(encoded)))
    return raw,spans
def tv(x,y):return fsum(abs(a-b) for a,b in zip(x,y,strict=True))/2
def envelope(fixed,front):
    n=len(fixed)
    require(2<=n<=4 and min(fixed)>=0)
    equal(fsum(fixed)+fsum(w for w,r in front),1)
    masks=[]
    for w,r in front:
        require(w>=0 and len(set(r))==len(r)>1 and min(r)>=0 and max(r)<n)
        masks.append((w,sum(1<<i for i in r)))
    bounds=[]
    for sub in range(1<<n):
        val=fsum(p for i,p in enumerate(fixed) if sub&(1<<i))
        low=val+fsum(w for w,r in masks if not r&~sub)
        high=val+fsum(w for w,r in masks if r&sub)
        require(-TOL<=low<=high+TOL and high<=1+TOL)
        bounds.append((max(0,min(1,low)),max(0,min(1,high))))
    return bounds
def distance(a,b):
    require(len(a)==len(b))
    lo=max(x[0]-y[1] for x,y in zip(a,b))
    hi=max(x[1]-y[0] for x,y in zip(a,b))
    return min(1,max(0,lo)),min(1,max(0,hi))
def cross_check(a,b):
    result=distance(a,b)
    for x,y in zip(result,distance(b,a)):equal(x,y)
    require(0<=result[0]<=result[1]<=1)
    return result
def marginal(d):
    r=d["result"]
    c=r["C"]
    b=d["snapshot"]["B"]
    bounds=envelope(b["settled"],[(v[1],v[2]) for h,v in d["pending"]])
    lo,hi=map(list,zip(*(bounds[1<<i] for i in range(len(c)))))
    for side,vals in [("lo",lo),("hi",hi)]:
        for x,y in zip(vals,b[side],strict=True):equal(x,y)
    winner=top(b["lo"],b["hi"])
    require(winner==b["top"],"winner")
    raw=distance(bounds,envelope(c,[]))
    interval=d["snapshot"]["metrics"]["D"]
    equal(raw[0],interval[0])
    equal(max(raw[0],min(raw[1],r["base"]["epsilon"])),interval[1])
    return bounds,interval,c.index(max(c)),winner
def analyze_paths(d,pair,raw,spans,vocab,rev):
    r=d["result"]
    pick=r["choices"]
    require(pick["S"]["path"]==pick["C"]["path"] and pick["S"]["tool"]==pick["C"]["tool"],"S consistency")
    canonical=[tuple(x[0]) for x in pair]
    scores={tuple(h):{int(k):x for k,x in z.items()} for h,z,_ in d["raw"]["scores"]}
    def decode(h):return b"".join(vocab[t] for t in h)
    def targets(prefix):return [i for i,s in enumerate(raw) if s.startswith(prefix)]
    def legal(h,arm):
        if arm=="C":
            reach=[i for i,p in enumerate(canonical) if p[:len(h)]==h]
            return reach,{canonical[i][len(h)] for i in reach if len(canonical[i])>len(h)}
        stem=decode(h)
        reach=targets(stem)
        allowed={rev[s] for i in reach for j in range(len(stem)+1,len(raw[i])+1)
                 if (s:=raw[i][len(stem):j]) in rev}
        return reach,allowed
    def play(arm):
        h=()
        first=None
        while True:
            reach,ids=legal(h,arm)
            require(reach,"missing reach")
            if len(reach)==1 and first is None:first=len(h)
            if not ids:break
            require(h in scores and ids<=scores[h].keys(),"missing score")
            h+=(min(ids,key=lambda i:(-scores[h][i],i)),)
        require(reach==[pick[arm]["tool"]] and list(h)==pick[arm]["path"] and decode(h)==raw[reach[0]])
        return h,first
    cp,ct=play("C")
    bp,bt=play("B")
    event="identical" if cp==bp else "reroute" if pick["C"]["tool"]==pick["B"]["tool"] else "switch"
    orig=r["changes"]["CB"]
    require(event==orig["event"])
    info=dict(event=event)
    if cp!=bp:
        j=next(i for i,(c,b) in enumerate(zip(cp,bp)) if c!=b)
        common=bp[:j]
        cr,allowed=legal(common,"C")
        br,full=legal(common,"B")
        require(set(cr)<=set(br) and allowed<full and bp[j] in full-allowed,"departure")
        stem=decode(common);word=decode(bp[:j+1])
        reach=targets(word)
        region=category(len(stem),len(word),spans,reach)
        require((j,region,len(reach))==(orig["gap_index"],orig["kind"],orig["reach"]))
        require(j+1==bt if len(reach)==1 and len(br)>1 else True)
        info.update(region=region,index=j,c_unique=ct,b_unique=bt,
                    c_when="before" if ct<=j else "at" if ct==j+1 else "later",
                    b_when="before" if bt<=j else "at" if bt==j+1 else "later",
                    reach=len(reach),start=len(stem),end=len(word))
    weights={k+"_"+z:[] for k in ("shell","boundary","name","tail") for z in ("single","multi")}
    for e in r["base"]["exits"]:
        h=tuple(e["h"])
        stem=decode(h[:-1]);word=decode(h)
        ids=targets(word)
        region=category(len(stem),len(word),spans,ids)
        require(ids==e["R"] and region==e["kind"] and h[-1] not in legal(h[:-1],"C")[1],"exit")
        weights[region+("_multi" if len(ids)>1 else "_single")].append(e["w"])
    masses={k:fsum(v) for k,v in weights.items()}
    m=fsum(x for k,x in masses.items() if k.endswith("_multi"))
    residual=fsum(masses[k+"_multi"] for k in ("shell","boundary","tail"))
    equal(m-masses["name_multi"],residual)
    equal(fsum(masses.values()),r["base"]["epsilon"])
    masses.update(epsilon=r["base"]["epsilon"],multi=m,M=masses["name_multi"],outside=residual)
    return info,masses
