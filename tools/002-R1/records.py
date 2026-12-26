"""Immutable checkpoints. Full envelopes and keys stay in private storage."""
from pathlib import Path
import hashlib,json,os,math,tempfile
BASE="c6375686b0bcdcc47f220c1ba7c644d1703a9bbc"
PROTOCOL="55074c9a386e694bee226f3452f7380ad6e5da500f6220f3a73db1995cf2e6a8"
TASK="f05ebf0c773c28f2fc93976cb2040dd44c8fce7b4d69b9417d89efeea7ba7df3"
PHASES=(("space",0),("space",8),("space",32),("compact",0),("compact",8))
TOL=1e-10
def require(value,reason="invalid"):
    if not value:raise ValueError(reason)
def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def atomic(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=p.parent)
    with os.fdopen(fd,"w",encoding="utf8",newline="\n") as f:
        json.dump(x,f,ensure_ascii=False,allow_nan=False,separators=(",",":"))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp,p)
def mask(m):
    require(m and m["errors"]==[] and "blocked" not in m,"backend")
    counts=m["counts"]
    require(counts["checked"]>=counts["terminal"]>0 and
            all(v==0 for k,v in counts.items() if k not in ("checked","terminal")),"mask")
def close(x,y):require(math.isfinite(x) and abs(x-y)<=TOL,"numeric")
def distribution(x,n):
    require(len(x)==n and min(x)>=0)
    close(math.fsum(x),1.)
def variation(x,y):
    return math.fsum(abs(a-b) for a,b in zip(x,y,strict=True))/2
def validate(d,meta,parent=None):
    goal=meta["goal"]
    require(d["goal"]==goal and all(k in d for k in
        ("result","snapshot","trace","raw","masks","pending","legal_logmass","mask_and_checks","wall","cpu","carried","intervals")))
    mask(d["masks"])
    r=d["result"]
    a=d["snapshot"]
    n=meta["n"]
    raw=d["raw"]
    require(raw["scores"] and len(raw["scores"])==len(d["legal_logmass"]) and
            set(raw)>={"checks","demand","prefixes","cost","scores"})
    require(d["wall"]>=0 and d["cpu"]>=0 and d["mask_and_checks"]>=0)
    for v in raw["checks"]:require(v["ok"] and 0<=v["p"]<=1e-4 and v["logit"]>=0,"KV")
    if meta["ix"]<3 and not goal:
        require(any("root" in v["tag"] for v in raw["checks"]),"missing root")
    require(r["S_intervals"] and len(r["S_intervals"])==len(r["S_trace"])+1)
    for k in ("S_error_settle","H_error_settle","C_error","S_error"):close(r[k],0)
    for z in (r["C"],r["S"],r["full"]["sum_p"],r["full"]["mean_p"]):distribution(z,n)
    close(variation(r["C"],r["S"]),r["SC"])
    require(r["control_end"]["B"]["width_mass"]==0)
    for k in ("base","S_first"):
        first=r[k]
        close(first["k_error"],0)
        close(sum(first["k"])+first["epsilon"],1)
        close(math.fsum(e["w"] for e in first["exits"]),first["epsilon"])
        for name in ("F","U"):distribution(first[name],n)
        f=list(first["k"]);u=f.copy()
        for i,x in enumerate(f):
            close(x,first["via"][i])
            require(0<=x<=r["C"][i]+TOL)
        for e in first["exits"]:
            ids=e["R"]
            require(e["kind"] in ("name","tail","shell","boundary") and e["w"]>=0)
            require(ids and sorted(set(ids))==ids and min(ids)>=0 and max(ids)<n)
            distribution(e["f"],len(ids))
            for i,v in zip(ids,e["f"]):
                f[i]+=e["w"]*v
                u[i]+=e["w"]/len(ids)
        close(variation(f,first["F"]),0)
        close(variation(u,first["U"]),0)
    for pair in ("CS","CB","SB"):
        x,y=[r["choices"][i] for i in pair]
        event="identical" if x["path"]==y["path"] else "reroute" if x["tool"]==y["tool"] else "switch"
        require(r["changes"][pair]["event"]==event)
        require(x["path"] and y["path"] and 0<=x["tool"]<n and 0<=y["tool"]<n)
    for k in ("B","H"):
        close(sum(a[k]["settled"])+a[k]["width_mass"],1)
    close(sum(v[1] for h,v in d["pending"]),a["B"]["width_mass"])
    require(len(d["trace"])==a["expanded"]<=goal)
    require(a["expanded"]==goal or a["B"]["width_mass"]<=.001)
    require(len(d["intervals"])==a["expanded"]+1 and d["intervals"][-1]==a["metrics"])
    for seq in [r["S_intervals"],d["intervals"]]:
        for i,item in enumerate(seq):
            for k,(l,h) in item.items():
                require(0<=l<=h<=1+TOL)
                if i:require(l+TOL>=seq[i-1][k][0] and h<=seq[i-1][k][1]+TOL)
            for j in range(2):close(item["T"][j],min(item[k][j] for k in "DEN"))
    if parent:
        require(parent["result"]==r and parent["trace"]==d["trace"][:len(parent["trace"])])
        require(parent["intervals"]==d["intervals"][:len(parent["intervals"])])
        if meta["ix"]<3 and not parent["trace"] and d["trace"]:
            require(any(v["tag"]=="first expansion" for v in raw["checks"]))
def metadata(lock,attempt,q,ix,phase,parent):
    fmt,goal=PHASES[phase]
    return dict(lock=lock,attempt=attempt,id=q["id"],family=q["family"],n=len(q["function"]),
                ix=ix,phase=phase,fmt=fmt,goal=goal,parent=parent["hash"] if parent else None)
def read(p,meta,parent=None):
    e=json.loads(p.read_bytes())
    require(e["meta"]==meta and e["hash"]==digest([meta,e["data"]]),"checkpoint integrity")
    validate(e["data"],meta,parent["data"] if parent else None)
    return e
def commit(p,d,meta,parent=None):
    require(not p.exists(),"existing checkpoint")
    d=json.loads(json.dumps(d,allow_nan=False))
    validate(d,meta,parent["data"] if parent else None)
    atomic(p,dict(meta=meta,data=d,hash=digest([meta,d])))
    return read(p,meta,parent)
def group_result(values,expected,controls):
    if not controls or set(values)!=set(expected) or any(len(values[k])!=n for k,n in expected.items()):
        return ("NA",)*4+("unresolved",)
    require(len(expected)==61 and sum(expected.values())==66)
    lower,upper=[math.fsum(math.fsum(x[j] for x in rows)/len(rows) for rows in values.values())/61 for j in (0,1)]
    kl=sum(max(x[0] for x in rows)>.02+TOL for rows in values.values())
    kh=sum(max(x[1] for x in rows)>=.02-TOL for rows in values.values())
    verdict="review" if lower>.005+TOL and kl>=5 else "stop" if upper<.005-TOL or kh<5 else "unresolved"
    return lower,upper,kl,kh,verdict

