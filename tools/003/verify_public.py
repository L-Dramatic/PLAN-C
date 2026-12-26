"""Standalone recalculation from aggregate sufficient statistics. No private imports."""
import csv,hashlib,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/"reports/003"
def verify(flag):
    if not flag:raise ValueError("inconsistent evidence")
def near(a,b):verify(abs(a-b)<=1e-10)
def rows(name):
    with (DATA/(name+".csv")).open(encoding="utf8") as f:return list(csv.DictReader(f))
def run():
    if (DATA/"FILES.csv").is_file():
        for row in rows("FILES"):
            p=(ROOT/row["path"]).resolve()
            verify(p.is_relative_to(ROOT))
            raw=p.read_bytes().replace(b"\r\n",b"\n")
            verify(len(raw)==int(row["bytes"]) and hashlib.sha256(raw).hexdigest()==row["sha256"])
    c=json.loads((DATA/"checks.json").read_bytes())
    frozen=json.loads((DATA/"lock.json").read_bytes())
    verify(frozen["round"]=="003" and frozen["prior_decision"]=="stop")
    verify(c["archive_hashes"]==805 and c["active_checkpoints"]==c["parents"]==c["paths_consistent"]==322)
    verify(c["max_error"]<=1e-10 and c["max_conservation"]<=1e-10 and c["forwards"]==0)
    verify(c["common_candidates"]==c["position_groups"]==1 and c["shell_first"]==161)
    verify(c["m_max"]==4 and c["independent_comparisons"]==644)
    summaries=rows("summary");coverage=rows("coverage");values=rows("metrics")
    verify((len(summaries),len(coverage),len(values))==(4,8,60))
    result={}
    for rule in ("J1","J2"):
        for scope,n,nf,changed in [("all",161,62,7),("rest",66,61,3)]:
            def get(table,layout=None):
                selected=[r for r in table if r["strategy"]==rule and r["group"]==scope and
                          (layout is None or r["layout"]==layout)]
                verify(all(int(r["n"])==n and int(r["families"])==nf for r in selected))
                return selected
            row,=get(summaries)
            s={k:int(x) for k,x in row.items() if k not in ("strategy","group")}
            verify(min(s.values())>=0)
            restore=changed-s["third"]-s["original_B"]-s["changed_unknown"]
            new=n-changed-s["maintained"]-s["same_unknown"]
            verify(restore==s["restored"] and new==s["new"])
            verify(s["original_changed"]==changed and s["original_same"]==n-changed)
            verify(s["cross_known"]+s["cross_unknown"]==n)
            metrics={}
            report={}
            for fmt in ("space","compact","cross"):
                stats=get(values,fmt)
                verify(len(stats)==len(set(r["metric"] for r in stats))==5)
                for m in stats:
                    a=float(m["total"])/n
                    b=float(m["family_sum"])/nf
                    near(a,float(m["mean"]));near(b,float(m["family_mean"]))
                    verify(min(a,b)>=0 and max(a,b)<=1+1e-10)
                    metrics[fmt,m["metric"]]=[a,b]
                if fmt=="cross":continue
                cov,=get(coverage,fmt)
                v={k:int(x) for k,x in cov.items() if k not in ("strategy","group","layout")}
                verify(min(v.values())>=0 and v["direct"]+v["certificate_only"]+v["unknown"]==n)
                verify(v["matches_C"]+v["differs_C"]+v["unknown"]==n)
                verify(v["changed_local_winner"]<=v["hit_questions"]<=v["trigger"]<=n)
                verify(v["diverted"]<=v["visited"]<=v["locations"]<=v["removed"])
                if rule=="J1":verify(v["removed"]==v["trigger"])
                peak,=[float(r["maximum"]) for r in stats if r["metric"]=="r"]
                verify(peak>=max(metrics[fmt,"r"])-1e-10)
                for j in [0,1]:
                    lo,hi=metrics[fmt,"tv_lo"][j],metrics[fmt,"tv_hi"][j]
                    verify(lo<=hi+1e-10 and hi<=metrics[fmt,"r"][j]+1e-10)
                    verify(metrics[fmt,"r"][j]<=metrics[fmt,"r_B"][j]+1e-10)
                # Uniform certificate uses only published maximum and maximum leaf count.
                uniform=peak+1e-10<2.**(-c["m_max"])
                if uniform:
                    verify(v["matches_C"]==v["count_cert"]==v["leaf_cert"]==n)
                verify(v["direct"]==n and v["unknown"]==0)
                report[fmt]=dict(max_r=peak,means=metrics[fmt,"r"],certified_all=uniform,direct=v["direct"])
            if all(r["certified_all"] for r in report.values()):
                verify(restore==changed and new==s["cross_lo"]==s["cross_hi"]==s["cross_changed"]==s["cross_unknown"]==0)
            bands=[]
            for j in [0,1]:
                ref=metrics["cross","C_tv"][j]
                extra=metrics["space","r"][j]+metrics["compact","r"][j]
                lo=ref-extra+metrics["cross","lower_clip"][j]
                hi=ref+extra-metrics["cross","upper_clip"][j]
                near(lo,metrics["cross","tv_lo"][j]);near(hi,metrics["cross","tv_hi"][j])
                verify(-1e-10<=lo<=hi+1e-10 and hi<=1+1e-10)
                bands.append([lo,hi])
            result[rule+"_"+scope]=dict(restored=restore,new=new,unknown=s["cross_unknown"],cross=s["cross_changed"],
                                         layouts=report,cross_tv=bands)
            if rule=="J2" and scope=="all":
                verify(c["chains"]==c["formula_comparisons"]==n and c["formula_max_error"]<=1e-10)
                near(report["compact"]["max_r"],c["predicted_max"])
                near(report["compact"]["means"][0],c["predicted_mean"])
                near(metrics["space","r_B"][0],c["space_rB_mean"])
                ceiling=metrics["cross","C_tv"][0]+c["space_rB_mean"]+c["predicted_mean"]
                near(c["conditional_cross_ceiling"],ceiling)
                tests=[x+1e-10<t for x,t in zip([c["predicted_max"],c["predicted_mean"],ceiling],
                                                  [.0402,.000250,.001312])]
                verify(tests==c["conditional_thresholds"] and all(tests))
                result["prediction"]=dict(chain_count=n,conditional_upper=ceiling,passed=tests)
    return result
if __name__=="__main__":print(json.dumps(run(),indent=1))
