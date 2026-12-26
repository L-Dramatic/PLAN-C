"""One-way aggregate projection. Contains no sample-level export."""
from collections import Counter,defaultdict
from math import fsum
import csv,sys,json
from pathlib import Path
def load(p):return json.loads(p.read_bytes())
def write(folder,file,rows):
    with (folder/(file+".csv")).open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader();w.writerows(rows)
def project(work,out):
    data=load(work/"private_results.json")
    settings=load(out/"lock.json")
    checks=load(work/"diagnostics.json")
    summaries=[];counts=[];metrics=[]
    for strategy in ("J1","J2"):
        if strategy=="J1" and not checks["J1_identified"]:continue
        for group,(n,families) in settings["groups"].items():
            rows=[r for r in data if r["strategy"]==strategy and (group=="all" or r["rest"])]
            assert len(rows)==n and len({r["group"] for r in rows})==families
            tag=dict(strategy=strategy,group=group,n=n,families=families)
            def count(predicate):return sum(predicate(r) for r in rows)
            changed=count(lambda r:r["original_change"])
            old=Counter(r["case"] for r in rows if r["original_change"])
            keep=Counter(r["case"] for r in rows if not r["original_change"])
            unknown=count(lambda r:r["cross"] is None)
            summaries.append(dict(**tag,original_changed=changed,restored=old["restored"],original_B=old["original_B"],
                third=old["third"],changed_unknown=old["unknown"],original_same=n-changed,
                maintained=keep["maintained"],new=keep["new"],same_unknown=keep["unknown"],
                cross_known=n-unknown,cross_changed=count(lambda r:r["cross"]==1),cross_unknown=unknown,
                cross_lo=sum(r["bounds"][0] for r in rows),cross_hi=sum(r["bounds"][1] for r in rows)))
            def metric(name,layout,fn):
                vals=defaultdict(list)
                for r in rows:vals[r["group"]].append(fn(r))
                balanced=fsum(fsum(g)/len(g) for g in vals.values())
                total=fsum(fn(r) for r in rows)
                metrics.append(dict(**tag,layout=layout,metric=name,total=total,mean=total/n,
                    family_sum=balanced,family_mean=balanced/families,maximum=max(map(fn,rows)) if name=="r" else "NA"))
            for fmt in ("space","compact"):
                obs=[r[fmt] for r in rows]
                paths=Counter(r["status"] for r in obs)
                counts.append(dict(**tag,layout=fmt,direct=paths["direct"],certificate_only=paths["certificate"],
                    unknown=paths["unknown"],matches_C=sum(r["equals_C"] is True for r in obs),
                    differs_C=sum(r["equals_C"] is False for r in obs),
                    **{key:sum(r[key] for r in obs) for key in
                       ("leaf_cert","count_cert","trigger","locations","removed","visited","diverted","complete","missing","off_tree")},
                    hit_questions=sum(bool(r["visited"]) for r in obs),
                    changed_local_winner=sum(bool(r["diverted"]) for r in obs)))
                for k in ("r","r_B","residual","tv_lo","tv_hi"):
                    metric(k,fmt,lambda r:r[fmt][k])
            metric("C_tv","cross",lambda r:r["C_tv"])
            metric("tv_lo","cross",lambda r:r["tv"][0])
            metric("tv_hi","cross",lambda r:r["tv"][1])
            metric("lower_clip","cross",lambda r:max(0,r["space"]["r"]+r["compact"]["r"]-r["C_tv"]))
            metric("upper_clip","cross",lambda r:max(0,r["C_tv"]+r["space"]["r"]+r["compact"]["r"]-1))
    write(out,"summary",summaries);write(out,"coverage",counts);write(out,"metrics",metrics)
    assert checks["records"]==len(data)
    (out/"checks.json").write_text(json.dumps(checks,indent=1)+"\n",encoding="utf8",newline="\n")
if __name__=="__main__":project(*(Path(p) for p in sys.argv[1:]))
