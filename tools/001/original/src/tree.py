"""Sentinel-terminated trie and structural tests."""
from collections import defaultdict
from itertools import combinations
from math import fsum
from finite import distinct,product,recurse,greedy,difference,TOL
END=-1

class Trie:
    def __init__(self,entries):
        self.map=distinct(entries)
        self.reach=defaultdict(set)
        self.children=defaultdict(set)
        self.depths={}
        for p,a in self.map.items():
            assert all(t>=0 for t in p)
            for i in range(len(p)+1):
                self.reach[p[:i]].add(a)
                self.children[p[:i]].add(p[i] if i<len(p) else END)
            self.reach[p+(END,)].add(a)
        for p in self.map:
            self.depths[p]=next(k for k in range(len(p)+1) if len(self.reach[p[:k]])==1)
    def summary(self):
        return dict(paths=len(self.map),nodes=len(self.reach),min_step=min(self.depths.values()),
                    max_step=max(self.depths.values()),unshared_tokens=sum(map(len,self.map)),
                    shared_edges=len(self.reach)-1-len(self.map),score_prefixes=len(self.children)-len(self.map))
    def subtree(self,p):
        return {(k[len(p):],tuple(sorted(a))) for k,a in self.reach.items() if k[:len(p)]==p}

def common(p,q):
    j=0
    while j<min(len(p),len(q)) and p[j]==q[j]:j+=1
    return p[:j]

def switch(t0,t1,u,decoder,starts):
    # Reconstruct both format children at every potential mixed prefix.
    valid=[];main=[];simple=[]
    ts=(t0,t1)
    for p in t0.children.keys() & t1.children.keys():
        if len(u.reach[p])<2:continue
        for x in t0.children[p]-t1.children[p]:
            for y in t1.children[p]-t0.children[p]:
                if END in (x,y):continue
                a,b=p+(x,),p+(y,)
                if len(u.reach[a]&u.reach[b])<2:continue
                valid.append(p)
                if all(any(path[:len(z)]==z and d>len(z) for path,d in u.depths.items()) for z in (a,b)):
                    main.append(p)
                if (u.children[p]=={x,y} and all(len(u.children[p[:i]])==1 for i in range(len(p)))
                    and all(u.reach[z]==u.reach[()]==t.reach[()] for z,t in zip((a,b),ts))
                    and all(len(decoder(z))<=start for z,start in zip((a,b),starts))
                    and all(u.subtree(z)==t.subtree(z) and len(t.children[p])==1 for z,t in zip((a,b),ts))):
                    simple.append((p,x,y))
    return bool(valid),bool(main),simple

def weight(h,t):
    # Fixed positive relative weights; a common scale cancels at each masked node.
    return (1+((sum((j+3)*(v+1) for j,v in enumerate(h))+13*t+7*len(h))%101))/20000000.

def mixture(t0,t1,u,node):
    h,x,y=node
    alpha=weight(h,x)/(weight(h,x)+weight(h,y))
    d0,d1=[recurse(list(t.map.items()),weight) for t in (t0,t1)]
    joint=product(list(u.map.items()),weight)[0]
    estimate={a:alpha*d0[a]+(1-alpha)*d1[a] for a in d0}
    err=difference(joint,estimate)
    assert err<=TOL
    chosen=min((x,y),key=lambda t:(-weight(h,t),t))
    assert greedy(list(u.map.items()),weight)==greedy(list((t0 if chosen==x else t1).map.items()),weight)
    return err

def informative(codec,p,begin):
    data=codec.decode_prefix(p)[begin:]
    try:
        return bool(data.decode('utf8'))
    except UnicodeDecodeError:
        return False

def name_shared(trie,codec,start):
    return any(len(reach)>1 and informative(codec,p,start) for p,reach in trie.reach.items())

def alternate(t,canonical,codec,start):
    # Keys of a single format only. A prefix with a competing tool must consume
    # name bytes, not just the common envelope. Report before/after separately.
    res={key:False for key in ('early','post','witness','pre_shared','child_shared',
         'both_children','canonical_competitor','two_sided_children','canonical_alt_early','alt_only_witness')}
    examples={}
    for a in t.reach[()]:
        paths=[p for p,v in t.map.items() if v==a]
        for p,q in combinations(paths,2):
            h=common(p,q)
            if len(t.reach[h])==1:
                res["post"]=True;continue
            res['early']=True
            if p in canonical.map or q in canonical.map:res['canonical_alt_early']=True
            children=[v[:len(h)+1] for v in [p,q]]
            pre=informative(codec,h,start)
            child=[len(t.reach[c])>=2 and informative(codec,c,start) for c in children]
            if not (pre or any(child)):continue
            res['witness']=True
            if p not in canonical.map and q not in canonical.map:res['alt_only_witness']=True
            res['pre_shared']|=pre
            res['child_shared']|=any(child)
            res['both_children']|=all(child)
            res['two_sided_children']|=bool((t.reach[children[0]]&t.reach[children[1]])-{a})
            for v in [h]+children:
                if informative(codec,v,start) and canonical.reach.get(v,set())-{a}:
                    res['canonical_competitor']=True
            if not examples:
                examples=dict(action=a,p=p,q=q,fork=len(h),reach=sorted(t.reach[h]),
                              left=sorted(t.reach[children[0]]),right=sorted(t.reach[children[1]]))
    return res,examples
