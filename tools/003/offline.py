"""Two-pass replay. Run only in a private folder with the verified inputs."""
import sys,time,math,platform
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import initialize,restore,iterate,save,check
from rules import calculate,pair_interval,change_bounds,close,need,EPS

def run(root,returned,*args):
    start=time.perf_counter()
    state=initialize(root,returned,*args)
    common,predictions,stats=restore(state,returned)
    all_pass=all(p is not None for p in predictions)
    if all_pass:
        predicted=[p["prediction"] for p in predictions]
        stats.update(predicted_max=max(predicted),predicted_mean=math.fsum(predicted)/161,
                     survival_min=min(p["survival"] for p in predictions))
    save(Path("premises.json"),stats)
    save(Path("ratios.json"),predictions)
    results=[];errors=[];conditional=[];space_caps=[];mmax=0
    for index,(family,rest,pair) in enumerate(iterate(state,returned)):
        left,right=pair["space"][3],pair["compact"][3]
        x=left["choices"]["C"]["tool"]
        y=right["choices"]["B"]["tool"]
        need(x==right["choices"]["C"]["tool"])
        ctv=math.fsum(abs(a-b) for a,b in zip(left["C"],right["C"],strict=True))/2
        space_caps.append(left["base"]["epsilon"])
        for strategy in ("J1","J2"):
            if strategy=="J1" and common is None:continue
            record=dict(group=family,rest=rest,strategy=strategy,original_change=x!=y,C_tv=ctv)
            for fmt in ("space","compact"):
                c,b,scores,result=pair[fmt]
                mmax=max(mmax,c.n)
                obs,k,masks=calculate(c,b,scores,result["C"],result["base"],x,strategy,common)
                errors.append(check(c,b,scores,result["C"],result["base"],strategy,common,obs,k,masks))
                if strategy=="J2" and fmt=="compact" and predictions[index] is not None:
                    predicted_r=predictions[index]["prediction"]
                    close(obs["r"],predicted_r)
                    conditional.append(abs(obs["r"]-predicted_r))
                obs["equals_C"]=None if obs["pick"] is None else obs["pick"]==x
                obs["r_B"]=result["base"]["epsilon"]
                record[fmt]=obs
            space,compact=record["space"],record["compact"]
            bound=change_bounds(space,compact)
            record["cross"]=None if None in (space["pick"],compact["pick"]) else int(space["pick"]!=compact["pick"])
            record["bounds"]=bound
            record["tv"]=pair_interval(ctv,space["r"],compact["r"])
            winner=compact["pick"]
            if winner is None:case="unknown"
            elif x==y:case="maintained" if winner==x else "new"
            elif winner==x:case="restored"
            elif winner==y:case="original_B"
            else:case="third"
            record["case"]=case
            if strategy=="J2":
                need(record["compact"]["r"]<=record["compact"]["r_B"]+EPS)
            results.append(record)
    need(not ({"torch","transformers","xgrammar","watch","probe","weights","bootstrap","setup_cpu","run"}&set(sys.modules)))
    stats.update(m_max=mmax,formula_comparisons=len(conditional),formula_max_error=max(conditional,default=None),
        independent_comparisons=len(errors),max_error=max(errors),max_conservation=max(r[f]["conservation"] for r in results for f in ["space","compact"]),
        space_rB_max=max(space_caps),space_rB_mean=math.fsum(space_caps)/161,records=len(results),
        archive_hashes=805,active_checkpoints=322,parents=322,python=platform.python_version(),
        wall=time.perf_counter()-start,cpu=time.process_time(),forwards=0)
    if all_pass:
        j2=[r for r in results if r["strategy"]=="J2"]
        stats["conditional_cross_ceiling"]=math.fsum(r["C_tv"]+r["space"]["r_B"]+p["prediction"] for r,p in zip(j2,predictions,strict=True))/161
        stats["conditional_thresholds"]=[stats["predicted_max"]+EPS<.0402,stats["predicted_mean"]+EPS<.000250,
                                         stats["conditional_cross_ceiling"]+EPS<.001312]
    save(Path("private_results.json"),results)
    save(Path("diagnostics.json"),stats)
if __name__=="__main__":
    try:run(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
    except Exception as err:
        import traceback
        save(Path("failure.json"),dict(kind=type(err).__name__,stack=[(Path(x.filename).name,x.lineno) for x in traceback.extract_tb(err.__traceback__)]))
        sys.exit(1)
