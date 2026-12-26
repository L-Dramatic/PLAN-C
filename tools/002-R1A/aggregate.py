"""Aggregate two verified local passes; do not export any individual table."""
import sys,json,csv,collections,time
from pathlib import Path
from math import fsum
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measures import require,equal
def load(p):return json.loads(p.read_bytes())
def read(p):
    with p.open(encoding="utf8") as f:return list(csv.DictReader(f))
def emit(root,n,rows):
    with (root/(n+".csv")).open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator="\n")
        w.writeheader();w.writerows(rows)
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,indent=1)+"\n",encoding="utf8",newline="\n")
def aggregate(local,old,out):
    data=load(local/"details.json")
    verify=load(local/"verification.json")
    independent=load(local/"independent.json")
    require(verify["records"]==independent["verified"]==805)
    require(independent["classes"]==collections.Counter(x["relation"] for x in data))
    classes=[];count=[];dep=[];masses=[];distributions=[];protected=[]
    indicators=["C_tv","B_lo","B_hi","space_lo","space_hi","compact_lo","compact_hi"]
    def aggregate_metric(rows,tag,name,get):
        grouped=collections.defaultdict(list)
        for r in rows:grouped[r["group"]].append(get(r))
        total=fsum(map(get,rows))
        balanced=fsum(fsum(v)/len(v) for v in grouped.values())
        return dict(**tag,metric=name,total=total,mean=total/len(rows),sum_family_means=balanced,family_mean=balanced/len(grouped))
    for key,planned in [("all",161),("rest",66)]:
        rows=[x for x in data if key=="all" or x["rest"]]
        n=len(rows)
        require(n==planned)
        tag=dict(group=key,planned=planned,valid=n,families=len({x["group"] for x in rows}))
        def hits(test):return sum(test(r) for r in rows)
        for kind in "abcde":
            members=[r for r in rows if r["relation"]==kind]
            k=len(members)
            distinct=len({r["group"] for r in members})
            item=dict(**tag,relation=kind,count=k,rate=k/n,represented_families=distinct)
            protected.append(item)
            classes.append({**item,"represented_families":"withheld" if k else 0})
        row=dict(**tag,space_C_vs_space_B=0,space_C_vs_compact_C=hits(lambda r:r["canonical_change"]),
            space_B_vs_compact_B=hits(lambda r:r["all_paths_change"]),compact_C_vs_compact_B=hits(lambda r:r["switch"]),
            D_above=hits(lambda r:r["compact_lo"]>.05),D_and_switch=hits(lambda r:r["compact_lo"]>.05 and r["switch"]))
        count.append(row)
        scan,=[r for r in read(old/"scans.csv") if r["layout"]=="compact" and r["budget"]=="8" and r["cohort"]==key and r["metric"]=="D" and r["cut"]=="0.05"]
        require(row["D_above"]==int(scan["low"]))
        for fmt in ["space","compact"]:
            field=fmt+"_mass"
            for k in rows[0][field]:
                agg=aggregate_metric(rows,dict(**tag,layout=fmt),k,lambda r:r[field][k])
                agg["minimum"]=min(r[field][k] for r in rows) if k=="outside" else "NA"
                masses.append(agg)
        for k in indicators:distributions.append(aggregate_metric(rows,tag,k,lambda r:r[k]))
    for event in ("reroute","switch"):
        obs=[r["departure"] for r in data if r["departure"]["event"]==event]
        dep.append(dict(layout="compact",event=event,n=len(obs),
            **{k:sum(r["region"]==k for r in obs) for k in ("shell","boundary","name","tail")},
            illegal_under_C=len(obs),multiple_after=sum(r["reach"]>1 for r in obs),
            **{arm+"_unique_"+v:sum(r[arm+"_when"]==v for r in obs)
                for arm in ("c","b") for v in ("before","at","later")}))
    layers=collections.Counter((r["layer"],r["switch"]) for r in data)
    for z in read(old/"strata.csv"):
        if z["layout"]=="compact" and z["budget"]=="8" and z["group"] in ("shared","added","none"):
            k=z["group"]
            require(layers[k,True]==int(z["CB"]) and layers[k,True]+layers[k,False]==int(z["n"]))
    require([(layers[k,True],layers[k,True]+layers[k,False]) for k in ("shared","added","none")]==[(0,36),(1,16),(6,109)])
    margin=[]
    for flag in (True,False):
        group=[r for r in data if r["switch"]==flag]
        margin.append(dict(greedy="switch" if flag else "no_switch",n=len(group),
            changed=sum(r["marginal_change"] is True for r in group),
            unchanged=sum(r["marginal_change"] is False for r in group),
            uncertified=sum(r["marginal_change"] is None for r in group)))
    winners=[r for r in data if r["marginal_change"] is not None]
    require(len(winners)==160)
    for file,seq in [("relations",classes),("summary",count),("first_difference",dep),
                     ("marginal",margin),("exit_mass",masses),("tv",distributions)]:
        emit(out,file,seq)
    emit(local,"family_details",protected)
    extra=dict(compact_certified=len(winners),compact_C_matches=sum(r["compact_C_top_greedy"] for r in data),
        compact_B_matches=sum(r["compact_B_top_greedy"] for r in winners),remaining_above=sum(r["pending"]>.001 for r in data),
        min_threshold_distance=min(abs(r["compact_lo"]-.05) for r in data),
        old_strata_confirmed=True,independent=independent,tests=6)
    save(out/"checks.json",dict(**verify,**extra))
if __name__=="__main__":
    aggregate(*(Path(x) for x in sys.argv[1:]))
