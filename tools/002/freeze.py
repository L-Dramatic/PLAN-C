from pathlib import Path
import hashlib,json,csv,datetime,collections
L=Path("../plan-c/local/private")
R=Path("reports/002")
C=Path("cache")
M=Path("model")
SRC=Path("../plan-c/reports/001/structure.csv")
BASE="05ce2f5e380e92d6642dd94ba8e6893abd38c7cf"
def sha(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def load(p):return json.loads(p.read_bytes())
def stamp():return datetime.datetime.now().astimezone().isoformat(timespec="seconds")
def save(p,o):
 tmp=p.with_suffix(".new")
 tmp.write_text(json.dumps(o,ensure_ascii=False,allow_nan=False,indent=1),encoding="utf8",newline="\n")
 tmp.replace(p)
def data():
 rows=list(map(json.loads,(L/"development.jsonl").read_bytes().splitlines()))
 paths=load(L/"q3-paths.json")
 with SRC.open(encoding="utf8") as f:tags=list(csv.DictReader(f))
 ids=[q["id"] for q in rows]
 assert len(set(ids))==len(rows)==161 and ids==list(paths)==[t["id"] for t in tags]
 ns=collections.Counter()
 sizes=collections.Counter()
 groups=collections.Counter()
 for q,t in zip(rows,tags):
    q["layer"]={"11":"shared","01":"added","00":"none"}[t["second"]+t["eq_witness"]]
    groups[q["layer"]]+=1
    assert t["family"]==q["family"]
    n=len(q["function"])
    assert int(t["tools"])==n and all(len(x)==n for x in paths[q["id"]])
    ns[n]+=1
    sizes[q["family"]]+=1
 assert groups==dict(shared=36,added=16,none=109)
 assert ns=={2:60,3:66,4:35} and sum(i*j for i,j in ns.items())==458
 assert len(sizes)==62 and max(sizes.values())==95
 rows.sort(key=lambda x:(hashlib.sha256(b"plan-c-002-order|"+x["id"].encode()).hexdigest(),x["id"]))
 return rows,paths
if __name__=="__main__":
 assert sha(R/"TASK.md")=="3cb93a2dfedb7dd4ea736e4728a01b4580acffff4b6920e553735082d993b379"
 assert sha(SRC)=="51c8214a25df4cabfac9dafc93f964ca7dd7118e8b83cc3e0622e7e73de5d4e9"
 assert sha(L/"q3-paths.json")=="93338876b4dd52f4546daf1bb4ad40b9facba260c47fcf67b2b1893bc519c76a"
 assert sha(L/"inputs/q3/tokenizer.json")==sha(M/"tokenizer.json")=="aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4"
 rows,paths=data()
 assert not (R/"protocol.json").exists()
 save(C/"order.json",[q["id"] for q in rows])
 p=dict(id="plan-c-002",authorized_bjt="2026-12-22T20:30:11+08:00",frozen=stamp(),base=BASE,task_sha256=sha(R/"TASK.md"),
 budget=dict(cpu=2,peak_GiB=8,download_GiB=3,disk_GiB=8,hours=12,reserve_minutes=45,stop_scoring="2026-12-23T07:45:11+08:00",gpu=False,paid=False),
 dataset="BFCL v3 Multiple 61fc0608cfd831fcfbbaa676ebdfef0ed963eeda",development_sha256=sha(L/"development.jsonl"),structure_sha256=sha(SRC),paths_sha256=sha(L/"q3-paths.json"),
 order="ascending SHA256(plan-c-002-order| + UTF8 id), ties lexicographic",order_sha256=sha(C/"order.json"),
 population=dict(dev=161,families=62,giant=95,rest=66,other_families=61,layer=[36,16,109],tools=[60,66,35],positions=458),
 model="Qwen/Qwen3-0.6B",revision="c1899de289a04d12100db370d81485cdf75e47ca",weights="f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b",
 files={f.name:sha(f) for f in sorted(M.glob("*.json"))},template_sha256=hashlib.sha256(load(M/"tokenizer_config.json")["chat_template"].encode()).hexdigest(),
 prompt="official tools in native order, generation prompt on, thinking off, fixed call opener and LF, no special tokens, no truncation",
 runtime="CPU FP32 eager eval deterministic inference seed 20261222. Raw logits, T=1, FP64 log-normalization. Exact history KV only.",
 arms=dict(C="whole identity through comma canonical",S="C plus all single splits from 001 in one trie",B="all nonempty ordinary byte segmentations, byte reference + XGrammar 0.2.3 literal union, EOS only at completion"),
 phases=["space:0 all","space:8 all","space:32 all","compact:0 all","compact:8 all"],
 expansion="largest unresolved multi-tool token history, tie by ids. Count cached expansions too. Stop at unresolved <=0.001 or phase limit. No pruning.",
 baselines="C full model log-prob after common token prefix through comma: sum and mean, softmax. Greedy logit tie lowest id, marginal tie native order, B only with strict separation.",
 decomposition="first departure from whole C trie. k via survival and products. R by bytes. name/shell/tail/boundary by entire new token. F=C proportions within R, U uniform, M=name & multi, H=F except true continuation on M",
 bounds="enumerate all tool subsets. L=settled+contained frontier, U=settled+intersecting frontier. max difference from reference. D=TV(B,C)<=exit, E=TV(B,F)<=multi, N=TV(H,F)<=M. Also BU,BS,SC,Bsum,Bmean.",
 gate="space only. T=min(D,E,N) endpointwise, G=mean of family means excluding giant, K=count non-giant families with max T>=0.02. Review if Glo>=0.005 and Klo>=5. Stop if Ghi<0.005 or Khi<5. +/-1e-10 uncertain. Otherwise or incomplete primary, controls or backend failure: unresolved. Boundary changes restrict to short strings.",
 scans=[0.005,0.01,0.02,0.05],quantiles=[0,.25,.5,.75,.9,.95,1],tolerance=1e-10,
 checks="S exact vs all intervals and full settlement, two C/S calculators, mass, XGrammar, first three KV and decisive ties <=1e-4 no-KV recheck probability <=1e-4 and same winners",
 failures="atomic checkpoints under matching locks only; keep failed rows, missing is not zero, no substitution or selection",
 publication="redacted source and numerics only, unlinkable groups for rare or continuous values. No original prompts, inputs, tokens, logits, restricted items, labels or sealed access")
 save(R/"protocol.json",p)
 print(p["frozen"],sha(R/"protocol.json"),"cache verified",len(rows))

