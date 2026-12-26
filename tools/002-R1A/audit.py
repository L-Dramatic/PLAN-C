"""Read-only, offline audit of R1. The working directory must be outside Git."""
import sys,os,time,datetime,json,hashlib,csv,collections,platform
from pathlib import Path
from math import fsum
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from measures import *
def load(p):return json.loads(p.read_bytes())
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def normalized(p):return hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
def dump(p,data):p.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=1)+"\n",encoding="utf8",newline="\n")
def verified(p,h):
    require(sha(p)==h,"hash mismatch")
def identity(item):
    return tuple((item["result"]["choices"][a]["tool"],item["result"]["choices"][a]["path"]) for a in "CSB")
def input_checks(c,root,old,ret,dev,structure,tok,inventory,task):
    import freeze,records
    public=root/"reports/002-R1"
    source=ret/"evidence/lock.json"
    require(normalized(public/"lock.json")==c["public_lock_sha256"])
    public_lock=load(public/"lock.json")
    verified(source,c["source_lock_sha256"])
    verified(task,c["task_sha256"])
    require(public_lock["source_lock_sha256"]==sha(source))
    a=load(source)["settings"]
    protocol=ret/"evidence/protocol.json"
    verified(protocol,c["protocol_sha256"])
    require(normalized(root/"reports/002/protocol.json")==sha(protocol)==a["protocol"]==records.PROTOCOL)
    require(a["clock"]["attempt"]==public_lock["attempt"]==1 and a["task"]==public_lock["task"]==records.TASK)
    require(a["base"]==public_lock["base"]==records.BASE)
    policy=load(protocol)
    require({**policy["files"],"model.safetensors":policy["weights"]}==a["model"]==c["model_digests"]==public_lock["model"])
    verified(tok,policy["files"]["tokenizer.json"])
    require(a["inputs"]==public_lock["inputs"]==c["input_digests"])
    for k,p in dict(paths=dev/"q3-paths.json",development=dev/"development.jsonl",structure=structure,order=ret/"cache/order.json").items():
        require(a["inputs"][k]==policy[k+"_sha256"])
        verified(p,a["inputs"][k])
    cert=load(ret/"evidence/verified.json")
    require(cert["lock"]==load(ret/"evidence/finished.json")["lock"]==sha(source))
    require(len(cert["files"])==165)
    for path,h in cert["files"].items():
        f=(ret/path).resolve()
        require(f.is_relative_to(ret))
        verified(f,h)
    freeze.L=dev
    freeze.SRC=structure
    qs,paths=freeze.data()
    require([q["id"] for q in qs]==load(ret/"cache/order.json"))
    sizes=collections.Counter(q["family"] for q in qs)
    require([len(qs),len(sizes),max(sizes.values()),sum(sizes.values())-max(sizes.values()),len(sizes)-1]==c["population"])
    expected={f"cache/{j}/{i:03d}.json" for j in range(5) for i in range(161)}
    require({p.relative_to(ret).as_posix() for j in range(5) for p in (ret/"cache"/str(j)).iterdir()}==expected)
    manifest=load(inventory)
    for name in expected|{"evidence/lock.json","evidence/protocol.json","evidence/verified.json","evidence/finished.json"}:
        f=ret/name
        require(manifest[name]==[f.stat().st_size,sha(f)],"return integrity")
    return qs,paths,sizes
def verify_arms(row,q,pair,fmt,vocab,reverse):
    import replay,export
    d=row["data"]
    raw,spans=verify_order([f["name"] for f in q["function"]],pair,fmt,vocab)
    trajectory=replay.audit(q,pair,fmt,d,vocab,reverse)
    original=export.recompute(d)
    info,mass=analyze_paths(d,pair,raw,spans,vocab,reverse)
    for k in ["M","epsilon","multi"]:equal(mass[k],original[k])
    bounds,interval,mc,mb=marginal(d)
    return info,mass,bounds,interval,mc,mb,trajectory
def run(repo,ret,dev,structure,tok,inventory,task,lock):
    start=time.perf_counter()
    checkouts=[Path.cwd(),*Path.cwd().parents]
    require(__debug__ and not any((p/".git").exists() for p in checkouts),"isolation")
    old=repo/"tools/002-R1"
    c=load(lock)
    for k,h in c["old_code"].items():require(normalized(old/k)==h)
    sys.path.insert(0,str(old))
    import records,replay
    require(records.PHASES==(("space",0),("space",8),("space",32),("compact",0),("compact",8)))
    qs,paths,sizes=input_checks(c,repo,old,ret,dev,structure,tok,inventory,task)
    giant=max(sizes,key=sizes.get)
    groups={k:i for i,k in enumerate(sizes)}
    vocab,reverse=replay.vocabularies(tok)
    outputs=[];count=0;histories=0;seen=set();max_error=0
    oldT=collections.defaultdict(list)
    for i,q in enumerate(qs):
        require(time.time()<datetime.datetime.fromisoformat(c["deadline"]).timestamp(),"time")
        primary={}
        previous=parent=None
        for j,(fmt,goal) in enumerate(records.PHASES):
            pair=paths[q["id"]][int(fmt=="space")]
            if not goal:parent=None
            meta=records.metadata(c["source_lock_sha256"],1,q,i,j,parent)
            row=records.read(ret/"cache"/str(j)/f"{i:03d}.json",meta,parent)
            require(row["hash"] not in seen,"duplicate")
            seen.add(row["hash"])
            details=verify_arms(row,q,pair,fmt,vocab,reverse)
            max_error=max(max_error,details[-1]["max_probability_error"])
            histories+=details[-1]["histories"]
            count+=1
            d=row["data"]
            chosen=identity(d)
            if goal==0:previous=chosen
            else:require(previous==chosen,"deepening changed path")
            if goal==8:
                primary[fmt]=(details,d,chosen)
            if goal==32 and q["family"]!=giant:
                oldT[q["family"]].append(d["snapshot"]["metrics"]["T"])
            parent=row
        (p,s,sc),(z,t,tc)=primary["space"],primary["compact"]
        choices=(sc[0][0],sc[2][0],tc[0][0],tc[2][0])
        relation_code=relation(*choices)
        require(p[0]["event"]=="identical","space path")
        require((z[0]["event"]=="switch")== (choices[2]!=choices[3]))
        c_tv=tv(s["result"]["C"],t["result"]["C"])
        equal(c_tv,cross_check(envelope(s["result"]["C"],[]),envelope(t["result"]["C"],[]))[0])
        b_lo,b_hi=cross_check(p[2],z[2])
        gap=p[3][1]+c_tv+b_hi-z[3][0]
        require(gap>=-TOL,"triangle")
        outputs.append(dict(group=groups[q["family"]],rest=q["family"]!=giant,layer=q["layer"],
            relation=relation_code,canonical_change=choices[0]!=choices[2],all_paths_change=choices[1]!=choices[3],
            switch=choices[2]!=choices[3],departure=z[0],space_mass=p[1],compact_mass=z[1],
            marginal_change=None if z[5] is None else z[4]!=z[5],
            compact_C_top_greedy=z[4]==choices[2],compact_B_top_greedy=None if z[5] is None else z[5]==choices[3],
            pending=t["snapshot"]["B"]["width_mass"],space_lo=p[3][0],space_hi=p[3][1],
            compact_lo=z[3][0],compact_hi=z[3][1],C_tv=c_tv,B_lo=b_lo,B_hi=b_hi,slack=gap))
    old=records.group_result(oldT,{f:n for f,n in sizes.items() if f!=giant},True)
    with (repo/"reports/002-R1/summary.csv").open(encoding="utf8") as f:
        match,=[r for r in csv.DictReader(f) if r["layout"]=="space" and r["budget"]=="32"]
    for k,v in zip(("G_lo","G_hi","K_lo","K_hi"),old):equal(float(match[k]),v)
    require(match["decision"]==old[4]=="stop")
    require(count==len(seen)==805 and max_error<=1e-4 and not ({"torch","transformers","xgrammar"}&set(sys.modules)))
    checks=dict(records=count,trajectory_histories=histories,candidates=458,formats=2,order_mismatches=0,distinct_envelopes=len(seen),
        max_existing_cache_error=max_error,original=old,space_identical=len(outputs),S_identical=len(outputs)*2,
        phase_consistency=len(outputs)*2,triangles=sum(r["slack"]>=-TOL for r in outputs),
        min_triangle_slack=min(r["slack"] for r in outputs),new_forwards=0,python=platform.python_version(),
        wall=time.perf_counter()-start,cpu=time.process_time())
    dump(Path("details.json"),outputs)
    dump(Path("verification.json"),checks)
if __name__=="__main__":
    try:run(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
    except Exception as err:
        import traceback
        print(type(err).__name__,[(Path(t.filename).name,t.lineno) for t in traceback.extract_tb(err.__traceback__)])
        sys.exit(1)
