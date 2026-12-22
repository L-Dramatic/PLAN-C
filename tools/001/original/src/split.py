"""Only this process may access the reference file and unsplit input."""
import json, unicodedata, hashlib, csv
from collections import defaultdict, Counter
from pathlib import Path
L=Path("local/private")
R=Path("reports/001")
proto=json.loads((R/"protocol.json").read_bytes())
assert (R/"protocol.json").read_bytes()==(L/"locks/design.json").read_bytes()
data=L/"inputs/bfcl"
def reference_index():
    ids=set()
    with (data/"possible_answer/BFCL_v3_multiple.json").open("rb") as file:
        for line in file:
            item=json.loads(line)
            assert type(item['ground_truth']) is list
            identifier=item['id']
            assert isinstance(identifier,str) and identifier not in ids
            ids.add(identifier)
    return ids

def normal(x,mode):
    if isinstance(x,dict):return tuple((k,normal(x[k],mode)) for k in sorted(x))
    if isinstance(x,list):return tuple(normal(y,mode) for y in x)
    if isinstance(x,str) and mode:
        s=x if mode==1 else unicodedata.normalize("NFKC",x).casefold()
        return " ".join(s.split())
    return x

def components(rows,mode):
    edges=defaultdict(set)
    for q in rows:
        for t in q["function"]:
            assert isinstance(t["name"],str) and t["name"]
            edges[("tool",t["name"])].add(q["id"])
        edges[("question",normal(q["question"],mode))].add(q["id"])
    adjacent=defaultdict(set)
    for members in edges.values():
        for i in members:adjacent[i].update(members)
    missing=set(adjacent)
    parts=[]
    while missing:
        work=[min(missing)]
        part=set()
        while work:
            i=work.pop()
            if i not in part:
                part.add(i);work.extend(adjacent[i]-part)
        missing-=part
        parts.append(sorted(part))
    return parts

def main():
    ids=reference_index()
    rows=[json.loads(s) for s in (data/"BFCL_v3_multiple.json").read_bytes().splitlines()]
    assert len(rows)==len(ids)==len(set(q["id"] for q in rows))
    assert ids=={q['id'] for q in rows}
    assert all(isinstance(q["function"],list) and isinstance(q["question"],list) for q in rows)
    parts=components(rows,2)
    checks={"reference_ids":len(ids),"question_ids":len(rows),"equal_ids":True,"normalization_matches_exact":components(rows,0)==parts,
            "normalization_matches_space":components(rows,1)==parts,"size_hist_all":dict(Counter(len(q["function"]) for q in rows))}
    # Rebuild components independently by all unordered pairs, not the inverted index.
    ds={q['id']:{q['id']} for q in rows}
    for i,q in enumerate(rows):
        names=set(x['name'] for x in q['function'])
        for u in rows[:i]:
            if names.intersection(y['name'] for y in u['function']) or normal(q['question'],2)==normal(u['question'],2):
                union=ds[q["id"]]|ds[u["id"]]
                for v in union:ds[v]=union
    assert sorted(set(tuple(sorted(x)) for x in ds.values()))==list(map(tuple,parts))
    audit=[]
    dev={}
    for k,members in enumerate(parts):
        digest=hashlib.sha256(bytes.fromhex(proto['group']['salt_hex'])+'\n'.join(members).encode()).digest()
        bucket=int.from_bytes(digest[:8],'big')%100
        assert bucket==int(hashlib.sha256(bytes.fromhex('706c616e642d422d3030317c')+b'\n'.join(x.encode() for x in members)).hexdigest()[:16],16)%100
        code=f"F{k+1:03d}"
        arm="dev" if bucket<60 else "sealed"
        audit.append(dict(family=code,size=len(members),bucket=bucket,split=arm))
        if arm=="dev":dev.update(dict.fromkeys(members,code))
    with (L/'components.json').open('x') as f:json.dump(parts,f)
    with (R/'families.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,list(audit[0]));w.writeheader();w.writerows(audit)
    with (L/"development.jsonl").open("x",encoding="utf8") as out:
        for q in rows:
            if q["id"] in dev:
                print(json.dumps(dict(family=dev[q["id"]],**{k:q[k] for k in ("id","question","function")}),ensure_ascii=False),file=out)
    checks.update(dev=len(dev),sealed=len(rows)-len(dev),components=len(parts),dev_families=len(set(dev.values())),largest=max(map(len,parts)),all_pairs_agree=True)
    (R/"split.json").write_text(json.dumps(checks,indent=2),encoding="utf8")
    print(checks)

if __name__=="__main__":main()
