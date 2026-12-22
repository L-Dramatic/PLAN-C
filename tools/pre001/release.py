"""Generate an anonymous frequency table and independently verify it before publication."""
import json
import csv
import sys
import hashlib
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cross import cross

run,out=map(Path,sys.argv[1:])
def read(name):
    with (run/name).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def write(name,fields,rows):
    with (out/name).open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fields,lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def save(name,value):
    (out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")


def load(name):
    return json.loads((run/name).read_bytes())


keys="batch split A_parsed A_V B_V A_T B_T A_S B_S D E F_B F_S P_try rename P_V P_T P_S PB_eq PB_order PB_raw PB_norm".split()
bins=Counter()
for x in read("pairs.csv"):
    # Object comparisons are needed only for joint rescues. Mask them elsewhere.
    if not (x["A_S"]=="0" and x["B_S"]==x["P_S"]=="1"):
        for field in keys[-4:]:
            x[field]="NA"
    assert x["batch"] in ("old","fresh") and x["split"] in ("id","ood")
    assert all(x[k] in {"0","1","NA"} for k in keys[2:])
    bins[tuple(x[k] for k in keys)]+=1
write("pair_counts.csv",keys+["count"],[dict(zip(keys,k),count=n) for k,n in sorted(bins.items())])
summary=read("summary.csv")
assert len(summary)==12
for x in summary:
    assert x["stratum"] in ("all","valid","invalid")
    for k,v in x.items():
        if k not in ("batch","split","stratum") and v!="NA":
            float(v)
write("summary.csv",list(summary[0]),summary)
results=load("checks.json")
public=cross(out/"pair_counts.csv",out/"summary.csv")
assert public==results["cross"] and all(item["ok"] for item in results["primary"]+public)
integrity=load("integrity.json")
assert all(not v["problems"] for v in integrity.values())
duplicates=load("duplicates.json")
results.update(public_cross_identical=True,synthetic_tests=12,anonymous_bins=len(bins),
               row_mismatch_count=len(load("mismatches.json")),reviewed=len(load("reviewed.json")),
               integrity={x["batch"]+"_"+x["split"]:dict(
                  matched=int(x["N"]),excluded=integrity[x["batch"]]["excluded"].get(x["split"],0),
                  missing=0,duplicate=0,out_of_range=0,mismatched=0,unknown_arm=0,unreadable=0,
                  missing_fields=0) for x in summary if x["stratum"]=="all"},
               repeat_pairs={k:{g:v["pairs"].get(g,0) for g in ["old","fresh","cross"]} for k,v in duplicates.items()})
save("checks.json",results)
save("three_layers.json",[{k:item[k] for k in ("group","arm","metric","author","archive","independent")}
                          for item in load("three_layers.json")])
print("weight",sum(bins.values()),"bins",len(bins),"public comparisons",len(public))
