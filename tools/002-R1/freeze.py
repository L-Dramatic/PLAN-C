from pathlib import Path
import hashlib,json,csv,datetime,collections
L=Path("inputs")
R=Path("evidence")
C=Path("cache")
M=Path("model")
SRC=L/"structure.csv"
BASE="c6375686b0bcdcc47f220c1ba7c644d1703a9bbc"
def sha(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def load(p):return json.loads(p.read_bytes())
def stamp():return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(timespec="seconds")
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
