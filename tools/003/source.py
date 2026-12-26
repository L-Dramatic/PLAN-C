"""Read only the authorized R1 inputs and checkpoints. No execution of model code."""
from pathlib import Path
import csv,json,sys,hashlib,time,datetime,collections
from rules import need,close,on_shell,distribution,choose
from crosscheck import check

def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def normalized(p):return hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
def load(p):return json.loads(p.read_bytes())
def save(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=1)+"\n",encoding="utf8",newline="\n")
def manifest(root,settings):
    for name,source in settings["source"].items():
        folder=root/"reports"/name
        f=folder/"FILES.csv"
        need(normalized(f)==source["manifest_sha256"] and normalized(folder/"lock.json")==source["lock_sha256"])
        lines=list(csv.DictReader(f.read_text(encoding="utf8").splitlines()))
        need(len(lines)==len({r["path"] for r in lines})==source["files"])
        for r in lines:
            p=(root/r["path"]).resolve()
            need(p.is_relative_to(root) and normalized(p)==r["sha256"],"old manifest")
def initialize(root,returned,dev,structure,tokenizer,inventory,prior_task,task,lock):
    global limit
    need(__debug__ and not any((d/".git").exists() for d in [Path.cwd(),*Path.cwd().parents]))
    settings=load(lock)
    limit=datetime.datetime.fromisoformat(settings["deadline"]).timestamp()
    need(sha(task)==settings["task_sha256"] and time.time()<limit)
    manifest(root,settings)
    old=root/"tools/002-R1"
    sys.path[:0]=[str(old),str(root/"tools/002-R1A")]
    import audit,replay,records
    prev=load(root/"reports/002-R1A/lock.json")
    for k,v in prev["old_code"].items():need(normalized(old/k)==v)
    qs,paths,sizes=audit.input_checks(prev,root,old,returned,dev,structure,tokenizer,inventory,prior_task)
    need(sha(returned/"evidence/lock.json")==settings["source_lock_sha256"])
    cfg=load(returned/"evidence/lock.json")["settings"]
    need(cfg["inputs"]==settings["inputs"] and cfg["model"]==settings["model_digests"])
    need(cfg["clock"]["attempt"]==settings["source_attempt"]==1)
    need(records.PHASES==(("space",0),("space",8),("space",32),("compact",0),("compact",8)))
    need(len(qs)==161 and len(sizes)==62 and max(sizes.values())==95)
    return settings,qs,paths,sizes,replay.vocabularies(tokenizer)
def read_pair(settings,returned,q,i,fmt):
    import records
    parent=None
    for j in ([0,1] if fmt=="space" else [3,4]):
        meta=records.metadata(settings["source_lock_sha256"],settings["source_attempt"],q,i,j,parent)
        row=records.read(returned/"cache"/str(j)/f"{i:03d}.json",meta,parent)
        if parent:need(row["data"]["result"]["choices"]==parent["data"]["result"]["choices"],"0/8")
        parent=row
    return row["data"]
def iterate(state,returned,baseline=False):
    import replay,language,measures
    settings,qs,paths,sizes,(vocab,rev)=state
    giant=max(sizes,key=sizes.get)
    family={f:i for i,f in enumerate(sizes)}
    for i,q in enumerate(qs):
        need(time.time()<limit,"deadline")
        both={}
        for fmt in ("space","compact"):
            d=read_pair(settings,returned,q,i,fmt)
            pair=paths[q["id"]][int(fmt=="space")]
            raw,spans=measures.verify_order([f["name"] for f in q["function"]],pair,fmt,vocab)
            c,s=language.trees(pair)
            b=language.Byte(raw,vocab,rev)
            need(b.spans()==spans and len(c.paths)==c.n==len(raw))
            need(not set(c.paths)&set(c.A) and sorted(c.paths.values())==list(range(c.n)))
            scores={tuple(h):{int(t):v for t,v in z.items()} for h,z,_ in d["raw"]["scores"]}
            if baseline:
                replay.audit(q,pair,fmt,d,vocab,rev)
                measures.analyze_paths(d,pair,raw,spans,vocab,rev)
                for h,edges in c.A.items():
                    reachable,allowed=b.state(h)
                    need(c.R[h]<=reachable and edges<=allowed and h in scores and scores[h].keys()==allowed,"coverage")
                    distribution(scores[h],allowed)
            both[fmt]=(c,b,scores,d["result"])
        yield family[q["family"]],q["family"]!=giant,both
def restore(state,returned):
    from measures import relation
    from rules import condition
    edge_set=set();position=set()
    counts=collections.Counter()
    history=coverage=chains=eligible=0
    predictions=[]
    for family,rest,both in iterate(state,returned,True):
        choices=[]
        for fmt in ("space","compact"):
            c,b,scores,result=both[fmt]
            history+=len(c.A)
            coverage+=sum(len(scores[h]) for h in c.A)
            first=result["choices"]
            need(first["S"]["path"]==first["C"]["path"])
            choices.extend(first[k]["tool"] for k in ("C","B"))
            p,q=map(tuple,(first["C"]["path"],first["B"]["path"]))
            if fmt=="space":
                need(p==q,"space path")
                continue
            need(p!=q,"compact path")
            j=next(i for i,(x,y) in enumerate(zip(p,q)) if x!=y)
            h=p[:j];t=q[j]
            need(t==choose(scores[h],b.state(h)[1]) and t not in c.A[h])
            edge_set.add((h,t))
            position.add((len(b.raw(h)),len(b.raw(h+(t,)))))
            eligible+=on_shell(b,h+(t,),b.state(h+(t,))[0])
            # Derive the conditional prediction before any intervention replay.
            cond=condition(c,b,scores,result["base"])
            predictions.append(cond)
            chains+=cond is not None
        cls=relation(*choices)
        counts["all",cls]+=1
        if rest:counts["rest",cls]+=1
    need((counts["all","a"],counts["all","c"],counts["rest","a"],counts["rest","c"])==(154,7,63,3),"old comparisons")
    common=next(iter(edge_set)) if len(edge_set)==1 and eligible==161 else None
    stats=dict(history=history,allowed_scores=coverage,paths_replayed=322,paths_consistent=322,
        common_candidates=len(edge_set),position_groups=len(position),shell_first=eligible,chains=chains,
        verified_prior=[[154,7],[63,3]],J1_identified=common is not None)
    return common,predictions,stats
