"""Local-only scoring, after prediction seal. No raw output in release tables."""
from rebuild import *
from collections import defaultdict
import csv,re
def trace(p,v,a,keys,o,g,upath):
    ref=target(g,keys,o)
    witnesses={target(g,keys,t) for t in ORD}
    b=b''
    for i,x in enumerate(p[:-1]):
        before=len(b)
        b+=v[x]
        if not ref.startswith(b):break
    else:
        assert a==g and b==ref
        return None
    assert a!=g
    live=any(s.startswith(b) for s in witnesses)
    actual=target(a,keys,o)
    assert actual.startswith(b)
    bits=set()
    spans=list(re.finditer(rb'"([^"]+)": "([^"]+)"',actual))
    missing=g.keys()-a.keys()
    touched=[]
    for z in spans:
        k=z[1].decode()
        if z.start()<len(b) and z.end()>before:
            touched.append(k)
            if k not in g:bits.add('extra')
            if k in g and g[k]!=a[k] and z.start(2)<len(b) and z.end(2)>before:
                bits.add('wrong_value')
    seq=[keys[k] for k in o]
    if any(seq.index(k)>seq.index(m) for k in touched for m in missing):
        bits.add('skip')
    if any(before<=z.end()<len(b) and actual[z.end():z.end()+1]==b',' for z in spans) or len(touched)>1:
        bits.add('cross_key')
    if b'}' in b[before:] and missing:bits.add('early')
    if not bits:bits.add('other')
    return dict(step=i+1,offset=len(b),live=live,labels=sorted(bits),u_follows=upath[:i+1]==p[:i+1])
def table(r,name,rows):
    with (r/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def metrics(obj,g,k):
    return dict(correct=int(obj==g),keys=int(obj.keys()==g.keys()),omit=int(bool(g.keys()-obj.keys())),
        extra=int(bool(obj.keys()-g.keys())),same_keys_wrong=int(obj.keys()==g.keys() and obj!=g),
        required_wrong=int(obj[k]!=g[k]),missed=len(g.keys()-obj.keys()),added=len(obj.keys()-g.keys()),
        optional_wrong=sum(obj[x]!=g[x] for x in obj.keys()&g.keys() if x!=k),
        r_only_extra=int(len(g)==1 and len(obj)>1))
def main(w,model):
    start=time.monotonic()
    r=w/'public/reports/004'
    seal=read(w/'sealed.json')
    assert seal['digest']==sha((w/'predictions.json').read_bytes())
    pred=read(w/'predictions.json')
    assert sha((w/'answers/gold.json').read_bytes())==read(w/'frozen.json')['gold']
    gold=read(w/'answers/gold.json')
    assert gold.keys()==pred.keys() and len(gold)==112
    qs=read(w/'run/input.json')
    layout=read(w/'run/layout.json')
    v=vocabulary(model/'tokenizer.json')
    arms=ORD+['U','display','vote','literal']
    stats={k:[] for k in arms}
    diag={k:[] for k in ORD+['display','any']}
    seqs=defaultdict(dict)
    bytool=defaultdict(list)
    detail=[]
    freq=Counter()
    for i,q in enumerate(qs):
        key=q['key']
        x=pred[key]
        y=gold[key]
        g=y['answer']
        block=y['block']
        s,keys,d=spec(q,layout)
        base=x['objects']
        paths=read(w/'returned'/f'q{i:03}.json')['paths']
        obs=base+[base[x[k]] for k in ['display','vote','literal']]
        measures=[metrics(a,g,keys['R']) for a in obs]
        for k,m in zip(arms,measures):stats[k].append((block,m))
        for j in range(7):assert measures[j]==measures[x['same'][j]]
        seqs[block,y['pair']][y['seq']]=(obs,measures)
        bytool[block].append((x,measures))
        sides=[''.join(str(m[t]) for m in measures[:6]) for t in ['correct','keys']]
        freq[(block,*sides,''.join(map(str,x['order'])),''.join(map(str,x['same'][:6])))]+=1
        traces=[trace(paths[j],v,base[j],keys,o,g,paths[6]) for j,o in enumerate(ORD)]
        detail.append([key,traces,measures])
        for arm in diag:
            jj=range(6) if arm=='any' else [x['display'] if arm=='display' else ORD.index(arm)]
            errs=[traces[j] for j in jj if traces[j]]
            ok=not errs
            u=base[6]==g
            live=[e for e in errs if e['live']]
            row=dict(both=ok and u,fixed_only=ok and not u,u_only=not ok and u,neither=not ok and not u,
                lost=len(errs)>0,u_reachable=bool(live),also_u_correct=bool(live and u),
                shared_prefix_success=bool(u and any(e['u_follows'] for e in live)))
            for tag in 'skip cross_key wrong_value extra early other'.split():
                row[tag]=any(tag in e['labels'] for e in errs)
                row['live_'+tag]=any(tag in e['labels'] for e in live)
            diag[arm].append(row)
    assert len(seqs)==16
    def total(rows):return {k:sum(m[k] for m in rows) for k in rows[0]}
    table(r,'reach',[dict(arm=k,n=len(rows),**total(rows)) for k,rows in diag.items()])
    table(r,'patterns',[dict(tool=f'T{b+1}',exact=e,keys=k,priority=p,equal=t,count=n)
        for (b,e,k,p,t),n in sorted(freq.items())])
    agg=[]
    for arm,pairs in stats.items():
        for b in [None,*range(8)]:
            idx=[i for i,(j,m) in enumerate(pairs) if b is None or j==b]
            good=[i for i in idx if pairs[i][1]['correct']]
            u=[i for i in idx if stats['U'][i][1]['correct']]
            z=1 if b is not None else 8
            agg.append(dict(arm=arm,tool='all' if b is None else f'T{b+1}',n=len(idx),
                requested=z*16,unrequested=z*12,r_only=z*2,**total([pairs[i][1] for i in idx]),
                rescue=len(set(good)-set(u)),harm=len(set(u)-set(good))))
    table(r,'summary',agg)
    paired=[]
    for j,k in enumerate(arms):
        for x in ['AR','BR','ARB','all']:
            rows=[]
            for pairs in seqs.values():
                for a in (['AR','BR','ARB'] if x=='all' else [x]):
                    b=a[::-1]
                    l,h=[pairs[t][1][j]['correct'] for t in (a,b)]
                    rows.append(dict(equal=pairs[a][0][j]==pairs[b][0][j],both=l*h,left=l*(1-h),right=h*(1-l),neither=(1-h)*(1-l)))
            paired.append(dict(arm=k,pair=x,n=len(rows),**total(rows)))
    table(r,'pairs',paired)
    matrix=[]
    for b,z in sorted(bytool.items()):
        assert len(z)==14
        for t in ('correct','keys'):
            counts=[sum(m[x['selected'][j]][t] for x,m in z) for j in range(63)]
            O=sum(max(o[t] for o in m[:6]) for x,m in z)
            F=max(counts)
            all_ok=sum(min(o[t] for o in m[:6]) for x,m in z)
            matrix.append(dict(tool=f'T{b+1}',metric=t,O=O,F=F,H=O-F,mask=counts.index(F)+1,ties=counts.count(F),
                always=all_ok,never=14-O,mixed=O-all_ok,**{'m'+str(j+1):n for j,n in enumerate(counts)}))
    table(r,'static',matrix)
    atomic(w/'scored.json',dict(detail=detail,elapsed=time.monotonic()-start))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
