"""Second offline implementation. Only builtins/stdlib, no R1 calculation imports."""
import json,sys,hashlib,math,itertools,collections,time
from pathlib import Path
def read(path):return json.loads(path.read_bytes())
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()).hexdigest()
def endpoints(d,u):
    b=d["snapshot"]["B"]["settled"]
    return math.fsum([v for i,v in enumerate(b) if i in u]+[w for _,(_,w,s) in d["pending"] if set(s)<=u])
def select(records,vocab,idx,layout):
    r=records["result"]
    choices=r["choices"]
    c,b=(choices[k] for k in ("C","B"))
    p,q=c["path"],b["path"]
    assert choices["S"]["path"]==p and choices["S"]["tool"]==c["tool"]
    def raw(a):return b"".join(map(vocab.__getitem__,a))
    same=p==q
    pattern=None
    if not same:
        j=0
        while p[j]==q[j]:j+=1
        a=raw(p[:j]);end=raw(q[:j+1])
        # Confirm order and compare only structural prefixes, never release them.
        left=idx[b["tool"]][0]
        assert end==a+vocab[q[j]]
        if len(end)<=left:pattern=(tuple(p[:j+1]),tuple(q[:j+1]),a,end)
    return c["tool"],b["tool"],pattern
def check_exits(d,pair,idx,vocab,check):
    result=d["result"]
    saved={tuple(e["h"]):e for e in result["base"]["exits"]}
    paths=[tuple(p) for p,alts in pair]
    strings=[b"".join(map(vocab.__getitem__,p)) for p in paths]
    scores={tuple(h):{int(k):v for k,v in z.items()} for h,z,_ in d["raw"]["scores"]}
    totals=collections.defaultdict(list)
    tree=collections.defaultdict(set)
    for path in paths:
        for j,t in enumerate(path):tree[path[:j]].add(t)
    active=[((),1.)]
    while active:
        hist,weight=active.pop()
        if hist not in tree:continue
        z=scores[hist]
        peak=max(z.values())
        norm=sum(math.exp(v-peak) for v in z.values())
        for t,s in z.items():
            h=hist+(t,)
            w=weight*math.exp(s-peak)/norm
            if t in tree[hist]:
                active.append((h,w))
                continue
            end=b"".join(map(vocab.__getitem__,h))
            js=[i for i,word in enumerate(strings) if word.startswith(end)]
            x=saved.pop(h)
            assert js==x["R"]
            check(w,x["w"])
            flags={"shell" if a<idx[i][0] else "name" if a<idx[i][1] else "tail"
                   for i in js for a in range(len(end)-len(vocab[t]),len(end))}
            kind=next(iter(flags)) if len(flags)==1 else "boundary"
            assert kind==x["kind"]
            totals[kind+("_multi" if len(js)>1 else "_single")].append(w)
    assert not saved
    return {k:sum(v) for k,v in totals.items()}
def independently(repo,ret,dev,tok,lock):
    started=time.perf_counter()
    args=read(lock)
    answers=read(Path("details.json"))
    assert len(answers)==161
    chars=[j for j in range(256) if 33<=j<=126 or 161<=j<=172 or 174<=j<=255]
    lookup={chr(b):b for b in chars}
    lookup.update({chr(256+i):j for i,j in enumerate(sorted(set(range(256))-set(chars)))})
    vocab={v:bytes(lookup[c] for c in name) for name,v in read(tok)["model"]["vocab"].items()}
    devrows={r["id"]:r for r in map(json.loads,(dev/"development.jsonl").read_bytes().splitlines())}
    pairs=read(dev/"q3-paths.json")
    ids=read(ret/"cache/order.json")
    assert set(ids)==set(devrows)==set(pairs)
    families=collections.Counter(q["family"] for q in devrows.values())
    restricted=max(families,key=families.get)
    maximum=0.
    def check(x,y):
        nonlocal maximum
        assert math.isfinite(x) and math.isfinite(y)
        maximum=max(maximum,abs(x-y))
        assert abs(x-y)<=1e-10
    patterns=collections.defaultdict(set)
    align={};outcomes=collections.Counter();verified=0
    for i,key in enumerate(ids):
        row=answers[i]
        q=devrows[key]
        assert row["rest"]==(q["family"]!=restricted)
        assert align.setdefault(q["family"],row["group"])==row["group"]
        src=[]
        for phase,(layout,goal) in enumerate([("space",0),("space",8),("space",32),("compact",0),("compact",8)]):
            item=read(ret/"cache"/str(phase)/f"{i:03d}.json")
            m=item["meta"]
            assert m==dict(lock=args["source_lock_sha256"],attempt=1,id=key,ix=i,phase=phase,fmt=layout,goal=goal,n=len(q["function"]),family=q["family"],parent=prev if goal else None)
            assert digest([m,item["data"]])==item["hash"]
            prev=item["hash"]
            verified+=1
            if goal!=8:continue
            pairs_here=pairs[key][int(layout=="space")]
            idx=[]
            for f,(sequence,_) in zip(q["function"],pairs_here,strict=True):
                s=b"".join(map(vocab.__getitem__,sequence))
                assert json.loads(s[:-1]+b"}")=={"name":f["name"]}
                idx.append((s.index(b'"',s.index(b":"))+1,len(s)-2))
            d=item["data"]
            mass=check_exits(d,pairs_here,idx,vocab,check)
            for k in ("shell","name","tail","boundary"):
                for j in ("_single","_multi"):check(mass.get(k+j,0.),row[layout+"_mass"][k+j])
            src.append((d,select(d,vocab,idx,layout)))
        (s,(sc,sb,sp)),(t,(tc,tb,tp))=src
        assert sc==sb and sp is None and tp is not None
        canonical=(sc!=tc)
        complete=(sb!=tb)
        greedy=(tc!=tb)
        cls={(False,False,False):"a",(True,True,False):"b",(False,True,True):"c",
             (True,False,True):"d",(True,True,True):"e"}[canonical,complete,greedy]
        assert cls==row["relation"] and greedy==row["switch"] and row["canonical_change"]==canonical and row["all_paths_change"]==complete
        outcomes[cls]+=1
        patterns[greedy].add(tp)
        space=s["result"]["C"];compact=t["result"]["C"]
        domain=set(range(len(space)))
        low=high=exact=0
        for n in range(len(domain)+1):
            for selection in itertools.combinations(domain,n):
                u=set(selection);v=domain-u
                low=max(low,endpoints(s,u)+endpoints(t,v)-1)
                high=max(high,1-endpoints(s,v)-endpoints(t,u))
                exact=max(exact,sum(space[j]-compact[j] for j in u))
        check(low,row["B_lo"]);check(high,row["B_hi"]);check(exact,row["C_tv"])
        winners=[j for j in domain if all(endpoints(t,{j})>1-endpoints(t,domain-{k}) for k in domain-{j})]
        assert len(winners)<2
        mc=max(range(len(compact)),key=compact.__getitem__)
        assert row["marginal_change"]==(mc!=winners[0] if winners else None)
        assert row["compact_C_top_greedy"]==(mc==tc)
        assert row["compact_B_top_greedy"]==(winners[0]==tb if winners else None)
    assert verified==805 and len(set(align.values()))==len(align)==62
    return dict(verified=verified,maximum_absolute_error=maximum,classes=dict(outcomes),
        switch_patterns=len(patterns[True]),reroute_patterns=len(patterns[False]),
        shared_patterns=len(patterns[True]&patterns[False]),elapsed=time.perf_counter()-started,cpu=time.process_time())
if __name__=="__main__":
    assert __debug__
    stats=independently(*(Path(s) for s in sys.argv[1:]))
    Path("independent.json").write_text(json.dumps(stats))
