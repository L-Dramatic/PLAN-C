from base12 import *
from rank12 import kind
def counts(iterator):
    z=Counter()
    for x in iterator:z.update(x)
    return dict(z)
def summary(ls,m):
    z=counts(errors(u[m],u['y']) for u in ls)
    return dict(**z,**{k+'_rate':ratio(z[k],z[d]) for k,d in rates.items()})
def risk(u,m,j):
    v=m.split('.')[0]
    a=u[v+'.raw'].get(j)
    p=u[m].get(j)
    y=u['y'].get(j)
    c=u[v+'.C'].get(j)
    return dict(n=1,pos=int(y!=None),neg=int(y==None),extra=int(y==None!=p),missing=int(p==None!=y),
        supplied=int(y!=None and p!=None),wrong=int(y!=None and p!=None and p!=y),
        lost=int(c==y!=None and p==None),restored=int(c==None and p==y!=None),
        changed_value=int(p!=None and c!=None and p!=c),changed_correct=int(p!=None and c==y!=None and p!=c),
        native_absent=int(a==None!=y),native_wrong=int(a!=None and y!=None and a!=y),
        new_miss=int(a!=None and y!=None and p==None),deleted_correct=int(a==y!=None and p==None),
        removed_extra=int(a!=None and p==y==None),rescue_blocked=int(a!=None and p==y==None and u[m]!=u['y']),
        loss_blocked=int(a==y!=None and p==None and u[v+'.raw']!=u['y']))
def cross(u,j):
    y=u['y'].get(j)
    a,c=[u[o+'.raw'].get(j) for o in ('BA','V')]
    i,k=[u[o+'.C'].get(j) for o in ('BA','V')]
    cat=kind(a,c)
    decision=('keep' if i!=None else 'drop')+'_'+('keep' if k!=None else 'drop')
    return dict(n=1,**{s:int(s==cat) for s in 'empty appear vanish same different'.split()},
        **{s:int(s==decision) for s in 'keep_keep keep_drop drop_keep drop_drop'.split()},
        diff_present=int(cat=='different' and y!=None),correct_lost=int(a==y!=None and c!=y),
        correct_new=int(c==y!=None and a!=y),wrong_lost=int(a!=None and y!=None and a!=y and c!=a),
        wrong_new=int(c!=None and y!=None and c!=y and a!=c),
        same_drop=int(cat=='same' and i!=None==k),same_keep=int(cat=='same' and i==None!=k),
        same_damage=int(cat=='same' and i==y!=k),same_rescue=int(cat=='same' and i!=y==k),
        same_true_deleted=int(cat=='same' and i==y!=None and k==None),
        diff_keep=int(cat=='different' and i==None!=k),diff_drop=int(cat=='different' and i!=None==k))
def pair(ls,a,b,mask=False):
    def obj(u,n):return {j:x for j,x in u[n].items() if not (mask and u['t']==F and j=='A')}
    z=counts(compare(obj(u,a),obj(u,b),obj(u,'y')) for u in ls)
    net=z['left']-z['right']
    return dict(n=len(ls),**z,net=net,pp=100*net/len(ls))
def contrasts():
    return [('V.F','V.'+m) for m in 'S C Uhigh L4 LN LV R M'.split()]+[('V.C','V.'+m) for m in ['L4','LN','LV']]+[
        ('BA.'+m,'BA.C') for m in ('LN','LV')]+[('BA.C','V.C'),('BA.raw','V.raw'),('BA.C','AB.C'),('BA.G','AB.G'),('BA.C','I.G')]
def aggregate(groups,out):
    for t,ls in groups.items():
        arms=[o+'.'+name for o in ['BA','V'] if o in ls[0]['paths'] for name in
              'raw G C P T Uhigh L4 D E O LN LV S F R M'.split() if o+'.'+name in ls[0]]
        if t in [F,H,'main']:arms+=['AB.G','AB.C','I.G']
        if t==F:arms+=['BA.ZL','V.ZL']
        for m in arms:
            header=dict(scope=t,arm=m)
            label='diagnostic' if m.endswith('.ZL') else 'summary'
            out[label].append(dict(**header,**summary(ls,m)))
            if m[:2] in ('BA','V.'):
                for j in 'AB':
                    z=counts(risk(u,m,j) for u in ls)
                    out['risk' if label=='summary' else 'zl_risk'].append(dict(**header,field=j,**z,
                       extra_rate=ratio(z['extra'],z['neg']),missing_rate=ratio(z['missing'],z['pos']),wrong_rate=ratio(z['wrong'],z['supplied'])))
                err=Counter(''.join(j for j in 'AB' if u[m].get(j)!=u['y'].get(j)) for u in ls)
                if label=='summary':out['objects'].append(dict(**header,n=len(ls),ok=err[''],A=err['A'],B=err['B'],AB=err['AB']))
        if t==rest:continue
        strata={'one':[u for u in ls if len(u['y'])==1],'explicit':[u for u in ls if u['explicit']],
            'added':[u for u in ls if u['added']],'nonempty':[u for u in ls if u['y']]}
        for j in 'AB':
            z=counts(cross(u,j) for u in ls)
            strata['same_'+j]=[u for u in ls if kind(u['BA.raw'].get(j),u['V.raw'].get(j))=='same']
            out['cross'].append(dict(scope=t,field=j,**z))
            for x in ['explicit','added']:
                sub=[u for u in ls if j in u[x]]
                for m in arms:
                    if m.startswith(('BA.','V.')) and not m.endswith('.ZL'):
                        out['defaults'].append(dict(scope=t,field=j,stratum=x,arm=m,n=len(sub),
                            output=sum(j in u[m] for u in sub),correct=sum(u[m].get(j)==u['y'].get(j) for u in sub)))
        hits=[sum(cross(u,j)['same_damage'] for j in 'AB') for u in ls]
        out['damage'].append(dict(scope=t,n=len(ls),events=sum(hits),affected=sum(i>0 for i in hits)))
        for name,selection in strata.items():
            if not selection:continue
            for m in arms:
                if not m.endswith('.ZL'):out['subsets'].append(dict(scope=t,stratum=name,arm=m,**summary(selection,m)))
        for a,c in contrasts():
            if a not in arms or c not in arms:continue
            for name,selection in dict(all=ls,**strata).items():
                if selection:out['paired'].append(dict(scope=t,stratum=name,a=a,b=c,**pair(selection,a,c)))
            if t=='main':
                out['masked'].append(dict(scope=t,a=a,b=c,**pair(ls,a,c,True)))
                out['masked'].append(dict(scope=F,a=a,b=c,**pair(groups[F],a,c,True)))
        if t==F:
            for o in ['BA','V']:
                for c in ['C','L4']:
                    out['zl_pairs'].append(dict(scope=t,a=o+'.ZL',b=o+'.'+c,**pair(ls,o+'.ZL',o+'.'+c)))
    for o in ['BA','V']:
        combined=[dict(u,diag=u[o+('.ZL' if u['t']==F else '.C')]) for u in groups['main']]
        out['diagnostic'].append(dict(scope='main',arm=o+'.ZL_HotelC',**summary(combined,'diag')))
    for r in out['summary']:
        if r['scope']=='main':
            x,y=[next(c for c in out['summary'] if c['arm']==r['arm'] and c['scope']==t) for t in primary]
            out['macro'].append(dict(arm=r['arm'],**{k:mean([x[k+'_rate'],y[k+'_rate']]) if 'NA' not in [x[k+'_rate'],y[k+'_rate']] else 'NA' for k in rates}))
def bootstrap(groups,out):
    rng=random.Random(12)
    comp=contrasts()
    ds=[[int(u[a]==u['y'])-int(u[c]==u['y']) for u in groups['main']] for a,c in comp]
    hist=[Counter() for _ in comp]
    n=len(groups[F])
    m=len(groups[H])
    for _ in range(10000):
        ids=[rng.randrange(n) for i in range(n)]+[n+rng.randrange(m) for i in range(m)]
        for d,z in zip(ds,hist):z[sum(d[i] for i in ids)]+=1
    for (a,c),d,z in zip(comp,ds,hist):
        h=sorted(z.elements())
        out['intervals'].append(dict(a=a,b=c,net=sum(d),low=h[249],high=h[9749],macro_pp=50*(sum(d[:n])/n+sum(d[n:])/m)))
        for delta,k in sorted(z.items()):out['histogram'].append(dict(a=a,b=c,delta=delta,count=k))
def folds_cost(groups,out):
    for t in variant:
        ls=groups[t]
        for i in (0,1):
            cur=[u for u in ls if u['fold']==i]
            refset=[u for u in ls if u['fold']!=i]
            for m in ['S','F']:
                for j in 'AB':
                    offset=cur[0]['shift'][m][j]
                    assert all(u['shift'][m][j]==offset for u in cur)
                    out['folds'].append(dict(service=t,test=i,n=len(cur),references=len(refset),arm=m,field=j,**offset,
                        diff=offset['d']-offset['separate'],cut=T0[j]+offset['d']))
            d=cur[0]['shift']['S']['A']['d']
            a=sum('A' in u['y'] and 'A' not in u['V.C'] for u in cur)
            c=sum('B' not in u['y'] and 'B' in u['V.C'] for u in cur)
            ceiling=min(sum(u['y']==u['V.O'] for u in cur),len(cur)-(a if d>=0 else c))
            ok=sum(u['V.S']==u['y'] for u in cur)
            assert ok<=ceiling
            out['limits'].append(dict(service=t,test=i,n=len(cur),sign='nonnegative' if d>=0 else 'negative',
                missed_A=a,extra_B=c,O=sum(u['y']==u['V.O'] for u in cur),bound=ceiling,S=ok,F=sum(u['V.F']==u['y'] for u in cur),C=sum(u['V.C']==u['y'] for u in cur)))
            for name,versions in [('R',['BA']),('M',['BA','V']),('S_F',['V']),('V_only',['V'])]:
                def cost(sub,vs):return counts(u['paths'][o]['cost'] for u in sub for o in vs)
                need=name=='S_F'
                for phase,z in [('current',cost(cur,versions)),('reference',cost(refset,['BA','V']) if need else {}),
                                ('batch',cost(ls,['BA','V'] if need else versions))]:
                    out['cost'].append(dict(service=t,test=i,rule=name,phase=phase,n=len(cur) if phase=='current' else len(ls) if phase=='batch' else len(refset) if need else 0,
                        **{k:z.get(k,0) for k in 'calls inputs generated forward tokens cached cold cold_tokens'.split()},new_forward=0))
