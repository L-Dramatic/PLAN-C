"""Independent weighted verification. Input can be local pairs or released joint counts."""
import csv
import json
import sys
from pathlib import Path


def calculate(rows):
    def n(**conditions):
        return sum(int(row.get("count",1)) for row in rows
                   if all(str(row[k])==str(value) for k,value in conditions.items()))
    out=dict(N=n(),G=n(B_S=1)-n(A_S=1),R=n(B_S=1,A_S=0),H=n(A_S=1,B_S=0),
             E_B=n(E=1,B_S=1),E_P=n(E=1,P_S=1),R_P=n(P_S=1,A_S=0),H_P=n(P_S=0,A_S=1),
             unchanged=n(rename=0),renamed_fail=n(rename=1,P_S=0),renamed_success=n(rename=1,P_S=1),
             unchanged_error=n(rename=0,A_S=0))
    for key in "A_S B_S A_V B_V A_T B_T F_B F_S P_S P_T P_V P_try rename E D".split():
        out[key]=n(**{key:1})
    for suffix in "SVT":
        for i in range(4):
            out[suffix+format(i,"02b")]=n(**{"A_"+suffix:i//2,"B_"+suffix:i%2})
    for prefix,where in [("",dict(A_S=0)),("sub_",dict(A_S=0,A_parsed=1,A_V=0,A_T=0))]:
        out[prefix+"errors"]=n(**where)
        out[prefix+"both"]=n(**where,B_S=1,P_S=1)
        out[prefix+"B_only"]=n(**where,B_S=1)-out[prefix+"both"]
        out[prefix+"P_only"]=n(**where,P_S=1)-out[prefix+"both"]
        out[prefix+"neither"]=n(**where)-out[prefix+"both"]-out[prefix+"B_only"]-out[prefix+"P_only"]
    for field in ("PB_eq","PB_order","PB_raw","PB_norm"):
        for tail,val in [("",1),("_na","NA")]:
            out["both_"+field+tail]=n(A_S=0,B_S=1,P_S=1,**{field:val})
    return out


def cross(pairs,summary):
    with open(pairs,encoding="utf8") as f:
        data=list(csv.DictReader(f))
    with open(summary,encoding="utf8") as f:
        expected=list(csv.DictReader(f))
    checks=[]
    for item in expected:
        group={k:item[k] for k in ["batch","split","stratum"]}
        pool=[x for x in data if x["batch"]==item["batch"] and x["split"]==item["split"]]
        valid=[x for x in pool if x["A_V"]=="1"]
        sub={"valid":valid,"invalid":[x for x in pool if x["A_V"]=="0"],"all":pool}[item["stratum"]]
        c=calculate(sub)
        gv=calculate(valid)["G"]
        c["G_valid"]=gv
        c["G_invalid"]=calculate(pool)["G"]-gv
        c["contribution"]=c["G"]/calculate(pool)["N"]
        for key in ("A_S","B_S","A_T","B_T","P_V","P_T","P_S","F_S","F_B"):
            c[key+"_rate"]=c[key]/c["N"] if c["N"] else None
        for key,a,b in [("net_rate","G","N"),("E_rate","E_B","E")]:
            c[key]=c[a]/c[b] if c[b] else None
        for prefix in ("","sub_"):
            both=c[prefix+"both"]
            for key,total in [("coverage",both+c[prefix+"B_only"]),("joint_share",c[prefix+"errors"])]:
                c[prefix+key]=both/total if total else None
        c["F_minus_B"]=c["F_S"]-c["B_S"]
        c["extra_generations"]=c["N"]-c["A_V"]
        assert set(item)==set(group)|set(c)
        if item["stratum"]=="all":
            assert c["F_minus_B"]==-gv
        for k,val in c.items():
            ref=None if item[k]=="NA" else float(item[k])
            checks.append(dict(**group,metric=k,expected=ref,observed=val,
                               delta=val-ref if val is not None and ref is not None else None,ok=ref==val))
    return checks


if __name__=="__main__":
    folder=Path(sys.argv[1])
    tests=cross(folder/"pair_counts.csv",folder/"summary.csv")
    print(len(tests),"comparisons,",sum(not x["ok"] for x in tests),"discrepancies")
    if not all(x["ok"] for x in tests):
        raise SystemExit(1)
