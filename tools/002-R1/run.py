"""Private Linux execution only. Start with watch.py, never in a checkout."""
import sys,platform,importlib.metadata as packages,traceback,random
from pathlib import Path
import records as ck,watch,weights,controls,structure,exit_masks,audit_structure
from probe import evaluate
from language import *
SOURCE=Path(__file__).resolve().parent

def check_inputs():
    assert sha(R/"protocol.json")==ck.PROTOCOL
    protocol=load(R/"protocol.json")
    for p,k in [(L/"development.jsonl","development"),(SRC,"structure"),(L/"q3-paths.json","paths")]:
        assert sha(p)==protocol[k+"_sha256"]
    qs,paths=data()
    order=[q["id"] for q in qs]
    assert hashlib.sha256(json.dumps(order,ensure_ascii=False,indent=1).encode()).hexdigest()==protocol["order_sha256"]
    return qs,paths,protocol

def memory(stage,amount):
    m=watch.inspect_memory()
    with (R/"memory.jsonl").open("a") as f:
        print(json.dumps(dict(time=stamp(),stage=stage,required=amount,**m)),file=f)
    if m["available"]<amount:raise MemoryError(stage)

def lock(protocol):
    clock=load(Path("clock.json"))
    assert clock["start"]<=time.time()<clock["stop_scoring"]<=clock["end"]-2700
    assert clock["end"]-clock["start"]<=43200 and clock["attempt"]>=1
    assert sys.platform=="linux" and sys.version_info[:2]==(3,12) and platform.machine()=="x86_64"
    assert set(watch.cpus())==set(watch.os.sched_getaffinity(0)) and len(watch.cpus())<=2
    assert watch.os.environ["HF_HUB_OFFLINE"]=="1" and watch.os.environ["CUDA_VISIBLE_DEVICES"]==""
    model={**protocol["files"],"model.safetensors":protocol["weights"]}
    assert {x.name for x in M.iterdir()}==set(model)
    for n,h in model.items():assert sha(M/n)==h
    assert hashlib.sha256(load(M/"tokenizer_config.json")["chat_template"].encode()).hexdigest()==protocol["template_sha256"]
    wheels=load(SOURCE/"linux312.json")
    for n,x in wheels.items():assert packages.version(n)==x["version"]
    assert load(R/"installed.json")=={n:x["sha256"] for n,x in wheels.items()}
    assert not any(x.metadata["Name"].lower().startswith("nvidia") for x in packages.distributions())
    rec=dict(base=ck.BASE,task=ck.TASK,authorization="002-R1 CPU only",protocol=ck.PROTOCOL,
        clock=clock,python=sys.version,linux=platform.release(),cpu=platform.machine(),cpus=watch.cpus(),
        wheels=wheels,model=model,seed=20261222,threads=dict(torch=2,other=1),
        inputs={k:protocol[k+"_sha256"] for k in ["order","paths","structure","development"]},
        patch={p.name:sha(p) for p in SOURCE.glob("*.py")},budget=dict(rss=8<<30,disk=8<<30,download=3<<30))
    p=R/"lock.json"
    if not p.exists():
        assert not list(C.glob("*/[0-9]*.json"))
        ck.atomic(p,dict(time=stamp(),settings=rec))
    assert load(p)["settings"]==rec
    return sha(p),clock

def checks(qs,runtime,key):
    cert=R/"verified.json"
    def files():
        return {str(p):sha(p) for p in [C/"order.json",C/"exit_masks.json",R/"controls.json",R/"audit_structure.json",
                                       *sorted((C/"struct").glob("*.json"))]}
    if cert.exists():
        assert load(cert)==dict(lock=key,files=files())
        return
    assert not (C/"struct").exists(),"retain incomplete structure separately"
    save(C/"order.json",[q["id"] for q in qs])
    save(R/"controls.json",controls.synthetic())
    structure.run(runtime)
    a=audit_structure.audit()
    assert [a[k]["checked"] for k in ("space_short","compact_short","space_extended")]==[33669,33347,39917]
    assert a["context"]["tokens"]==81615
    for i in range(161):
        for m in load(C/"struct"/f"{i:03d}.json")["formats"].values():ck.mask(m)
    exit_masks.run()
    import audit_exits
    masks=load(C/"exit_masks.json")
    assert len(masks)==644
    for fmt in ["space","compact"]:
        for target,expected in zip("SB",[52,58]):
            assert sum(any(e["kind"]=="name" and len(e["reach"])>1 for e in x["edges"])
                       for x in masks if x["fmt"]==fmt and x["target"]==target)==expected
    save(R/"audit_structure.json",a)
    ck.atomic(cert,dict(lock=key,files=files()))

def run():
    ck.require(__debug__ and Path.cwd().parent==Path("/workspaces") and not (Path.cwd().stat().st_mode&0o077))
    assert not any((p/".git").exists() for p in [Path.cwd(),*Path.cwd().parents])
    C.mkdir(exist_ok=True)
    qs,paths,protocol=check_inputs()
    key,clock=lock(protocol)
    memory("preflight",weights.size()+(640+896+1024)*watch.MiB)
    random.seed(20261222)
    runtime=startup()
    tok,vocab,V=runtime
    backend=Backend(tok,V,vocab)
    rev={v:k for k,v in vocab.items()}
    checks(qs,runtime,key)
    memory("tokenizer",weights.size()+1920*watch.MiB)
    import torch
    assert torch.get_num_threads()==2 and torch.get_num_interop_threads()==1
    model=weights.load_cpu()
    assert model.lm_head.out_features==V and all(t.dtype==torch.float32 and t.device.type=="cpu" for t in model.parameters())
    assert model.config._attn_implementation=="eager" and not model.training and torch.are_deterministic_algorithms_enabled()
    with torch.inference_mode():
        planned=[C/str(j)/f"{i:03d}.json" for j in range(5) for i in range(161)]
        assert [p.exists() for p in planned]==sorted((p.exists() for p in planned), reverse=True)
        assert not (R/"failure.jsonl").exists()
        gap=False
        for phase,(fmt,goal) in enumerate(ck.PHASES):
            times=[]
            for i,q in enumerate(qs):
                p=C/str(phase)/f"{i:03d}.json"
                prev=None
                for j in range(0 if fmt=="space" else 3,phase):
                    prev=ck.read(C/str(j)/p.name,ck.metadata(key,clock["attempt"],q,i,j,prev),prev)
                meta=ck.metadata(key,clock["attempt"],q,i,phase,prev)
                fresh=not p.exists()
                try:
                    if not fresh:
                        assert not gap
                        row=ck.read(p,meta,prev)
                    else:
                        gap=True
                        assert time.time()<clock["stop_scoring"]
                        ck.atomic(R/"active.json",meta)
                        d=evaluate(q,paths[q["id"]][int(fmt=="space")],fmt,i,goal,tok,vocab,rev,model,backend,prev and prev["data"])
                        try:row=ck.commit(p,d,meta,prev)
                        except Exception:
                            ck.atomic(R/"invalid.json",d)
                            raise
                        (R/"active.json").unlink()

                    times.append(row["data"]["wall"])
                    with (R/"progress.jsonl").open("a") as f:
                        print(json.dumps(dict(time=stamp(),phase=phase,i=i,new=fresh,seconds=times[-1],
                            remaining_stage_estimate=sum(times)*158/3 if i==2 else None)),file=f)
                except Exception as e:
                    with (R/"failure.jsonl").open("a") as f:
                        print(json.dumps(dict(time=stamp(),meta=meta,error=type(e).__name__,trace=traceback.format_exc())),file=f)
                    raise
    ck.atomic(R/"finished.json",dict(lock=key,end=stamp()))
if __name__=="__main__":run()
