from collections import Counter,defaultdict
from pathlib import Path
import csv,random,math,json,hashlib
R=Path("reports/001")
L=Path("local/private")
def percentile(xs,p):
    x=(len(xs)-1)*p
    lo=int(x)
    return xs[lo]+(xs[math.ceil(x)]-xs[lo])*(x-lo)

def summarize(rows):
    groups=defaultdict(list)
    for r in rows:groups[r['family']].append(r)
    family=sorted(groups)
    giant=max(family,key=lambda x:len(groups[x]))
    size=[len(groups[x]) for x in family]
    rng=random.Random(20261222)
    sample=[Counter(rng.randrange(len(size)) for _ in size) for _ in range(2000)]
    den=[sum(size[j]*ct for j,ct in c.items()) for c in sample]
    table=[];stats=[]
    for k in list(rows[0])[list(rows[0]).index('second0'):]:
        hits=[sum(int(r[k]) for r in groups[x]) for x in family]
        assert all(0<=h<=s for h,s in zip(hits,size))
        n=sum(hits);g=sum(bool(h) for h in hits)
        rates=sorted(sum(hits[j]*ct for j,ct in c.items())/d for c,d in zip(sample,den))
        other=[h for x,h in zip(family,hits) if x!=giant]
        table.append(dict(metric=k,n=n,N=len(rows),rate=n/len(rows),families=g,K=len(size),
                   family_coverage=g/len(size),ci025=percentile(rates,.025),ci975=percentile(rates,.975),
                   max_family_hits=max(hits),max_share=max(hits)/n if n else "NA",
                   hit_HHI=sum(h*h for h in hits)/n**2 if n else "NA",outside_largest=sum(other),
                   families_outside_largest=sum(bool(h) for h in other)))
    for layout in ['compact','space','union','eq0','eq1']:
        for key in ['min_step','max_step','nodes','paths','surfaces','shared_edges','unshared_tokens','score_prefixes']:
            vals=[int(r[layout+'_'+key]) for r in rows]
            stats.append(dict(layout=layout,metric=key,low=min(vals),high=max(vals),total=sum(vals),mean=sum(vals)/len(vals)))
    return table,stats,dict(giant=giant,largest=max(size),HHI=sum(v*v for v in size)/len(rows)**2,
         min_resample_N=min(den),max_resample_N=max(den),resamples=2000,seed=20261222)
def write(fn,rows):
    with (R/fn).open('x',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
if __name__=="__main__":
    data=list(csv.DictReader((R/'structure.csv').open(encoding='utf8')))
    table,stats,info=summarize(data)
    write('summary.csv',table);write('cost.csv',stats)
    print(info)
    print([(x['metric'],x['n'],x['families']) for x in table])
    print('switch error',max([float(x['mixture_error']) for x in data if x["direct"]=="1"],default=None))
    (R/'bootstrap.json').write_text(json.dumps(info,indent=2))
