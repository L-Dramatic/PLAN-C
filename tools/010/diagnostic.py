from counts import *

def ranks(block,o):
    pos=[]
    neg=[]
    for u in block:
        r=u['branches'][o]
        (pos if r['b'] in u['gold'] else neg).append(r)
    x=Counter(dict.fromkeys([a+b for a in 'WLT' for b in 'WLT'],0))
    for p,q in itertools.product(pos,neg):
        def cmp(j):return 'W' if p[j]>q[j] else 'L' if p[j]<q[j] else 'T'
        x[cmp('x')+cmp('z')]+=1
    x.update(fields=1,n=len(block),pos=len(pos),neg=len(neg),pairs=len(pos)*len(neg),
        usable=int(bool(pos and neg)),used_pos=len(pos) if neg else 0,used_neg=len(neg) if pos else 0)
    return x

def auc(c):
    return {'auc'+j:ratio(sum(v*(1 if k[i]=='W' else .5 if k[i]=='T' else 0)
        for k,v in c.items() if len(k)==2 and k[0] in 'WLT'),c['pairs']) for i,j in enumerate('SZ')}

def diagnostics(rows,out):
    rankdata={(b[0]['service'],o):ranks(b,o) for b in blocks(rows) for o in ORD}
    for h,ls in scope(rows):
        if h in ['empty','nonempty']:continue
        services={u['service'] for u in ls}
        for o in ORD+['pooled']:
            orders=ORD if o=='pooled' else [o]
            c=Counter()
            for t in services:
                for j in orders:c.update(rankdata[t,j])
            out['ranking'].append(dict(scope=h,order=o,**c,**auc(c)))
            vals=defaultdict(list)
            e=Counter()
            for u in ls:
                for j in orders:
                    r=u['branches'][j]
                    vals['delta'].append(r['delta'])
                    vals['residual'].append(r['delta']-r['mu'])
                    b=r['b']
                    a=r['a']
                    s,z=r['F']
                    raw=u[j]['p']
                    alt=u[j+'_alt']['p']
                    natural=u['pred']['F.BA.'+j]
                    center=u['pred']['center.'+j]
                    mc=u['pred']['mean.'+j]
                    y=u['gold']
                    if b in s and b in z:assert b in center
                    if b not in s and b not in z:assert b not in center
                    if b not in raw:assert b not in center and b not in mc
                    w=natural.get(a)==y.get(a)
                    can=(b not in y or raw.get(b)==y[b])
                    e.update(n=1,outside=r['outside'],outside_candidate=int(r['outside'] and b in raw),
                        both_raw=int(b in raw and b in alt),raw_diff=int(b in raw and b in alt and raw[b]!=alt[b]),
                        both_keep=int(b in s and b in z),both_drop=int(b not in s and b not in z),
                        candidate=int(b in raw),front_ok=int(w),natural_ok=int(natural==y),
                        filter_upper=int(w and can),rescuable=int(w and can and natural!=y),
                        center_changes=int(center!=natural),mean_changes=int(mc!=natural),
                        outside_changes=int(r['outside'] and mc!=natural),outside_kept=int(r['outside'] and b in mc))
            out['limits'].append(dict(scope=h,order=o,**e))
            for name,v in vals.items():
                assert len(v)>=5
                out['shift'].append(dict(scope=h,order=o,metric=name,n=len(v),**describe(v),
                    nonpositive=sum(x<=0 for x in v),abs_mean=mean(map(abs,v)),
                    mad_mean=mean(abs(x-mean(v)) for x in v),mad_median=mean(abs(x-median(v)) for x in v)))
    for o in ORD+['pooled']:
        for j in 'SZ':
            ls=[x['auc'+j] for x in out['ranking'] if x['scope'].startswith('d_') and x['order']==o and x['pairs']]
            out['auc_macro'].append(dict(order=o,branch=j,domains=len(ls),auc=mean(ls) if ls else 'NA'))

def seal(attempt):
    z=sealcheck()
    result={}
    access=[]
    for n in ['009','007']:
        allowed=read(D/(n+'-allowed.json'))
        for way in ['forward','reverse']:
            name=n+'-'+way+'-'+attempt
            h=digest(D/(name+'.json'))
            assert result.setdefault(n,h)==h
            log=D/(name+'.log')
            counts=Counter(log.read_text().splitlines())
            assert set(counts)=={a+' '+v for a,v in allowed.items()}
            for cat in ['trace','input','original','vocab','cuts','other']:
                def category(x):
                    if x.startswith('q'):return 'trace'
                    return x if x in ['input','original','vocab','cuts'] else 'other'
                part={a:v for a,v in allowed.items() if category(a)==cat}
                if part:access.append(dict(batch=n,direction=way,category=cat,files=len(part),
                    opens=sum(counts[a+' '+v] for a,v in part.items()),digest=sha(json.dumps(part,sort_keys=True).encode())))
    table(R,'access',access)
    put(D/'seal.json',dict(at=now(),attempt=attempt,predictions=result,access=digest(R/'access.csv'),
        old=digest(D/'old_seal.json'),freeze=digest(D/'freeze.json')))

def score():
    z=sealcheck()
    seal=read(D/'seal.json')
    assert seal['freeze']==digest(D/'freeze.json') and seal['old']==digest(D/'old_seal.json')
    assert digest(D/'inventory.json')==z['inventory']
    inv=read(D/'inventory.json')
    out=defaultdict(list)
    sources={}
    for n,f in [('005',A),('009',J),('007',C)]:
        if n!='005':
            path=D/(n+'-forward-'+seal['attempt']+'.json')
            assert digest(path)==seal['predictions'][n]
            units=read(path)
            assert units.keys()==inv[n].keys()
        p=f/('answers/gold.json' if n=='005' else 'private/gold.json')
        assert digest(p)==z['source'][n]['labels']
        y=read(p)
        assert y.keys()==inv[n].keys()
        sources[n]={tuple(x['source'][:2]) for x in y.values()}
        assert len(sources[n])==len(y)
        if n=='005':continue
        rows=[dict(u,id=k,gold=y[k]['answer']) for k,u in units.items()]
        summarize(rows,out,n)
        if n=='009':
            mechanism(rows,out)
            diagnostics(rows,out)
    for a,b in itertools.combinations(sorted(inv),2):
        fold=lambda n:{v[1] for v in inv[n].values()}
        out['overlap'].append(dict(a=a,b=b,na=len(inv[a]),nb=len(inv[b]),exact=len(inv[a].keys()&inv[b].keys()),
            folded=len(fold(a)&fold(b)),source=len(sources[a]&sources[b])))
    assert not any(x[k] for x in out['overlap'] for k in ['exact','folded','source'])
    for name,ls in out.items():table(R,name,ls)
    put(D/'scored.json',dict(at=now(),seal=digest(D/'seal.json'),outputs={n:digest(R/(n+'.csv')) for n in out}))

if __name__=='__main__':
    assert __debug__
    if sys.argv[1]=='seal':seal(sys.argv[2])
    elif sys.argv[1]=='score':score()
