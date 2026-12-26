"""Exact finite paths, first departures and certified truncated continuation accounting."""
from collections import defaultdict
from math import exp,log,fsum,isfinite
TOL=1e-10
def near(x,y):
    assert abs(x-y)<=TOL,(x,y)
def check(p):
    assert all(isfinite(x) and x>=0 for x in p)
    near(fsum(p),1.)
    return p
def tv(p,q):
    return .5*fsum(abs(x-y) for x,y in zip(p,q,strict=True))
def lse(xs):
    m=max(xs)
    return m+log(fsum(exp(x-m) for x in xs))
def soft(xs):
    z=lse(xs)
    return check([exp(x-z) for x in xs])
def best(p):
    return max(range(len(p)),key=p.__getitem__)
def norm(z,ids):
    assert ids
    vs=sorted(ids)
    a=[z[i] for i in vs]
    return dict(zip(vs,soft(a))),lse(a)
def winner(z,ids):
    v=sorted(ids,key=lambda i:(-z[i],i))
    return v[0],z[v[0]]-z[v[1]] if len(v)>1 else None

class Trie:
    def __init__(self,paths):
        self.R=defaultdict(set)
        self.A=defaultdict(set)
        self.paths={}
        for h,a in paths:
            h=tuple(h)
            assert h and self.paths.setdefault(h,a)==a
            for j in range(len(h)+1):
                self.R[h[:j]].add(a)
                if j<len(h):self.A[h[:j]].add(h[j])
        assert not set(self.paths)&self.A.keys()
        self.n=len(self.R[()])
        assert self.R[()]==set(range(self.n))
    def state(self,h):
        assert h in self.R
        return self.R[h],self.A.get(h,set())
    def exact(self,score,tag):
        p=[0.]*self.n
        logs=[[] for _ in p]
        def visit(h,m):
            r,ids=self.state(h)
            if len(r)==1:
                p[next(iter(r))]+=m
                return
            for i,v in norm(score(h,tag),ids)[0].items():visit(h+(i,),m*v)
        visit((),1.)
        seen=set()
        for path,a in self.paths.items():
            s=0.
            for j,i in enumerate(path):
                h=path[:j]
                if len(self.R[h])==1:break
                z=score(h,tag)
                s+=z[i]-lse([z[v] for v in sorted(self.A[h])])
            else:h=path
            if h not in seen:
                seen.add(h)
                logs[a].append(s)
        lp=[lse(ll) for ll in logs]
        err=tv(p,check(list(map(exp,lp))))
        near(err,0)
        return check(p),lp,err

def classify(start,end,spans,tools):
    kinds=set()
    for a in tools:
        l,r=spans[a]
        kinds.add("shell" if end<=l else "tail" if start>=r else "name" if l<=start<end<=r else "boundary")
    return next(iter(kinds)) if len(kinds)==1 else "boundary"

def first(c,target,score,tag,lp,category):
    k=[0.]*c.n
    exits=[]
    ratios={}
    def visit(h,m):
        r,ids=c.state(h)
        rt,j=target(h)
        assert r<=rt and ids<=j
        if not ids:
            assert r==rt and not j
            k[c.paths[h]]+=m
            return
        z=score(h,tag)
        prob,b=norm(z,j)
        ratios[h]=lse([z[t] for t in sorted(ids)])-b
        for i,w in prob.items():
            g=h+(i,)
            if i in ids:visit(g,m*w)
            else:
                rr=sorted(target(g)[0])
                assert rr and set(rr)<=rt
                exits.append(dict(h=g,w=m*w,R=rr,kind=category(h,g,rr),
                    c_parent=len(r),b_parent=len(rt),f=soft([lp[a] for a in rr])))
    visit((),1.)
    via=[0.]*c.n
    for path,a in c.paths.items():
        via[a]+=exp(lp[a]+fsum(ratios[path[:j]] for j in range(len(path))))
    err=max(abs(a-b) for a,b in zip(k,via))
    near(err,0)
    eps=fsum(x["w"] for x in exits)
    near(eps+fsum(k),1)
    assert all(m<=exp(v)+TOL for m,v in zip(k,lp))
    f=k.copy()
    u=k.copy()
    for x in exits:
        for a,v in zip(x['R'],x['f']):
            f[a]+=x['w']*v
            u[a]+=x['w']/len(x['R'])
    return dict(k=k,via=via,k_error=err,epsilon=eps,F=check(f),U=check(u),exits=exits)

def isM(x):return x["kind"]=="name" and len(x["R"])>1

def bound(b,front,references,caps):
    near(fsum(b)+fsum(m for m,r in front),1)
    n=len(b)
    lower=[0.]*n
    upper=[0.]*n
    intervals={name:[0.,0.] for name in references}
    for mask in range(1<<n):
        A={i for i in range(n) if (mask>>i)&1}
        base=fsum(b[i] for i in A)
        lo=base+fsum(m for m,r in front if A.issuperset(r))
        hi=base+fsum(m for m,r in front if not A.isdisjoint(r))
        if len(A)==1:
            i=next(iter(A))
            lower[i],upper[i]=lo,hi
        for name,p in references.items():
            diff=fsum(p[i] for i in A)
            l,u=intervals[name]
            intervals[name]=[max(l,lo-diff),max(u,hi-diff)]
    for key,(l,u) in intervals.items():
        v=min(u,caps.get(key,1.))
        assert l<=v+TOL
        intervals[key]=[l,max(l,v)]
    top=best(lower)
    cert=top if all(lower[top]>v for i,v in enumerate(upper) if i!=top) else None
    return dict(lo=lower,hi=upper,top=cert,settled=b.copy(),width_mass=fsum(x[0] for x in front),tv=intervals)

class Ledger:
    def __init__(self,base,refs):
        self.base=base
        self.refs=refs
        self.b=base["k"].copy()
        self.h=self.b.copy()
        self.pending={}
        self.trace=[]
        self.audit=[]
        for i,x in enumerate(base["exits"]):
            if not isM(x):
                for a,v in zip(x["R"],x["f"]):self.h[a]+=x["w"]*v
            self.put(tuple(x["h"]),i,x["w"],x["R"])
        self.multi=fsum(x["w"] for x in base["exits"] if len(x["R"])>1)
        self.M=fsum(x["w"] for x in base["exits"] if isM(x))
    def put(self,h,i,m,r):
        assert r and m>=0
        if len(r)==1:
            a=next(iter(r))
            self.b[a]+=m
            if isM(self.base["exits"][i]):self.h[a]+=m
        else:
            assert h not in self.pending
            self.pending[h]=(i,m,sorted(r))
    def snapshot(self):
        items=list(self.pending.values())
        b=bound(self.b,[(m,r) for i,m,r in items],self.refs,dict(D=self.base["epsilon"],E=self.multi))
        h=bound(self.h,[(m,r) for i,m,r in items if isM(self.base["exits"][i])],
                {"N":self.base["F"]},dict(N=self.M))
        vals={**b["tv"],**h["tv"]}
        vals["T"]=[min(vals[k][i] for k in "DEN") for i in (0,1)]
        return dict(B=b,H=h,metrics=vals,expanded=len(self.trace))
    def advance(self,state,score,tag):
        h=min(self.pending,key=lambda h:(-self.pending[h][1],h))
        i,m,r=self.pending.pop(h)
        rr,ids=state(h)
        assert sorted(rr)==r
        for v,p in norm(score(h,tag),ids)[0].items():
            g=h+(v,)
            child=state(g)[0]
            assert set(child)<=set(r)
            self.put(g,i,m*p,child)
        self.trace.append(dict(h=h,index=i,mass=m,R=r))
        return h
    def settle(self,state,score,tag,goal=None,truth=None,truth_h=None):
        prev=self.snapshot()
        def verify(s):
            if truth_h is not None:
                for i,v in enumerate(truth_h):
                    assert s["H"]["lo"][i]-TOL<=v<=s["H"]["hi"][i]+TOL
                l,u=s["metrics"]["N"]
                assert l-TOL<=tv(truth_h,self.base["F"])<=u+TOL
            if truth is not None:
                for i,v in enumerate(truth):
                    assert s["B"]["lo"][i]-TOL<=v<=s["B"]["hi"][i]+TOL
                for name,ref in self.refs.items():
                    l,u=s["metrics"][name]
                    assert l-TOL<=tv(truth,ref)<=u+TOL
        verify(prev)
        self.audit.append(prev["metrics"])
        while self.pending and (goal is None or len(self.trace)<goal and prev["B"]["width_mass"]>.001):
            self.advance(state,score,tag)
            now=self.snapshot()
            for key,(l,u) in prev["metrics"].items():
                x,y=now["metrics"][key]
                assert l<=x+TOL and y<=u+TOL
            verify(now)
            self.audit.append(now["metrics"])
            prev=now
        if truth is not None and not self.pending:near(tv(check(self.b),truth),0)
        return prev
