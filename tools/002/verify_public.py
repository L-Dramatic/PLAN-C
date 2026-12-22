"""Independent public-only audit. Python standard library, no scoring."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,math,hashlib,json,re
if not __debug__:raise RuntimeError("assertions required")
ROOT=Path(__file__).resolve().parents[2]
TOL=1e-10
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def close(a,b):assert abs(a-b)<=TOL,(a,b)
def table(p):
    with p.open(encoding='utf8',newline='') as f:
        rows=list(csv.DictReader(f))
    assert rows and all(None not in r and all(r.values()) for r in rows)
    return rows
def keyed(rows,fields):
    result={tuple(r[k] for k in fields.split()):r for r in rows}
    assert len(rows)==len(result)
    return result
def interval(low,high):
    x,y=float(low),float(high)
    assert 0<=x<=y<=1
    return x,y

def gate(values,expected,complete):
    # A missing row can never serve as a zero observation.
    if not complete or any(len(values.get(k,[]))!=n for k,n in expected.items()):
        return "unresolved",("NA",)*4
    assert len(expected)==61 and sum(expected.values())==66
    g=[];k=[]
    for j in [0,1]:
        means=[math.fsum(v[j] for v in values[f])/n for f,n in expected.items()]
        g.append(math.fsum(means)/len(expected))
        k.append(sum(max(v[j] for v in values[f])>=(.02+TOL if not j else .02-TOL) for f in expected))
    verdict="review" if g[0]>.005+TOL and k[0]>=5 else "stop" if g[1]<.005-TOL or k[1]<5 else "unresolved"
    return verdict,(*g,*k)

def verify(root=ROOT):
    R=root/"reports/002"
    S=R/"supplement"
    def get(name):return json.loads((R/(name+".json")).read_bytes())
    def sub(name):return table(S/(name+".csv"))
    checks=get("checks")
    proto=get("protocol")
    manifest=get("manifest")
    assert manifest["protocol"]==sha(R/"protocol.json") and manifest["lock"]==sha(R/"lock.json")
    assert manifest["base"]==proto["base"] and manifest["task_sha256"]==proto["task_sha256"]
    for p,d in get("lock")["files"].items():assert sha(root/p)==d
    pairs=keyed(table(R/"pairs.csv"),"sample layout")
    fam={k[0]:v for k,v in keyed(table(R/"families.csv"),"family").items()}
    ids={k for k,f in pairs}
    layouts=["space","compact"]
    assert len(ids)==161 and len(fam)==62 and len(pairs)==322
    assert set(pairs)=={(k,f) for k in ids for f in layouts}
    counts=Counter()
    signatures=Counter()
    known=Counter()
    for k in ids:
        a,b=[pairs[k,f] for f in layouts]
        g=a["family"]
        assert b["family"]==g and a["layer"]==b["layer"] and g in fam
        assert re.fullmatch(r"q[0-9a-f]{18}",k) and re.fullmatch(r"f[0-9a-f]{18}",g)
        counts[g]+=1
        flags=tuple(row[tag+"_name_multi"] for row in (a,b) for tag in ("B","S"))
        if "WITHHELD" not in flags:known[flags]+=1
        signatures[fam[g]["n"],a["layer"],flags]+=1
        for row in (a,b):
            assert all(row[x+"_structure"]=="ok" for x in "CSB")
            assert row["status"]=="blocked" and row["reason"]=="available_memory"
            for m in ["D","E","N","T","BU","BS","Bsum","Bmean"]:
                l,u=row[m+"_lo"],row[m+"_hi"]
                if l!="NA" or u!="NA":interval(l,u)
                assert l==u=="NA"
            assert all(row[x]=="NA" for x in "C_greedy S_greedy B_greedy epsilon singleton multi M S_exact_error".split())
    assert min(signatures.values())>=2
    assert counts=={g:int(y["n"]) for g,y in fam.items()}
    giant=max(counts,key=counts.get)
    rest={g:n for g,n in counts.items() if g!=giant}
    assert len(rest)==61 and sum(rest.values())==66 and counts[giant]==95
    for g,r in fam.items():
        assert r["cohort"]==("giant" if g==giant else "rest")
        assert r["scored"]=="0" and all(r[k]=="NA" for k in ("T_sum_lo","T_sum_hi","K_low_hit","K_high_hit"))
    verdict,stats=gate({},rest,False)
    assert verdict==checks["decision"]==manifest["primary"]=="unresolved"
    assert checks["scored"]==0 and checks["missing"]==161 and not manifest["model_loaded"]
    stage=keyed(sub("stages"),"layout budget")
    assert set(stage)=={(l,str(j)) for l in layouts for j in ([0,8,32] if l=="space" else [0,8])}
    assert all(x["scored"]=="0" and x["missing"]==x["n"]=="161" and x["expanded"]=="NA" for x in stage.values())
    groups={k[0]:v for k,v in keyed(sub("groups"),"group").items()}
    assert {k:int(x["n"]) for k,x in groups.items()}==dict(all=161,giant=95,rest=66,shared=36,added=16,none=109,n2=60,n3=66,n4=35)
    partitions=[["giant","rest"],["shared","added","none"],["n2","n3","n4"]]
    for part in partitions:assert sum(int(groups[k]["context"]) for k in part)==int(groups["all"]["context"])
    summaries=keyed(table(R/"summary.csv"),"group layout")
    masks=keyed(sub("masks"),"group layout")
    boundary=keyed(sub("boundary"),"group arm")
    edges=sub("exit_edges")
    joint=sub("eligible")
    hist=sub("exit_hist")
    keyed(edges,"group layout target kind multi C_fixed target_fixed")
    keyed(joint,"group space_B space_S compact_B compact_S")
    keyed(hist,"layout target metric value")
    def joint_counter(g):
        return Counter({tuple(r[k] for k in ("space_B","space_S","compact_B","compact_S")):int(r["n"]) for r in joint if r["group"]==g})
    assert not known-joint_counter("all")
    assert len(summaries)==len(boundary)==2*len(groups) and len(masks)==len(groups)*3
    independent=get("audit_structure")
    assert int(groups["all"]["context"])==independent["context"]["tokens"]
    denominator=0
    for (g,l),r in masks.items():
        assert r["n"]==groups[g]["n"] and int(r["histories"])==int(r["checked"])>=int(r["byte_states"])+int(r["paired"])
        assert int(r["checked"])>=int(r["C_prefixes"]) and int(r["terminal"])>0
        assert all(int(v)==0 for k,v in r.items() if k.startswith(("extra_","missing_")) or k in ["reject","stop_error","different_masks"])
        if g=="all":
            denominator+=int(r["checked"])
            assert all(int(r[k])==v for k,v in independent[l].items())
            for part in partitions:
                for k,v in r.items():
                    if k not in ("group","layout") and v!="NA":
                        assert sum(int(masks[t,l][k]) for t in part)==int(v)
    assert denominator==checks["mask_denominator"]
    for arm in ["C","B"]:
        for k in ("visited","changed","cross"):
            want=int(boundary["all",arm][k])
            assert want==independent["boundary"][arm+"_"+k]
            for part in partitions:assert sum(int(boundary[t,arm][k]) for t in part)==want
    for part in partitions:
        assert sum((joint_counter(t) for t in part),Counter())==joint_counter("all")
    def edges_by(g):
        return Counter({tuple(r[k] for k in ("layout","target","kind","multi","C_fixed","target_fixed")):int(r["edges"]) for r in edges if r["group"]==g})
    for part in partitions:assert sum((edges_by(t) for t in part),Counter())==edges_by("all")
    for g,row in groups.items():
        n=int(row["n"])
        assert sum(joint_counter(g).values())==n
        for j,f in enumerate(layouts):
            main=summaries[g,f]
            assert int(main["questions"])==int(main["missing"])==n and main["families"]==row["families"]
            assert main["scored"]=="0"
            assert all(main[k]=="NA" for k in ("D","E","N","T","greedy_switches"))
            assert tuple(main[k] for k in ("G_lo","G_hi","K_low","K_high"))==stats
            assert main["decision"]==(verdict if (g,f)==("rest","space") else "NA")
            for k in ["canonical","augmented","checked"]:assert main[k]==masks[g,f+"_short"][k]
            if g=="all":
                assert int(main["canonical"])==proto["population"]["positions"] and int(main["augmented"])==independent[f]["augmented"]
            for i,t in enumerate(("B","S")):
                pop=sum(v for key,v in joint_counter(g).items() if key[2*j+i]=="1")
                assert int(main[t+"_multi_name_questions"])==pop
                entries={k:v for k,v in edges_by(g).items() if k[:2]==(f,t)}
                assert sum(entries.values())==int(main[t+"_exits"])
                if g=="all":
                    cross=get("supplement/exit_audit")
                    assert cross["checked"][f+"_"+t]==sum(entries.values()) and cross["differences"]==0
                if g=="all":
                    for metric in ("total","multi","M"):
                        a=[x for x in hist if (x["layout"],x["target"],x["metric"])==(f,t,metric)]
                        assert sum(int(x["n"]) for x in a)==n
                        expected=sum(v for k,v in entries.items() if metric=="total" or k[3]=="1" and (metric=="multi" or k[2]=="name"))
                        assert sum(int(x["value"])*int(x["n"]) for x in a)==expected
                        if metric=="M":assert sum(int(x["n"]) for x in a if int(x["value"])>0)==pop
    synth=get("controls")
    errors=[]
    for i,x in enumerate(synth["examples"]):
        a,b,m=x["input"]
        ca=a/(a+b)
        ba=a+m*(x["after"][0] if x["after"] else 1)
        for v,w in zip(x["C"]+x["B"],[ca,1-ca,ba,1-ba]):errors.append(abs(v-w))
        close(sum(x["C"]),1)
        close(sum(x["B"]),1)
        for key in ("D","E","N"):
            y=abs(ca-ba) if key=="D" or x["after"] else 0.
            errors.append(abs(x["metrics"][key]-y))
            l,u=interval(*x["zero"][key])
            assert l-TOL<=y<=u+TOL
        if i<2:assert x["greedy"]==[1,0 if m>b else 1]
    assert len(synth["examples"])==4 and max(errors)<=TOL
    for name in ["exact_S_error","exact_H_error"]:close(synth["additional"][name],0)
    resources=manifest["resources"]
    runs=sub("resources")
    close(math.fsum(float(r["cpu"]) for r in runs),resources["cpu"])
    close(math.fsum(float(r["wall"]) for r in runs),resources["wall"])
    assert max(int(r["peak"]) for r in runs)==resources["peak"]<8*2**30
    downloads=sub("downloads")
    assert sum(int(r["received"]) for r in downloads)==resources["download"]<3*2**30
    assert resources["fee"]==resources["gpu_seconds"]==0 and resources["bytes_before_pack"]<8*2**30
    assert [r["sha256"] for r in downloads if r["path"]=="model/model.safetensors"]==[proto["weights"]]
    for r in sub("memory"):
        assert int(r["fp32"])+int(r["runtime"])+int(r["workspace"])==int(r["estimated"])
        assert int(r["deficit"])==int(r["estimated"])+int(r["reserve"])-int(r["available"])>0
    return dict(pairs=len(pairs),families=len(fam),mask_checks=denominator,matched_counts_delta=0,
        synthetic_max_error=max(errors),real_max_error="NA",scored=0,G_K=stats,decision=verdict)
if __name__=="__main__":
    result=verify()
    R=ROOT/"reports/002"
    if (R/"FILES.csv").exists():
        for r in table(R/"FILES.csv"):
            p=ROOT/r["path"]
            assert p.resolve().is_relative_to(ROOT) and sha(p)==r["sha256"] and p.stat().st_size==int(r["bytes"])
            if p.suffix==".csv":assert len(table(p))==int(r["rows"])
        assert json.loads((R/"supplement/public_audit.json").read_bytes())==json.loads(json.dumps(result))
    print(json.dumps(result,indent=2))
