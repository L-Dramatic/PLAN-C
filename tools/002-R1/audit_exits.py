"""Private independent comparison by scanning candidate suffix slices."""
from freeze import *
qs,paths=data()
fmts=("space","compact")
exits={(r["ix"],r["fmt"],r["target"]):r["edges"] for r in load(C/"exit_masks.json")}
from collections import Counter
import csv
keep=[j for j in range(256) if 33<=j<=126 or 161<=j<=172 or 174<=j<=255]
chars=keep+list(range(256,256+256-len(keep)))
mapping=dict(zip(map(chr,chars),keep+[j for j in range(256) if j not in keep]))
inv={bytes(mapping[c] for c in s):i for s,i in load(M/"tokenizer.json")["model"]["vocab"].items()}
voc={v:k for k,v in inv.items()}
checked=Counter()
for ix,q in enumerate(qs):
 for fmt in fmts:
    rows=paths[q["id"]][fmt=="space"]
    base=[(tuple(p),a) for a,(p,alts) in enumerate(rows)]
    plus=base+[(tuple(v),a) for a,(_,alts) in enumerate(rows) for v,j in alts]
    raw=[b"".join(voc[i] for i in p) for p,a in base]
    names=[json.dumps(f["name"],ensure_ascii=False).encode()[1:-1] for f in q["function"]]
    assert all(t.endswith(n+b'",') for t,n in zip(raw,names))
    for t in ('S','B'):
        check={}
        for h in set(p[:j] for p,a in base for j in range(len(p))):
            l=len(h);prefix=b"".join(voc[i] for i in h)
            canonical={p[l] for p,a in base if p[:l]==h}
            if t=="S":
                allowed={p[l] for p,a in plus if p[:l]==h}
                parent={a for p,a in plus if p[:l]==h}
            else:
                allowed={inv[seq[len(prefix):j]] for seq in raw if seq.startswith(prefix) for j in range(len(prefix)+1,len(seq)+1) if seq[len(prefix):j] in inv}
                parent={a for a,seq in enumerate(raw) if seq.startswith(prefix)}
            for v in allowed-canonical:
                g=h+(v,)
                new=prefix+voc[v]
                rr={a for p,a in plus if p[:l+1]==g} if t=="S" else {a for a,seq in enumerate(raw) if seq.startswith(new)}
                kinds=set()
                for a in rr:
                    end=len(raw[a])-2
                    start=end-len(names[a])
                    flags={"shell" if j<start else "tail" if j>=end else "name" for j in range(len(prefix),len(new))}
                    kinds.update(flags)
                kind=next(iter(kinds)) if len(kinds)==1 else "boundary"
                check[h,v]=(sorted(rr),kind,len({a for p,a in base if p[:l]==h}),len(parent))
        obs=exits[ix,fmt,t]
        assert len(check)==len(obs)
        for x in obs:
            assert check[tuple(x["parent"]),x["token"]]==(x["reach"],x["kind"],x["parent_C"],x["parent_target"])
        checked[fmt+"_"+t]+=len(check)
print(checked)
assert sum(checked.values())==17960
