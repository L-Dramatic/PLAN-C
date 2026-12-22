"""Finite trees only. Inputs are local synthetic transition probabilities, never model scores."""
from collections import defaultdict
from math import fsum

TOL=1e-10
def distinct(entries):
    m={}
    for path,action in entries:
        assert path and (path not in m or m[path]==action)
        m[path]=action
    assert all(path[:j] not in m for path in m for j in range(len(path)))
    return m

def product(entries,weight,local=True):
    m=distinct(entries)
    allowed=defaultdict(set)
    for seq in m:
        for j,t in enumerate(seq):allowed[seq[:j]].add(t)
    results=defaultdict(float)
    evidence=[]
    for seq,a in sorted(m.items()):
        mass=1.
        for j,t in enumerate(seq):
            h=seq[:j]
            z=fsum(weight(h,b) for b in sorted(allowed[h])) if local else 1.
            mass*=weight(h,t)/z
        results[a]+=mass
        evidence.append([seq,a,mass])
    z=fsum(results.values())
    if local:assert abs(z-1)<TOL
    return {a:x/z for a,x in results.items()},evidence

def recurse(entries,weight,local=True):
    tree={}
    for path,a in entries:
        node=tree
        for t in path:node=node.setdefault(t,{})
        assert node.setdefault(None,a)==a
    def visit(h,node):
        if None in node:
            assert len(node)==1
            return {node[None]:1.}
        out=defaultdict(float)
        p={t:weight(h,t) for t in node}
        for t in node:
            for a,x in visit(h+(t,),node[t]).items():
                out[a]+=x*p[t]/(sum(p.values()) if local else 1)
        return out
    r=visit((),tree)
    return {k:v/sum(r.values()) for k,v in r.items()}

def greedy(entries,weight):
    paths=distinct(entries)
    h=()
    while h not in paths:
        options={p[len(h)] for p in paths if p[:len(h)]==h}
        h+= (min(options,key=lambda t:(-weight(h,t),t)),)
    return paths[h]

def difference(a,b):
    assert set(a)==set(b)
    return max(abs(a[k]-b[k]) for k in a)

def selftest():
    first=[(('x','a'),'A'),(('y','b'),'B')]
    second=[((f,t),t) for f in 'fg' for t in 'AB']
    prob={():dict(x=.6,y=.4),('x',):dict(a=.1),('y',):dict(b=.9)}
    prob2={():dict(f=.5,g=.5),('f',):dict(A=.9,B=.1),('g',):dict(A=.05,B=.95)}
    post=[(('x','a','p'),'A'),(('x','a','q'),'A'),(('y','b','p'),'B')]
    prob.update({('x','a'):dict(p=.01,q=.34),('y','b'):dict(p=.17)})
    log={}
    for name,entries,src,local,expected in [
      ('local',first,prob,True,.6),('exact',first,prob,False,1/7),
      ('f_only',second[:2],prob2,True,.9),('f_g',second,prob2,True,.475),
      ('post',post,prob,True,.6)]:
        w=lambda h,t:src[h][t]
        ans,leaves=product(entries,w,local)
        check=recurse(entries,w,local)
        perm=product([(p,'BA'[a=='B']) for p,a in entries],w,local)[0]
        delta=max(difference(ans,check),difference(ans,{'A':expected,'B':1-expected}),
                  difference(ans,product(entries+entries[::-1],w,local)[0]),abs(sum(ans.values())-1),
                  abs(perm['A']-ans['B']),abs(perm['B']-ans['A']))
        assert delta<=TOL
        log[name]=dict(leaves=leaves,dist=ans,recursive=check,max_error=delta)
    log["post_difference"]=difference(log["local"]["dist"],log["post"]["dist"])
    assert log["post_difference"]<=TOL
    # Different token histories are allowed: both branches have two tools.
    w=lambda h,t:prob2[h][t]
    assert abs(.5*recurse(second[:2],w)['A']+.5*recurse(second[2:],w)['A']-log["f_g"]["dist"]["A"])<=TOL
    log['greedy']=greedy(second,w)
    return log

if __name__=='__main__':
    import json
    print(json.dumps(selftest(),indent=2))
