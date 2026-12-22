from probe import *
from weights import size,load_cpu
import importlib.metadata as meta
import traceback
def guard():
    policy=load(R/"protocol.json")
    assert sha(R/"protocol.json")=="55074c9a386e694bee226f3452f7380ad6e5da500f6220f3a73db1995cf2e6a8"
    assert sha(M/"model.safetensors")==policy["weights"]
    for f,v in policy["files"].items():assert sha(M/f)==v
    assert sha(L/"development.jsonl")==policy["development_sha256"] and sha(L/"q3-paths.json")==policy["paths_sha256"]
    assert sha(SRC)==policy["structure_sha256"]
    assert load(R/"synthetic.json")["passed"]
    assert all(load(C/"struct"/f"{i:03d}.json")["formats"] for i in range(161))
    assert psutil.Process().cpu_affinity()==[0,1]
    # Upper envelope for safetensors mappings, FP32 conversion, runtime & workspace.
    weights=(M/"model.safetensors").stat().st_size
    runtime=640*2**20
    work=896*2**20
    reserve=1024**3
    estimate=size()+runtime+work
    available=psutil.virtual_memory().available
    assert estimate<8*2**30
    rec=dict(time=stamp(),available=available,estimated=estimate,reserve=reserve,deficit=max(0,estimate+reserve-available),
        workspace=work,runtime=runtime,weight_bytes=weights,fp32=size())
    with open("memory.jsonl","a") as f:print(json.dumps(rec),file=f)
    print(rec)
    return not rec["deficit"]
def run():
    if not guard():
        print("blocked: insufficient available physical memory before model load")
        sys.exit(3)
    lock=load(R/"lock.json")
    for f,d in lock["files"].items():assert sha(Path(f))==d
    for name,v in lock["packages"].items():assert meta.version(name)==v
    fingerprint=sha(R/"lock.json")
    import torch
    tok,vocab,V=startup()
    backend=Backend(tok,V,vocab)
    rev={v:k for k,v in vocab.items()}
    rows,paths=data()
    if psutil.virtual_memory().available<size()+1920*2**20:
        raise MemoryError("after tokenizer setup")
    start=time.monotonic()
    model=load_cpu()
    model.eval().requires_grad_(False)
    assert model.lm_head.out_features==V and all(t.dtype==torch.float32 and t.device.type=="cpu" for t in model.parameters())
    assert model.config._attn_implementation=="eager" and not model.training and torch.are_deterministic_algorithms_enabled()
    print("loaded",time.monotonic()-start)
    parent=None
    with torch.inference_mode():
        for fmt,goal in [("space",0),("space",8),("space",32),("compact",0),("compact",8)]:
            dr=C/(fmt+str(goal))
            dr.mkdir(exist_ok=True)
            for ix,q in enumerate(rows):
                path=dr/f"{ix:03d}.json"
                if path.exists():
                    assert load(path)["lock"]==fingerprint
                    continue
                prior=load(parent/path.name) if goal else None
                if prior:assert prior["lock"]==fingerprint
                try:
                    result=evaluate(q,paths[q["id"]][int(fmt=="space")],fmt,ix,goal,tok,vocab,rev,model,backend,prior)
                    result.update(lock=fingerprint,ix=ix,fmt=fmt,time=stamp())
                    save(path,result)
                    if ix%5==0:print(fmt,goal,ix,"ok",round(result["wall"],2))
                except Exception as e:
                    with open("failure.jsonl","a") as f:print(json.dumps(dict(ix=ix,fmt=fmt,goal=goal,
                        time=stamp(),error=type(e).__name__,trace=traceback.format_exc())),file=f)
                    raise
            parent=dr
if __name__=="__main__":run()
