"""Post hoc only: separate competing interpretations. Does not edit primary results."""
import json,csv,hashlib,sys
from itertools import combinations
from collections import Counter,defaultdict
from pathlib import Path
from tokenizers import Tokenizer
L=Path('local/private')
R=Path('reports/001')
engine=Tokenizer.from_file(str(L/'inputs/q3/tokenizer.json'))
paths=json.loads((L/'q3-paths.json').read_bytes())
rows=list(csv.DictReader((R/'structure.csv').open()))
output=[]
def common(a,b):
    return next(i for i,(x,y) in enumerate(zip(a,b)) if x!=y)
def decode(seq):return engine.decode(seq,skip_special_tokens=False)

for r in rows:
    probes=[]
    for f,items in enumerate(paths[r['id']]):
        # Enumerate triples of two same-tool paths and one competing path.
        origin=[p[0] for p in items]
        paths_for=[[p]+[q for q,_ in variants] for p,variants in items]
        head='{"name": "' if f else '{"name":"'
        boundary=len(head)
        assert all(decode(p).startswith(head) for seqs in paths_for for p in seqs)
        a=set()
        for tool,seqs in enumerate(paths_for):
            for x,y in combinations(seqs,2):
                fork=common(x,y)
                pre=len(decode(x[:fork]))
                competitors=[(other,z) for other,pool in enumerate(paths_for) if other!=tool for z in pool if z[:fork]==x[:fork]]
                if not competitors:continue
                after=[{other for other,z in competitors if z[fork]==path[fork]} for path in (x,y)]
                if pre<=boundary and not any(after):continue
                a.add('triple')
                if pre>boundary:a.add('before')
                if all(after):a.add('both_children')
                if any(after):a.add('child')
                if x==origin[tool] or y==origin[tool]:
                    a.add('canonical_alt')
                    if any(z==origin[other] and len(decode(z[:max(common(x,z),common(y,z))]))>boundary for other,z in competitors):
                        a.add('one_replacement_only')
                if any(any(ch.isalnum() for ch in decode(z[:max(common(x,z),common(y,z))])[boundary:]) for _,z in competitors):a.add('alphanumeric')
                if any(len(decode(h[:j]))>boundary and 1<len({i for i,pool in enumerate(paths_for) if any(seq[:j]==h[:j] for seq in pool)})<len(items)
                       for h in [x,y] for j in [fork,fork+1]):a.add('proper_subset')
        probes.append(a)
    assert probes[0]==probes[1]
    tests=probes[0]
    for k,field in [('triple','eq_witness'),('before','eq_pre_shared'),('both_children','eq_both_children'),('child','eq_child_shared')]:
        assert int(k in tests)==int(r[field])
    output.append(dict(id=r['id'],family=r['family'],**{k:int(k in tests) for k in
                       ['triple','before','both_children','child','canonical_alt','one_replacement_only','alphanumeric','proper_subset']}))
with (R/'sensitivity.csv').open('x',newline='') as f:
    w=csv.DictWriter(f,output[0]);w.writeheader();w.writerows(output)
for k in list(output[0])[2:]:
    print(k,sum(r[k] for r in output),len(set(r['family'] for r in output if r[k])))

