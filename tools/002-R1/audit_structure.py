"""Independent audit of stored preflight evidence. No tokenizer or model calls."""
from freeze import *
from collections import Counter,defaultdict
import math
def audit():
    qs,paths=data()
    assert [x["id"] for x in qs]==load(C/"order.json")
    assert sha(C/"order.json")==load(R/"protocol.json")["order_sha256"]
    sums=defaultdict(Counter)
    results=[]
    for i,q in enumerate(qs):
        m=load(C/"struct"/f"{i:03d}.json")
        n=len(q["function"])
        for fmt in ("compact","space"):
            sec=m[fmt]
            choices=paths[q["id"]][int(fmt=="space")]
            canon=sum(1 for _ in choices)
            aug=canon+sum(len(alt) for p,alt in choices)
            assert canon==sec["canonical"]==n and aug==sec["augmented"]
            prefixes=len({tuple(p[:j]) for p,alt in choices for j in range(len(p)+1)})
            assert prefixes==m["formats"][fmt+"_short"]["C_prefixes"]
            sums[fmt].update(dict(canonical=canon,augmented=aug,seconds=sec["seconds"],cross_input=sec["cross_input"],retokenized=sec["retokenized"]))
        for tag,x in m["formats"].items():
            assert x["counts"]["checked"]==x["histories"]>=x["byte_states"]+x["paired"]
            assert not x["errors"] and set(x["counts"])=={"checked","terminal"}
            sums[tag].update({k:x[k] for k in ("histories","paired","byte_states","C_prefixes")})
            sums[tag].update(x["counts"])
        for arm in ("C","B"):
            y=m["boundary"][arm]
            sums["boundary"][arm+"_visited"]+=y["checked"]
            sums["boundary"][arm+"_changed"]+=int(bool(y["diff"]))
            sums["boundary"][arm+"_cross"]+=m["cross"][arm=="B"]
        results.append(m)
    for fmt in ("space","compact"):
        assert (sums[fmt]["canonical"],sums[fmt]["augmented"])==(458,2807)
    assert sum(y["input_tokens"] for y in results)==sum(load(f)["input_tokens"] for f in (C/"struct").glob("*.json"))
    sums["context"]=dict(n=len(results),tokens=sum(y["input_tokens"] for y in results))
    return sums
if __name__=="__main__":
    a=audit()
    save(R/"audit_structure.json",a)
    print(dict(a))
