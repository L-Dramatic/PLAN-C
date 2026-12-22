"""Primary aggregation on verified per-pair flags. No pooling across splits."""
from collections import Counter
from math import comb


def ratio(n,d):
    return n/d if d else None


def counts(rows):
    n=len(rows)
    res={"N":n}
    for col in "A_S B_S A_V B_V A_T B_T F_S F_B P_S P_V P_T P_try rename D E".split():
        res[col]=sum(x[col] for x in rows)
    for flag in ("S","V","T"):
        table=Counter((r["A_"+flag],r["B_"+flag]) for r in rows)
        for i in (0,1):
            for j in (0,1):
                res[flag+str(i)+str(j)]=table[i,j]
    aerr=[x for x in rows if not x["A_S"]]
    subset=[x for x in aerr if not x["A_V"] and x["A_parsed"] and not x["A_T"]]
    for prefix,pool in [("",aerr),("sub_",subset)]:
        res[prefix+"errors"]=len(pool)
        for col,pattern in zip(("both","B_only","P_only","neither"),((1,1),(1,0),(0,1),(0,0))):
            res[prefix+col]=sum((x["B_S"],x["P_S"])==pattern for x in pool)
        res[prefix+"coverage"]=ratio(res[prefix+"both"],res[prefix+"both"]+res[prefix+"B_only"])
        res[prefix+"joint_share"]=ratio(res[prefix+"both"],len(pool))
    for col,fn in {
        "R_P":lambda x:not x["A_S"] and x["P_S"],
        "H_P":lambda x:x["A_S"] and not x["P_S"],
        "E_B":lambda x:x["E"] and x["B_S"],
        "E_P":lambda x:x["E"] and x["P_S"],
        "renamed_success":lambda x:x["rename"] and x["P_S"],
        "renamed_fail":lambda x:x["rename"] and not x["P_S"],
        "unchanged":lambda x:not x["rename"],
        "unchanged_error":lambda x:not x["rename"] and not x["A_S"],
    }.items():
        res[col]=sum(bool(fn(x)) for x in rows)
    for field in ["PB_eq","PB_order","PB_raw","PB_norm"]:
        jointly=[x for x in aerr if x["B_S"] and x["P_S"]]
        res["both_"+field]=sum(x[field]==1 for x in jointly)
        res["both_"+field+"_na"]=sum(x[field]=="NA" for x in jointly)
    res.update(R=res["S01"],H=res["S10"],G=res["S01"]-res["S10"])
    for name in "A_S B_S A_T B_T P_V P_T P_S F_S F_B".split():
        res[name+"_rate"]=ratio(res[name],n)
    res["net_rate"]=ratio(res["G"],n)
    res["E_rate"]=ratio(res["E_B"],res["E"])
    return res


def arm_summary(values):
    n=len(values)
    total=lambda k:sum(v[k] for v in values)
    correct=total("tool_name_correct")
    summary={"n":n,"correct_tool_rows":correct,"unknown_argument_key_rows":total("unknown_argument_key")}
    for col in ("raw_json_only parses schema_valid tool_name_correct required_args_correct optional_args_correct "
                "no_unstated_extra_argument strict_success strict_success_exact strict_success_lenient").split():
        summary[col]=round(total(col)/n,4)
    for key,field in [("optional_hallucination","allowed_optional_hallucination"),("unstated_extra_argument","unstated_extra_argument")]:
        summary[key+"_rate_correct_tool"]=round(total(field)/correct,4) if correct else None
    summary["root_outcomes"]=dict(Counter(v["root_outcome"] for v in values))
    summary["primary_failure_categories"]=dict(Counter(v["primary_failure_category"] for v in values if v["primary_failure_category"]))
    summary["truncated_rows"]=total("truncated")
    return summary


def paired_stats(c):
    def mcnemar(a,b):
        return round(min(1.,2*sum(comb(a+b,i) for i in range(min(a,b)+1))/2**(a+b)),6)
    def rate(x,y):
        return round(x/y,4) if y else None
    n=c["N"]
    r,h=c["R"],c["H"]
    pos,neg=c["V01"],c["V10"]
    return dict(strict_delta=rate(r-h,n),a_fail_b_success=r,a_success_b_fail=h,mcnemar_exact_p=mcnemar(r,h),
                schema_valid_delta=rate(pos-neg,n),schema_a_fail_b_success=pos,schema_a_success_b_fail=neg,
                schema_mcnemar_exact_p=mcnemar(pos,neg),a_failure_recovery_rate=rate(r,n-c["A_S"]),
                structure_eligible_failures=c["E"],structure_eligible_recovered=c["E_B"],
                structure_eligible_recovery_rate=rate(c["E_B"],c["E"]),a_success_regression_rate=rate(h,c["A_S"]),
                output_changed_rows=c["D"],output_changed_rate=rate(c["D"],n))
