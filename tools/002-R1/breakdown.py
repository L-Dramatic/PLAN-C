"""Aggregate phase costs, discrete paired outcomes and strata locally."""
from collections import Counter,defaultdict
from math import fsum
from export import write,quant,PAIRS,METS
from records import PHASES
def build(out,qs,details):
    joint=Counter()
    table=[]
    summaries=[]
    for j,(fmt,g) in enumerate(PHASES):
        current=[r for r in details if r["phase"]==j]
        tag=dict(layout=fmt,budget=g)
        groups=defaultdict(list)
        for r in current:
            q=qs[r["ix"]]
            groups[q["layer"]].append(r)
            groups["n"+str(len(q["function"]))].append(r)
        for key,records in sorted(groups.items()):
            if len(records)<5:continue
            row=dict(**tag,group=key,n=len(records),families=len({qs[r["ix"]]["family"] for r in records}))
            for k in PAIRS:row[k]=sum(x[k]=="switch" for x in records)
            for k in ("epsilon","multi","M","unresolved","SC","T_lo","T_hi"):
                row[k]=fsum(x[k] for x in records)
            table.append(row)
        klist="cpu wall forward uncached prefixes steps carried mask checks near".split()
        summaries.append(dict(**tag,n=len(current),
              **{k:fsum(x[k] for x in current) if current else "NA" for k in klist},
              max_error=max((x["max_probability_error"] for x in current),default="NA")))
    by={(r["ix"],r["phase"]):r for r in details}
    for a,b in [(0,3),(1,4)]:
        for i in range(161):
            if (i,a) in by and (i,b) in by:
                for k in PAIRS:
                    joint[PHASES[a][1],k,by[i,a][k],by[i,b][k]]+=1
    write(out,"strata","layout budget group n families CS CB SB epsilon multi M unresolved SC T_lo T_hi",table)
    write(out,"cost","layout budget n cpu wall forward uncached prefixes steps carried mask checks near max_error",summaries)
    write(out,"formats","budget comparison space compact n",
          [dict(budget=g,comparison=k,space=a,compact=b,n=n) for (g,k,a,b),n in sorted(joint.items())])
