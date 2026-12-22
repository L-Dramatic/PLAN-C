from pathlib import Path
import sys,shutil,secrets,itertools,csv,json,hashlib,math,datetime
sys.path.insert(0,"tools/002")
from freeze import *
from collections import defaultdict,Counter
P=Path("public")
T=P/"tools/002";O=P/"reports/002";S=O/"supplement"
for d in (T,S):d.mkdir(exist_ok=True,parents=True)
def write(p,rows):
 rows=list(rows)
 with p.open("w",newline="",encoding="utf8") as f:
    w=csv.DictWriter(f,list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
qs,paths=data()
structures=[load(C/"struct"/f"{i:03d}.json") for i in range(len(qs))]
exits={(x["ix"],x["fmt"],x["target"]):x["edges"] for x in load(C/"exit_masks.json")}
sizes=Counter(q['family'] for q in qs)
mapping=C/"mapping.json"
if not mapping.exists():
 save(mapping,[{q["id"]:"q"+secrets.token_hex(9) for q in qs},{f:"f"+secrets.token_hex(9) for f in sizes}])
qid,fid=load(mapping)
def elig(i,fmt,t):
 return int(any(e['kind']=="name" and len(e['reach'])>1 for e in exits[i,fmt,t]))
fmts=["space","compact"]
def cohort(q):
 return "giant" if sizes[q["family"]]==95 else "rest"
def slices(q):
 return ["all",cohort(q),q["layer"],"n"+str(len(q["function"]))]
def groups():
 for tag in ["all","giant","rest","shared","added","none","n2","n3","n4"]:
    yield tag,[i for i,q in enumerate(qs) if tag in slices(q)]
def masks():
 by=defaultdict(list)
 for i,q in enumerate(qs):
    n=sizes[q["family"]]
    label=q["layer"] if n>=5 else "pooled"
    flags=tuple(elig(i,fmt,t) for fmt in fmts for t in ("B","S"))
    by[(n,label)].append((i,flags))
 fields={}
 for (n,label),rows in by.items():
    bins=Counter(f for i,f in rows)
    for i,f in rows:
        fields[i]=(label,f if min(bins.values())>=3 else ("WITHHELD",)*4)
 out=[];fam=[]
 for i,q in enumerate(qs):
    label,f=fields[i]
    for j,fmt in enumerate(fmts):
        rec=dict(sample=qid[q["id"]],family=fid[q["family"]],layout=fmt,layer=label,
              B_name_multi=f[2*j],S_name_multi=f[2*j+1],C_structure="ok",S_structure="ok",B_structure="ok")
        rec.update(status="blocked",reason="available_memory",C_greedy="NA",S_greedy="NA",B_greedy="NA",
                   epsilon="NA",singleton="NA",multi="NA",M="NA",S_exact_error="NA",
                   **{m+"_"+side:"NA" for m in ("D","E","N","T","BU","BS","Bsum","Bmean") for side in ("lo","hi")})
        out.append(rec)
 for g,n in sizes.items():
    fam.append(dict(family=fid[g],n=n,cohort="giant" if n==95 else "rest",scored=0,T_sum_lo="NA",T_sum_hi="NA",K_low_hit="NA",K_high_hit="NA"))
 write(O/"pairs.csv",sorted(out,key=lambda r:(r["sample"],r["layout"])))
 write(O/"families.csv",sorted(fam,key=lambda r:r["family"]))
 bands=[];counts=[];edges=[];joint=[];boundary=[]
 for group,idx in groups():
    band=dict(group=group,n=len(idx),families=len({qs[i]["family"] for i in idx}),context=sum(structures[i]["input_tokens"] for i in idx))
    bands.append(band)
    for t in ("C","B"):
        boundary.append(dict(group=group,arm=t,n=len(idx),visited=sum(structures[i]["boundary"][t]["checked"] for i in idx),
         changed=sum(bool(structures[i]["boundary"][t]["diff"]) for i in idx),cross=sum(structures[i]["cross"][t=="B"] for i in idx)))
    for tag in structures[0]["formats"]:
        a=Counter()
        for i in idx:
            x=structures[i]["formats"][tag]
            a.update({k:x[k] for k in ("byte_states","paired","histories","C_prefixes")})
            a.update(x["counts"])
        if tag.endswith("_short"):
            f=tag.split("_")[0]
            for k in ("canonical","augmented","cross_input","retokenized"):
                a[k]=sum(structures[i][f][k] for i in idx)
        else:
            a=dict(a,canonical="NA",augmented="NA",cross_input="NA",retokenized="NA")
        counts.append(dict(group=group,layout=tag,n=len(idx),**a,reject=0,stop_error=0,different_masks=0,
            **{d+"_"+s:0 for d in ("extra","missing") for s in ("ordinary","added","special","hole","padding","eos")}))
    flags=Counter(tuple(elig(i,f,t) for f in fmts for t in ("B","S")) for i in idx)
    for vals,n in sorted(flags.items()):
        joint.append(dict(group=group,space_B=vals[0],space_S=vals[1],compact_B=vals[2],compact_S=vals[3],n=n))
    for f,t in itertools.product(fmts,["B","S"]):
        hist=Counter()
        for i in idx:
            for e in exits[i,f,t]:
                hist[e["kind"],int(len(e["reach"])>1),int(e["parent_C"]==1),int(e["parent_target"]==1)]+=1
        for (kind,multi,one,after),n in sorted(hist.items()):
            edges.append(dict(group=group,layout=f,target=t,kind=kind,multi=multi,C_fixed=one,target_fixed=after,edges=n))
 write(S/"masks.csv",counts)
 write(S/"groups.csv",bands)
 write(S/"exit_edges.csv",edges)
 write(S/"eligible.csv",joint)
 write(S/"boundary.csv",boundary)
 freq=Counter()
 for i in range(len(qs)):
    for f,t in itertools.product(fmts,["B","S"]):
        ee=exits[i,f,t]
        for metric,x in dict(total=len(ee),multi=sum(len(e["reach"])>1 for e in ee),
                M=sum(len(e["reach"])>1 and e["kind"]=="name" for e in ee)).items():
            freq[f,t,metric,x]+=1
 write(S/"exit_hist.csv",(dict(layout=f,target=t,metric=k,value=x,n=n) for (f,t,k,x),n in sorted(freq.items())))
if __name__=="__main__":
 assert not any((C/phase).exists() for phase in ["space0","space8","space32","compact0","compact8"])
 masks()

