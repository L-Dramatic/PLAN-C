from watch import available
"""Per-item offline evaluation. All inputs and prefix traces are private."""
from calculus import *
from controls import exact_h
from language import *
import sys,os
from collections import Counter
class Scorer:
    def __init__(self,model,ids,byte,stored=None):
        self.model=model
        self.ids=ids
        self.lang=byte
        self.kv=None
        self.hist=None
        self.cache=stored or {}
        self.demand=defaultdict(set)
        self.cost=Counter()
        self.checks=[]
        self.replayed=set()
        self.validated=set()
        self.rebuilt=False
    def forward(self,h,uncached=False):
        import torch
        if available()<640*2**20:raise MemoryError("system reserve")
        if uncached or self.kv is None:
            seq=self.ids+list(h)
            if not uncached:self.cost["prefill"]+=len(self.ids)
        else:
            n=0
            for a,b in zip(h,self.hist):
                if a!=b:break
                n+=1
            n=min(n,len(h)-1)
            assert n>=0
            self.kv.crop(len(self.ids)+n)
            assert self.kv.get_seq_length()==len(self.ids)+n
            seq=list(h[n:])
            self.cost["kv_hits"]+=1
        out=self.model(input_ids=torch.tensor([seq],dtype=torch.long),past_key_values=None if uncached else self.kv,
            use_cache=not uncached,logits_to_keep=1)
        self.cost["full_check" if uncached else "forward"]+=1
        self.cost["check_tokens" if uncached else "incremental"]+=len(seq) if uncached or self.kv is not None else len(h)
        if not uncached:
            self.hist=h
            self.kv=out.past_key_values
            assert self.kv.get_seq_length()==len(self.ids)+len(h)
        z=out.logits[0,-1].double()
        assert z.isfinite().all()
        allowed=sorted(self.lang.state(h)[1])
        return {v:float(z[v]) for v in allowed},float(z.logsumexp(dim=0))
    def __call__(self,h,tag):
        self.demand[tag].add(h)
        if h not in self.cache:
            if self.cache and self.kv is None and not self.rebuilt:
                # Rebuilding a KV across stages must reproduce the shared root.
                self.rebuilt=True
                old,old_den=self.cache[()]
                fresh,fresh_den=self.forward(())
                assert old.keys()==fresh.keys() and fresh_den==old_den and old==fresh
                self.cost["rebuilds"]+=1
            self.cache[h]=self.forward(h)
        else:self.cost["reused"]+=1
        return self.cache[h][0]
    def verify(self,h,ids,why):
        key=(h,tuple(sorted(ids)))
        if key in self.validated and not why.endswith(' root'):return
        self.validated.add(key)
        z=self(h,"verify")
        other,_=self.forward(h,True)
        p,_=norm(z,ids)
        q,_=norm(other,ids)
        a=max(abs(z[i]-other[i]) for i in ids)
        b=max(abs(p[i]-q[i]) for i in ids)
        ok=b<=1e-4 and winner(z,ids)[0]==winner(other,ids)[0]
        self.checks.append(dict(h=h,tag=why,logit=a,p=b,ok=ok))
        if not ok:raise ArithmeticError("KV mismatch")
    def dump(self):
        return dict(scores=[(h,z,l) for h,(z,l) in self.cache.items()],cost=self.cost,checks=self.checks,
            demand={tag:len(v) for tag,v in self.demand.items()},prefixes={k:sorted(v) for k,v in self.demand.items()})

def greedy(state,score,tag,verify):
    h=()
    gaps=[]
    first_branch=True
    while True:
        r,ids=state(h)
        if not ids:
            assert len(r)==1
            return dict(path=h,tool=next(iter(r)),gap=min(gaps,default=None))
        z=score(h,tag)
        i,gap=winner(z,ids)
        if gap is not None:
            gaps.append(gap)
            if verify and first_branch or gap<=1e-4:score.verify(h,ids,tag)
            first_branch=False
        h+=(i,)

def baselines(c,score):
    paths=sorted(c.paths,key=c.paths.get)
    common=0
    for col in zip(*paths):
        if len(set(col))>1:break
        common+=1
    lengths=[];values=[]
    for p in paths:
        terms=[]
        for j in range(common,len(p)):
            z=score(p[:j],"full")
            terms.append(z[p[j]]-score.cache[p[:j]][1])
        lengths.append(len(terms))
        values.append(fsum(terms))
    means=[x/n for x,n in zip(values,lengths)]
    return dict(common=common,lengths=lengths,sums=values,means=means,sum_p=soft(values),mean_p=soft(means))

def evaluate(q,pair,fmt,ix,goal,tok,vocab,rev,model,backend,prior):
    start=time.monotonic();cpu=time.process_time()
    txt,ids=prompt(q,tok)
    assert hashlib.sha256(json.dumps(ids).encode()).hexdigest()==load(C/"struct"/f"{ix:03d}.json")["id_hash"]
    c,s=trees(pair)
    b=Byte(strings(q,fmt),vocab,rev)
    def cat(h,g,r):return classify(len(b.raw(h)),len(b.raw(g)),b.spans(),r)
    stored={tuple(h):({int(i):v for i,v in z.items()},l) for h,z,l in prior["raw"]["scores"]} if prior else {}
    score=Scorer(model,ids,b,stored)
    if not prior:
        pc,lp,ec=c.exact(score,"C")
        ps,_,es=s.exact(score,"S")
        ctl=first(c,s.state,score,"S",lp,cat)
        control=Ledger(ctl,dict(D=pc,E=ctl["F"]))
        init=control.snapshot()
        check_h=exact_h(s.state,ctl,score)
        end=control.settle(s.state,score,"S",truth=ps,truth_h=check_h)
        near(tv(check_h,control.h),0)
        base=first(c,b.state,score,"B",lp,cat)
        full=baselines(c,score)
        choices={}
        for tag,state in [("C",c.state),("S",s.state),("B",b.state)]:
            choices[tag]=greedy(state,score,tag,ix<3)
            if ix<3:score.verify((),state(())[1],tag+" root")
        changes={}
        for x,y,src in (("C","S",c),("C","B",c),("S","B",s)):
            p,r=choices[x]["path"],choices[y]["path"]
            if p==r:changes[x+y]={"event":"identical"};continue
            j=next(j for j,(u,v) in enumerate(zip(p,r)) if u!=v)
            h=r[:j];g=r[:j+1]
            assert r[j] not in src.A[h]
            reach=b.state(g)[0] if y=="B" else s.R[g]
            changes[x+y]=dict(event="switch" if choices[x]["tool"]!=choices[y]["tool"] else "reroute",
                kind=cat(h,g,reach),reach=len(reach),gap_index=j)
        result=dict(C=pc,S=ps,SC=tv(pc,ps),C_error=ec,S_error=es,control_zero=init,control_end=end,S_intervals=control.audit,
                    H_error_settle=tv(check_h,control.h),S_error_settle=tv(control.b,ps),S_trace=control.trace,S_first=ctl,base=base,full=full,
                    choices=choices,changes=changes)
    else:
        result=prior["result"]
        pc,ps,base,full=result["C"],result["S"],result["base"],result["full"]
    refs=dict(D=pc,E=base["F"],BU=base["U"],BS=ps,Bsum=full["sum_p"],Bmean=full["mean_p"])
    ledger=Ledger(base,refs)
    target=ledger.settle(b.state,score,"B",goal)
    if prior:
        assert prior["snapshot"]["expanded"]<=len(ledger.trace)
        assert all(tuple(x["h"])==y["h"] for x,y in zip(prior["trace"],ledger.trace))
        if ix<3 and ledger.trace and not prior["trace"]:
            h=ledger.trace[0]["h"]
            score.verify(h,b.state(h)[1],"first expansion")
    obs=set(score.cache)
    for g in result["choices"].values():
        h=tuple(g["path"])
        obs.update(h[:j] for j in range(len(h)+1))
    for h in list(obs):
        obs.update(h[:j] for j in range(len(h)))
    t=time.monotonic()
    masks=backend.compare(backend.compile(b.ss),b,obs) if backend else None
    for h,(z,_) in list(score.cache.items()):
        for state in [b.state]+[x.state for x in (c,s) if h in x.A]:
            allowed=state(h)[1]
            _,gap=winner(z,allowed)
            if gap is not None and gap<=1e-4:score.verify(h,allowed,"near tie")
    legal=[]
    for h,(z,den) in score.cache.items():
        legal.append((h,{t:lse([z[v] for v in ids])-den for t,ids in [
            ("C",c.A.get(h)),("S",s.A.get(h)),("B",b.state(h)[1])] if ids}))
    return dict(result=result,snapshot=target,trace=ledger.trace,intervals=ledger.audit,raw=score.dump(),masks=masks,
        pending=list(ledger.pending.items()),legal_logmass=legal,mask_and_checks=time.monotonic()-t,
        wall=time.monotonic()-start,cpu=time.process_time()-cpu,goal=goal,carried=bool(prior and prior["snapshot"]["expanded"]==len(ledger.trace)))
