"""Only aggregated input. Python 3.14 standard library. No network."""
import csv,random,math,json
from pathlib import Path
from statistics import quantiles
base=Path(__file__).resolve().parent
def table(name):
    with (base/name).open(encoding="utf8") as f:return list(csv.DictReader(f))
clusters=[{k:int(v) for k,v in r.items()} for r in table("cluster_counts.csv")]
K=len(clusters)
N=sum(x['N'] for x in clusters)
assert (N,K)==(161,62)
g=random.Random(20261222)
indices=[[g.randrange(K) for _ in range(K)] for _ in range(2000)]
denominators=[sum(clusters[i]["N"] for i in sample) for sample in indices]
tested=0
for row in table("summary.csv"):
    key=row["metric"]
    count=[x[key] for x in clusters]
    assert all(0<=v<=x['N'] for v,x in zip(count,clusters))
    hits=sum(count)
    families=sum(v>0 for v in count)
    assert (hits,families)==(int(row["n"]),int(row["families"]))
    assert abs(hits/N-float(row["rate"]))<1e-12
    rates=[sum(count[i] for i in sample)/n for sample,n in zip(indices,denominators)]
    q=quantiles(rates,n=40,method="inclusive")
    assert abs(q[0]-float(row["ci025"]))<1e-12 and abs(q[-1]-float(row["ci975"]))<1e-12
    if key in ("main","direct","format_remaining","remaining","eq_pre_shared","eq_both_children","second"):
        print(key,hits,families)
    tested+=1
for k in ("diagnostic_one_replacement_only","diagnostic_proper_subset","diagnostic_alphanumeric"):
    print(k,sum(x[k] for x in clusters),sum(x[k]>0 for x in clusters))
for x in clusters:
    assert x["main"]==x["direct"]==x["N"]
    assert x["remaining"]==x["eq_witness"] and x["format_remaining"]==0
for key,x in json.loads((base/'math.json').read_bytes()).items():
    if isinstance(x,dict):
        assert abs(sum(x['dist'].values())-1)<1e-10
        assert all(abs(v-x['recursive'][k])<1e-10 for k,v in x['dist'].items())
print("verified",tested,"metrics and cluster intervals")
