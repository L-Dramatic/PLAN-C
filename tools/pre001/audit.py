"""Single offline execution on verified files. Writes to a new private folder only."""
import csv
import json
import hashlib
import time
import sys
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime
from importlib import metadata

HERE=Path(__file__).resolve().parent
L=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(HERE),str(L/"deps")]
import aggregate as ag
from pairs import ARMS, join, repeats, select, evaluate
from score import Rules, same
from cross import cross

START=time.monotonic()
OUT=L/sys.argv[2]
assert OUT.parent==L and __debug__
OUT.mkdir()
PROTOCOL=json.loads(Path(sys.argv[3]).read_bytes())
INPUT=L/"inputs"
checks=[]


def save(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding="utf8")


def write(name,rows):
    with (OUT/name).open("x",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow({k:("NA" if v is None else v) for k,v in row.items()})


def test(group,metric,expected,observed):
    number=lambda x:type(x) in (int,float)
    checks.append(dict(group=group,metric=metric,expected=expected,observed=observed,
                       delta=observed-expected if number(expected) and number(observed) else None,
                       ok=expected==observed))


def compare(group,source,expected,actual):
    for k,v in actual.items():
        test(group,source+"."+k,expected.get(k,"missing"),v)


def private_review(row,a,b,scored,decision):
    # Review original strings, incl. stop metadata and all failed components.
    result=dict(key=decision[0],selection=decision[1:],diagnostics=scored,flags=row)
    result["archive"]=[{k:r[k] for k in ["query","truth","prediction","raw","generated_tokens",
                                           "stopped_by_eos","truncated","strict_success"]} for r in (a,b)]
    return result


def main():
    for p,digest in PROTOCOL["code"].items():
        assert hashlib.sha256((HERE/p).read_bytes()).hexdigest()==digest,p
    installed={dist.name.lower().replace("_","-"):dist.version for dist in metadata.distributions(path=[str(L/"deps")])}
    assert installed==PROTOCOL["dependencies"],installed
    for fn,spec in PROTOCOL["files"].items():
        raw=(INPUT/fn).read_bytes()
        assert len(raw)==spec[0] and hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==spec[1],fn
    rules=Rules(json.loads((INPUT/"data/schema.json").read_bytes()))
    assert len(rules.db)==7
    allpairs=[]
    issue={}
    for batch,pred in PROTOCOL["predictions"].items():
        with (INPUT/pred).open("rb") as f:
            pairs,problems,excluded=join(batch,f)
        issue[batch]=dict(problems=problems,excluded=excluded)
        allpairs.extend(pairs)
    save("integrity.json",issue)
    assert not any(x["problems"] for x in issue.values()),"pairing conflict"
    save("duplicates.json",repeats(allpairs))
    choice=OUT/"decisions.jsonl"
    select(allpairs,rules,choice)
    chosen=[json.loads(line) for line in choice.read_bytes().splitlines()]
    save("decision_lock.json",dict(count=len(chosen),sha256=hashlib.sha256(choice.read_bytes()).hexdigest(),
                                    time=datetime.now().astimezone().isoformat()))
    mismatches=[]
    bygroup=defaultdict(list)
    details=[]
    bytool=defaultdict(list)
    flags=defaultdict(list)
    for (key,a,b),dec in zip(allpairs,chosen,strict=True):
        batch,split,index=key
        group=batch+"_"+split
        row,scored=evaluate(key,a,b,dec,rules,mismatches)
        bygroup[group].append(row)
        bytool[group,row["tool"]].append(row)
        for letter,data,score in zip("AB",[a,b],scored):
            flags[group,letter].append((data,dict(score[0],truncated=row[letter+"_truncated"])))
        if (row["A_S"]!=row["B_S"] or row["P_S"]!=row["A_S"] or row["D"]
                or row["rename"] or row["anomaly"]):
            details.append(private_review(row,a,b,scored,dec))
    save("review.json",details)
    save("mismatches.json",mismatches)
    rows=[r for rr in bygroup.values() for r in rr]
    assert len(rows)==840
    write("pairs.csv",rows)
    write("tool.csv",[dict(group=g,tool=t,**ag.counts(rr)) for (g,t),rr in bytool.items()])
    table=[]
    triples=[]
    for group,rs in bygroup.items():
        batch,split=group.split("_")
        m=json.loads((INPUT/PROTOCOL["metrics"][batch]).read_bytes())
        c=ag.counts(rs)
        valid=[r for r in rs if r["A_V"]]
        invalid=[r for r in rs if not r["A_V"]]
        gv,gi=[ag.counts(section)["G"] for section in [valid,invalid]]
        for stratum,section in [("all",rs),("valid",valid),("invalid",invalid)]:
            t=ag.counts(section)
            table.append(dict(batch=batch,split=split,stratum=stratum,**t,G_valid=gv,G_invalid=gi,
                              contribution=t["G"]/len(rs),F_minus_B=t["F_S"]-t["B_S"],extra_generations=t["F_B"]))
        for k,expected in PROTOCOL["known"][group].items():
            test(group,"prior."+k,expected,c[k])
        for k,v in {
            "S_implies_V":all(not r[z+"_S"] or r[z+"_V"] for r in rs for z in "ABFP"),
            "B_valid":not any(not r["B_V"] for r in rs),
            "unchanged":all(r["D"] or (r["AB_eq"] and r["A_V"]==r["B_V"] and r["A_S"]==r["B_S"]) for r in rs),
            "invalid_changed":all(r["D"] for r in invalid),
            "A_valid_P_fixed":all(not r["rename"] and r["A_S"]==r["P_S"] for r in valid),
            "F_choice":all(r["F_B"]==1-r["A_V"] and r["F_S"]==(r["B_S"] if r["F_B"] else r["A_S"]) for r in rs),
            "same_key_and_truth":not issue[batch]["problems"],
        }.items():
            test(group,k,True,v)
        test(group,"row_mismatches",0,sum(key[0]==batch and key[1]==split for key,*_ in mismatches))
        test(group,"decomposition",c["B_S"]-c["A_S"],gv+gi)
        test(group,"F_identity",-gv,c["F_S"]-c["B_S"])
        test(group,"H_P",0,c["H_P"])
        test(group,"E_P",0,c["E_P"])
        test(group,"P_bound",True,c["both"]<=c["R"]-c["E_B"]-ag.counts(valid)["R"])
        test(group,"valid_changed",2 if group=="old_ood" else 0,ag.counts(valid)["D"])
        test(group,"G_valid_bounds",True,gv in ((-1,0) if group=="old_ood" else (0,)))
        test(group,"F_bounds",True,c["F_S"] in ((171,172) if group=="old_ood" else (c["B_S"],)))
        if split=="id":
            test(group,"negative",0,c["D"]+c["H"]+c["R"])
        for letter,arm in zip("AB",ARMS[batch]):
            archive,independent=zip(*flags[group,letter])
            target=m["summaries"][split][arm]
            for j,values in enumerate((archive,independent)):
                data=ag.arm_summary(values)
                compare(group,letter+(".archive" if j==0 else ".independent"),target,data)
                if j==0:
                    recorded=data
                else:
                    for k in data:
                        triples.append(dict(group=group,arm=letter,metric=k,author=target.get(k),
                                            archive=recorded[k],independent=data[k]))
        target=m["paired_statistics"].get("A_to_B",m["paired_statistics"])[split]
        archive_rows=[]
        for (x,_),(y,_) in zip(flags[group,"A"],flags[group,"B"],strict=True):
            archive_rows.append(dict(A_S=x["strict_success"],B_S=y["strict_success"],
                A_V=x["schema_valid"],B_V=y["schema_valid"],D=x["raw"].strip()!=y["raw"].strip(),
                E=x["parse_failed"] or (x["tool_name_correct"] and x["schema_invalid"])))
        cs=Counter()
        for z in archive_rows:
            cs["N"]+=1
            for k in ["A_S","E","D"]:
                cs[k]+=z[k]
            cs["E_B"]+=z["E"] and z["B_S"]
            cs["R"]+=z["B_S"] and not z["A_S"]
            cs["H"]+=z["A_S"] and not z["B_S"]
            cs["V01"]+=z["B_V"] and not z["A_V"]
            cs["V10"]+=z["A_V"] and not z["B_V"]
        ref,meas=ag.paired_stats(cs),ag.paired_stats(c)
        compare(group,"paired.archive",target,ref)
        compare(group,"paired.independent",target,meas)
        for k in meas:
            triples.append(dict(group=group,arm="AB",metric=k,author=target.get(k),archive=ref[k],independent=meas[k]))
    write("summary.csv",table)
    save("three_layers.json",triples)
    save("primary.json",checks)
    independent=cross(OUT/"pairs.csv",OUT/"summary.csv")
    save("checks.json",dict(primary=checks,cross=independent))
    print("pairs",len(rows),"mismatch",len(mismatches),"primary",len(checks),"cross",len(independent))
    print("elapsed",time.monotonic()-START,"cpu",time.process_time())
    assert not mismatches and all(x["ok"] for x in checks+independent),"inspect saved evidence"


if __name__=="__main__":
    main()
