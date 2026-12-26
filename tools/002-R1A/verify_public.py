"""Independent public arithmetic. Needs only the aggregate tables and standard library."""
import json,csv,math,hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
DEFAULT=ROOT/"reports/002-R1A"
def ok(cond):
    if not cond:raise ValueError("aggregate mismatch")
def close(x,y):ok(abs(float(x)-float(y))<=1e-10)
def read(d,n):
    with (d/(n+".csv")).open(encoding="utf8") as f:return list(csv.DictReader(f))
def audit(d=DEFAULT):
    if (d/"FILES.csv").is_file():
        for r in read(d,"FILES"):
            path=(ROOT/r["path"]).resolve()
            ok(path.is_relative_to(ROOT))
            b=path.read_bytes().replace(b"\r\n",b"\n")
            ok(len(b)==int(r["bytes"]) and hashlib.sha256(b).hexdigest()==r["sha256"])
    lock=json.loads((d/"lock.json").read_bytes())
    checks=json.loads((d/"checks.json").read_bytes())
    ok(lock["source"]=="1f10d539a2a264fd4acada670922b897e1de4714" and lock["primary"]==["space:8","compact:8"])
    ok(checks["records"]==checks["distinct_envelopes"]==checks["independent"]["verified"]==805)
    ok(checks["original"][-1]=="stop" and checks["space_identical"]==checks["triangles"]==161)
    ok(checks["min_triangle_slack"]>=-1e-10 and checks["independent"]["maximum_absolute_error"]<=1e-10)
    ok(checks["order_mismatches"]==checks["new_forwards"]==0 and checks["phase_consistency"]==checks["S_identical"]==322)
    out={}
    tables={name:read(d,name) for name in ("summary","relations","tv","exit_mass","first_difference","marginal")}
    ok([len(v) for v in tables.values()]==[2,10,14,48,2,2])
    for label,n,ng,stable,changed,large in [("all",161,62,154,7,33),("rest",66,61,63,3,8)]:
        def subset(k):
            results=[r for r in tables[k] if r["group"]==label]
            for r in results:ok(int(r["planned"])==int(r["valid"])==n and int(r["families"])==ng)
            return results
        rel=subset("relations")
        counts={r["relation"]:int(r["count"]) for r in rel}
        ok(set(counts)==set("abcde") and min(counts.values())>=0)
        for r in rel:close(int(r["count"])/n,r["rate"])
        a,b,c,diff,e=[counts[k] for k in "abcde"]
        ok(a+b==stable and c+diff+e==changed and stable+changed==n)
        summary,=subset("summary")
        cross=(b+diff+e,b+c+e)
        ok([int(summary[k]) for k in ["space_C_vs_space_B","space_C_vs_compact_C","space_B_vs_compact_B","compact_C_vs_compact_B"]]==[0,*cross,changed])
        intersection=int(summary["D_and_switch"])
        ok(int(summary["D_above"])==large and max(0,large+changed-n)<=intersection<=min(changed,large))
        def metrics(table):
            values={}
            for r in table:
                k=r["metric"]
                ok(k not in values)
                v=float(r["total"])/n
                balanced=float(r["sum_family_means"])/ng
                close(v,r["mean"]);close(balanced,r["family_mean"])
                ok(0<=v<=1+1e-10 and 0<=balanced<=1+1e-10)
                values[k]=(v,balanced)
            return values
        tv=metrics(subset("tv"))
        for j in (0,1):
            for name in ("space","compact","B"):ok(tv[name+"_lo"][j]<=tv[name+"_hi"][j]+1e-10)
            ok(tv["compact_lo"][j]<=tv["space_hi"][j]+tv["C_tv"][j]+tv["B_hi"][j]+1e-10)
        outside={}
        for fmt in ("space","compact"):
            rows=[r for r in subset("exit_mass") if r["layout"]==fmt]
            z=metrics(rows)
            for j in (0,1):
                many=sum(z[k+"_multi"][j] for k in ("shell","boundary","name","tail"))
                one=sum(z[k+"_single"][j] for k in ("shell","boundary","name","tail"))
                close(many,z["multi"][j]);close(many+one,z["epsilon"][j])
                close(z["M"][j],z["name_multi"][j]);close(many-z["M"][j],z["outside"][j])
            low,=[float(r["minimum"]) for r in rows if r["metric"]=="outside"]
            ok(0<=low<=z["outside"][0]+1e-10)
            outside[fmt]=dict(minimum=low,mean=z["outside"][0])
        out[label]=dict(valid=n,families=ng,classes=counts,space_C_vs_compact_C=cross[0],space_B_vs_compact_B=cross[1],
              compact_C_vs_compact_B=changed,D_above=large,D_and_switch=intersection,multi_minus_M=outside,
              tv_means_by_question_then_family=tv)
    dep={r["event"]:r for r in tables["first_difference"]}
    for k,n in [("switch",7),("reroute",154)]:
        r=dep[k]
        ok(all(int(r[q])==n for q in ["n","illegal_under_C","multiple_after","shell","b_unique_later","c_unique_later"]))
        ok(all(int(r[q])==0 for q in ["name","tail","boundary","b_unique_before","b_unique_at","c_unique_before","c_unique_at"]))
    margins={r["greedy"]:r for r in tables["marginal"]}
    for k,n in [("switch",7),("no_switch",154)]:
        r=margins[k]
        ok(sum(int(r[x]) for x in ("changed","unchanged","uncertified"))==int(r["n"])==n)
    unknown=sum(int(r["uncertified"]) for r in margins.values())
    ok(161-unknown==checks["compact_certified"]==160 and checks["remaining_above"]==9)
    out["compact"]=dict(certified=161-unknown,unknown=unknown,greedy_and_marginal=int(margins["switch"]["changed"]),
                        marginal_changed=sum(int(r["changed"]) for r in margins.values()),first_shell_switch=int(dep["switch"]["shell"]))
    return out
if __name__=="__main__":print(json.dumps(audit(),indent=1))
