"""Within-service support. Pair counts are descriptive, not independent trials."""
from base12 import *
def kind(a,c):
    if a is None:return 'appear' if c is not None else 'empty'
    return 'vanish' if c is None else 'same' if a==c else 'different'
def quantile(data,p):
    x=sorted(data)
    if not x:return 'NA'
    i=(len(x)-1)*p
    l=int(i)
    return x[l]+(i-l)*(x[math.ceil(i)]-x[l])
def ranking(pos,neg,versions,score):
    cells=Counter()
    aff=[set(),set()]
    for i,x in enumerate(pos):
        for k,y in enumerate(neg):
            code=''.join('W' if x[o][score]>y[o][score] else 'L' if x[o][score]<y[o][score] else 'T' for o in versions)
            cells[code]+=1
            if code in ('WL','LW'):aff[0].add(i);aff[1].add(k)
    n=len(pos)*len(neg)
    assert sum(cells.values())==n
    out=dict(pos=len(pos),neg=len(neg),pairs=n,supported=int(min(len(pos),len(neg))>=5))
    for code in itertools.product('WTL',repeat=len(versions)):
        name=''.join(code)
        out[name]=cells[name]
    for i,o in enumerate(versions):
        out[o+'_auc']=ratio(sum((int(k[i]=='W')+.5*int(k[i]=='T'))*v for k,v in cells.items()),n)
    if len(versions)==2:
        flips=cells['WL']+cells['LW']
        out.update(flips=flips,fraction=ratio(flips,n),affected_pos=len(aff[0]),affected_neg=len(aff[1]),affected=sum(map(len,aff)))
    return out
def deltas(ls,j):
    d=[x['V']['s']-x['BA']['s'] for x in ls]
    return dict(n=len(d),mean=ratio(math.fsum(d),len(d)),q1=quantile(d,.25),q2=quantile(d,.5),q3=quantile(d,.75),
        plus=sum(v>0 for v in d),minus=sum(v<0 for v in d),zero=d.count(0),
        up=sum(x['V']['s']>T0[j]>=x['BA']['s'] for x in ls),down=sum(x['BA']['s']>T0[j]>=x['V']['s'] for x in ls),
        sign=sum(x['BA']['s']*x['V']['s']<0 for x in ls),
        same_top=sum(x['V']['x']==x['BA']['x'] for x in ls),
        same_legal=sum(x['V']['legal']==x['BA']['legal'] for x in ls),
        same_edge=sum((x['V']['start'],x['V']['end'])==(x['BA']['start'],x['BA']['end']) for x in ls))
def analyse(t,ls,j,out):
    ver=['BA','V'] if t in variant else ['BA']
    header=dict(service=t,field=j)
    sets=defaultdict(list)
    for u in ls:
        y=u['y'].get(j)
        a=u['paths']
        p={o:a[o]['p'].get(j) for o in ver}
        r={o:a[o]['sc'][j] for o in ver}
        r['positive']=y is not None
        sets['all'].append(r)
        for o in ver:
            if p[o]!=None and (y==None or p[o]==y):sets[o].append(r)
        if len(ver)==1:continue
        c=kind(p['BA'],p['V'])
        if c in ('same','different'):
            sets['common'].append(r)
            if y is None or y==p['BA']==p['V']:
                sets['both'].append(r)
                if c=='same':sets['same'].append(r)
            else:sets['wrong'].append(r)
        if c=='same':sets['same_raw'].append(r)
    for o in ver:
        vals=[x[o] for x in sets['all']]
        agg=Counter()
        for d in vals:
            top,second=d['top'],d['runner']
            agg[top+'_'+second]+=1
            agg['opposite']+=int(top!=second and second!='shared')
            agg['other_possible']+=int(top!=second)
        out['tokens'].append(dict(**header,version=o,n=len(vals),
            **{k:sum(x[k] for x in vals) for k in ['nv','nz','common','overlap','shared','tie','mtie','start','end']},
            **{i+'_'+h:agg[i+'_'+h] for i in ['string','null','shared'] for h in ['string','null','shared']},
            opposite=agg['opposite'],other_possible=agg['other_possible'],equal=sum(x['s']==x['m'] for x in vals),
            unequal=sum(x['s']!=x['m'] for x in vals)))
        count=Counter((x['nv'],x['nz'],x['common']) for x in vals)
        for (v,z,c),n in sorted(count.items()):out['legal'].append(dict(**header,version=o,nv=v,nz=z,shared=c,n=n))
    for s in ver+(['all','both','same'] if len(ver)==2 else []):
        subset=sets[s]
        versions=[s] if s in ver else ver
        pos=[x for x in subset if x['positive']]
        neg=[x for x in subset if not x['positive']]
        if s in ver:
            non=sum(j not in u['paths'][s]['p'] for u in ls)
            wrong=len(ls)-len(subset)-non
        else:
            non=len(ls)-len(sets['common']) if s!='all' else 0
            wrong=len(sets['wrong']) if s!='all' else 0
        for score in ['s','m']:
            rec=dict(**header,subset=s,score=score,n=len(subset),no_candidate=non,wrong_excluded=wrong,
                different_excluded=len(ls)-len(subset)-non-wrong,**ranking(pos,neg,versions,score))
            for o in ver:
                rec.setdefault(o+'_auc','NA')
                rec[o+'_equal']=sum(x[o]['m']==x[o]['s'] for x in subset) if o in versions else 'NA'
            rec.setdefault('V_auc','NA')
            rec.setdefault('V_equal','NA')
            out['ranking' if len(versions)==2 else 'single'].append(rec)
    if len(ver)==2:
        for s in ('all','both','same','same_raw'):
            for name,selection in [('all',sets[s]),('pos',[x for x in sets[s] if x['positive']]),('neg',[x for x in sets[s] if not x['positive']])]:
                out['shift'].append(dict(**header,subset=s,label=name,**deltas(selection,j)))
