"""Local-only projection. No identifiers or trajectories enter numerical tables."""
import csv,json,math,random,secrets,collections
from pathlib import Path
import records as ck
from records import PHASES,require,close
from freeze import C,R,load,sha
NA="NA"
EVENTS=("identical","reroute","switch")
PAIRS=("CS","CB","SB")
METS=("D","E","N","T","BU","BS","Bsum","Bmean")
def recompute(d):
    # Independent subset search using combinations, complement for upper mass.
    from itertools import combinations
    a=d["snapshot"]
    r=d["result"]
    first=r["base"]
    exits=first["exits"]
    mult=[x for x in exits if len(x["R"])>1]
    which={i for i,x in enumerate(exits) if len(x["R"])>1 and x["kind"]=="name"}
    w=dict(epsilon=first["epsilon"],multi=math.fsum(x["w"] for x in mult),
           M=math.fsum(exits[i]["w"] for i in which),unresolved=a["B"]["width_mass"],SC=r["SC"])
    caps=dict(D=w["epsilon"],E=w["multi"],N=w["M"])
    refs=dict(D=r["C"],E=first["F"],N=first["F"],BU=first["U"],BS=r["S"],
              Bsum=r["full"]["sum_p"],Bmean=r["full"]["mean_p"])
    for k,p in refs.items():
        fixed=a["H" if k=="N" else "B"]["settled"]
        frontier=[(m,set(ids)) for h,(i,m,ids) in d["pending"] if k!="N" or i in which]
        universe=set(range(len(p)))
        def floor(group):
            return math.fsum([fixed[i] for i in group]+[m for m,s in frontier if s<=group])
        close(floor(universe),1)
        lo=hi=0.
        for size in range(1,len(p)+1):
            for sub in combinations(universe,size):
                val=math.fsum(p[i] for i in sub)
                lo=max(lo,floor(set(sub))-val)
                hi=max(hi,1-floor(universe.difference(sub))-val)
        for i,v in enumerate([lo,min(hi,caps.get(k,1))]):close(a["metrics"][k][i],v)
    for k in METS:
        for side,v in zip(("lo","hi"),a["metrics"][k]):w[k+"_"+side]=v
    w.update({k:r["changes"][k]["event"] for k in PAIRS})
    for arm,x in r["choices"].items():
        if x["gap"] is not None:w["gap_"+arm]=x["gap"]
    for k,p in dict(C=r["C"],S=r["S"],U=first["U"],F=first["F"],sum=r["full"]["sum_p"],mean=r["full"]["mean_p"]).items():
        if a["B"]["top"] is not None:w["top_change_"+k]=int(a["B"]["top"]!=p.index(max(p)))
    w.update(cpu=d["cpu"],wall=d["wall"],checks=len(d["raw"]["checks"]),mask=d["masks"]["counts"]["checked"],
             steps=a["expanded"],carried=int(d["carried"]),forward=d["raw"]["cost"].get("forward",0),
             uncached=d["raw"]["cost"].get("full_check",0),prefixes=len(d["raw"]["scores"]))
    return w

def read_private(qs,root=C,evidence=R):
    lock=evidence/"lock.json"
    key=sha(lock)
    cfg=load(lock)["settings"]
    require((cfg["protocol"],cfg["base"],cfg["task"])==(ck.PROTOCOL,ck.BASE,ck.TASK))
    cert=load(evidence/"verified.json")
    require(cert["lock"]==key and all(sha(Path(n))==h for n,h in cert["files"].items()))
    failure=evidence/"failure.jsonl"
    fail=set()
    if failure.exists():
        for line in failure.read_bytes().splitlines():
            m=json.loads(line)["meta"]
            require(m["lock"]==key)
            fail.add((m["phase"],m["ix"]))
    result={}
    missing=False
    for j,(layout,goal) in enumerate(PHASES):
        for i,q in enumerate(qs):
            p=root/str(j)/f"{i:03d}.json"
            if not p.exists():
                missing=True
                continue
            require(not missing,"phase gap")
            row=None
            for k in range(0 if layout=="space" else 3,j+1):
                meta=ck.metadata(key,cfg["clock"]["attempt"],q,i,k,row)
                row=ck.read(root/str(k)/p.name,meta,row)
            require((j,i) not in fail)
            result[j,i]=recompute(row["data"])
    return result,fail

def write(out,name,fields,rows):
    with (out/(name+".csv")).open("w",encoding="utf8",newline="") as f:
        writer=csv.DictWriter(f,fields.split(),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
def quant(x,p):
    v=(len(x)-1)*p
    j=int(v)
    return x[j]+(x[math.ceil(v)]-x[j])*(v-j)
def aliases(qs):
    return dict(samples=[secrets.token_hex(10) for q in qs],
                families={q["family"]:secrets.token_hex(10) for q in qs})
def project(out,qs,ids,results,failed,controls):
    out.mkdir(exist_ok=True,parents=True)
    sizes=collections.Counter(q["family"] for q in qs)
    giant=max(sizes,key=sizes.get)
    rest={k:n for k,n in sizes.items() if k!=giant}
    require(len(qs)==161 and sizes[giant]==95 and len(rest)==61)
    require(set(results).isdisjoint(failed))
    require((set(results)|set(failed))<={(j,i) for j in range(5) for i in range(161)})
    rng=random.SystemRandom()
    pairs=[];groups=[];summary=[];stats=[];events=[];scans=[]
    for j,(layout,budget) in enumerate(PHASES):
        tag=dict(layout=layout,budget=budget)
        values=collections.defaultdict(list)
        valid=[]
        errors=0
        for i,q in enumerate(qs):
            f=q["family"]
            x=results.get((j,i))
            bad=(j,i) in failed
            errors+=bad
            if x is not None:
                valid.append((q,x))
                values[f].append([x["T_lo"],x["T_hi"]])
            pairs.append(dict(**tag,sample=ids["samples"][i],family=ids["families"][f],
                state="failed" if bad else "valid" if x is not None else "missing"))
        for f,n in sizes.items():
            groups.append(dict(**tag,family=ids["families"][f],n=n,scored=len(values[f]),cohort="giant" if f==giant else "rest"))
        # T is detached from sample keys. A fresh block key for each family in each phase.
        blocks=[]
        for f,n in rest.items():
            block=secrets.token_hex(10)
            for low,high in values[f]:
                blocks.append(dict(**tag,block=block,lo=low,hi=high))
        if not j:bounds=[]
        rng.shuffle(blocks)
        bounds.extend(blocks)
        ready=controls and not failed and len(valid)==161
        lo,hi,kl,kh,v=ck.group_result({f:values[f] for f in rest},rest,ready)
        summary.append(dict(**tag,planned=161,scored=len(valid),failed=errors,missing=161-len(valid)-errors,
            G_lo=lo,G_hi=hi,K_lo=kl,K_hi=kh,decision=v if layout=="space" else "sensitivity"))
        for cohort in ("all","giant","rest"):
            rows=[x for q,x in valid if cohort=="all" or (q["family"]==giant)==(cohort=="giant")]
            hist=collections.Counter(tuple(x[k] for k in PAIRS) for x in rows)
            for triple,count in sorted(hist.items()):
                require(all(v in EVENTS for v in triple))
                events.append(dict(**tag,cohort=cohort,**dict(zip(PAIRS,triple)),n=count))
            for k in sorted({k for x in rows for k in x if k not in PAIRS}):
                z=sorted(x[k] for x in rows if k in x)
                require(all(math.isfinite(v) for v in z))
                if len(z)<5:continue
                stats.append(dict(**tag,cohort=cohort,metric=k,n=len(z),total=math.fsum(z),
                    **{f"p{p}":quant(z,p/100) for p in (0,25,50,75,90,95,100)}))
            for k in METS:
                for cut in (.005,.01,.02,.05):
                    scans.append(dict(**tag,cohort=cohort,metric=k,cut=cut,n=len(rows),
                        low=sum(x[k+"_lo"]>cut+ck.TOL for x in rows) if rows else NA,
                        high=sum(x[k+"_hi"]>=cut-ck.TOL for x in rows) if rows else NA))
    rng.shuffle(pairs);rng.shuffle(groups)
    write(out,"pairs","layout budget sample family state",pairs)
    write(out,"families","layout budget family n scored cohort",groups)
    write(out,"bounds","layout budget block lo hi",bounds)
    write(out,"events","layout budget cohort CS CB SB n",events)
    write(out,"statistics","layout budget cohort metric n total p0 p25 p50 p75 p90 p95 p100",stats)
    write(out,"scans","layout budget cohort metric cut n low high",scans)
    write(out,"summary","layout budget planned scored failed missing G_lo G_hi K_lo K_hi decision",summary)
    return summary
