from common15 import *
def collapse(x,d,m):return None if m=='equiv' and x==d else x
def tag(u,a,m='strict'):
    y,x=[collapse(v,u['d'],m) for v in [u['y'],u['pred'][a]]]
    return 'correct' if x==y else 'extra' if y==None else 'missing' if x==None else 'wrong'
def group(data,pairs):
    gs,ps=defaultdict(list),defaultdict(list)
    def basegroups(u):
        d=dom(u)
        return ['all',d,u['s']]+(['noRestaurants'] if d!='Restaurants' else [])+(['text'] if d!='Music' else [])
    for k,u in data.items():
        ns=basegroups(u)+['hit' if u['M'] else 'nohit']
        if u['d']==u['y']!=None:ns.append('explicit')
        for g in ns:gs[g].append(k)
    for a,b in pairs:
        for g in basegroups(data[a]):ps[g].append((a,b))
    return gs,ps
def compare(x,y):
    n=len(x)
    b=sum(i and j for i,j in zip(x,y))
    l=sum(x)-b
    r=sum(y)-b
    return dict(n=n,both=b,left=l,right=r,neither=n-b-l-r,net=l-r,pp=100*(l-r)/n)
def mainrows(data,gs,ps,out):
    for m in ['strict','equiv']:
        for g,keys in gs.items():
            ok={}
            for a in arms:
                cnt=Counter()
                ok[a]=[]
                for k in keys:
                    u=data[k]
                    status=tag(u,a,m)
                    hit=status=='correct'
                    ok[a].append(hit)
                    cnt[status]+=1
                    y=collapse(u['y'],u['d'],m)
                    x=collapse(u['pred'][a],u['d'],m)
                    cnt['tn' if x==y==None else 'fp' if y==None else 'fn' if x==None else 'tp']+=1
                    if u['y']!=None:
                        layer='explicit' if u['y']==u['d'] else 'other'
                        cnt[layer]+=1
                        cnt[layer+'_ok']+=hit
                c={n:cnt[n] for n in 'correct extra missing wrong tp tn fp fn explicit explicit_ok other other_ok'.split()}
                n=len(keys)
                writes=cnt['tp']+cnt['fp']
                filled=cnt['tp']-cnt['wrong']
                assert sum(c[t] for t in ('tp','tn','fp','fn'))==n==sum(c[t] for t in ('correct','extra','missing','wrong'))
                out['summary'].append(dict(scope=g,mode=m,arm=a,n=n,**c,writes=writes,filled_ok=filled,accuracy=c['correct']/n,
                    presence=(cnt['tp']+cnt['tn'])/n,precision=rate(filled,writes),recall=rate(filled,c['tp']+c['fn']),fp_rate=rate(c['fp'],c['fp']+c['tn']),
                    **{'loss'+str(i):c['missing']+c['extra']+i*c['wrong'] for i in [1,2,3]}))
            if g in ['all',*domains,'noRestaurants','text']:
                for a,b in cmp:out['paired'].append(dict(scope=g,mode=m,a=a,b=b,**compare(ok[a],ok[b])))
        for a in arms:
            parts=[x for x in out['summary'] if x['scope'] in domains and x['arm']==a and x['mode']==m]
            def avg(k):return math.fsum(x[k] for x in parts)/3 if all(x[k]!='NA' for x in parts) else 'NA'
            out['macro'].append(dict(arm=a,mode=m,domains=3,**{k:avg(k) for k in ['accuracy','presence','precision','recall','fp_rate']}))
        for g,seq in ps.items():
            ok={}
            for a in arms:
                p,n=[[tag(data[q[i]],a,m)=='correct' for q in seq] for i in (0,1)]
                c=compare(p,n)
                out['H0'].append(dict(scope=g,mode=m,arm=a,n=len(seq),positive=sum(p),negative=sum(n),both=c['both'],pos_only=c['left'],neg_only=c['right'],neither=c['neither']))
                ok[a]=[x and y for x,y in zip(p,n)]
            if g in ['all',*domains,'noRestaurants','text']:
                for a,b in cmp:out['pair_contrast'].append(dict(scope=g,mode=m,a=a,b=b,**compare(ok[a],ok[b])))
def diagnostics(data,gs,ps,out):
    for g,seq in ps.items():
        ls=[data[k] for k in gs[g] if not data[k]['M']]
        pos=[data[k] for k,b in seq]
        empty=[u for u in ls if u['y']==None]
        explicit=[u for u in ls if u['y']==u['d']!=None]
        assert len(pos)+len(empty)+len(explicit)==len(ls)
        for a in arms:
            rec=sum(tag(u,a)=='correct' for u in pos)
            fp=sum(tag(u,a)=='extra' for u in empty)
            out['recovery'].append(dict(scope=g,arm=a,n=len(ls),required=len(pos),empty=len(empty),explicit=len(explicit),explicit_ok=sum(tag(u,a)=='correct' for u in explicit),
                T=rec,FP=fp,net=rec-fp,wrong=sum(tag(u,a)=='wrong' for u in pos),missing=sum(tag(u,a)=='missing' for u in pos)))
        methods=['A-U','K-U','L','J','J-rest','J-excl','R-U','G-U']
        remain=sum(all(tag(u,a)!='correct' for a in methods) for u in pos)
        out['residual'].append(dict(scope=g,n=len(pos),unrecovered=remain))
        for a in new:
            out['repairs'].append(dict(scope=g,arm=a,n=len(pos),**{t+'_'+z:sum(tag(u,'A-U')==t and tag(u,a)==z for u in pos) for t in ['wrong','missing','correct'] for z in ['correct','wrong','missing']}))
        for a in ['J','J-rest','J-excl']:
            def trigger(u):return u['pred']['A-U']!=None and (u['pred']['K-U']!=None if a!='J-excl' else u['U']['after']['value']!=None) and (a!='J-rest' or dom(u)=='Restaurants')
            out['replacement'].append(dict(scope=g,arm=a,n=len(ls),trigger=sum(map(trigger,ls)),
                changed=sum(u['pred'][a]!=u['pred']['A-U'] for u in ls),gain=sum(tag(u,a)=='correct'!=tag(u,'A-U') for u in ls),
                lost=sum(tag(u,'A-U')=='correct'!=tag(u,a) for u in ls),lost_explicit=sum(tag(u,'A-U')=='correct'!=tag(u,a) for u in explicit),
                lost_positive=sum(tag(u,'A-U')=='correct'!=tag(u,a) for u in pos)))
        out['cross'].append(dict(scope=g,n=len(pos),**{a+'_'+b:sum(tag(u,'A-U')==a and tag(u,'K-U')==b for u in pos) for a in ('correct','wrong','missing') for b in ('correct','wrong','missing')}))
    for g in ['all',*domains,'noRestaurants','text']:
        ls=[data[k] for k in gs[g]]
        for a in new:
            tags=['correct','extra','missing','wrong']
            out['transition'].append(dict(scope=g,arm=a,n=len(ls),**{x+'_'+y:sum(tag(u,'A-U')==x and tag(u,a)==y for u in ls) for x in tags for y in tags}))
        for v in 'TU':
            a='A-'+v
            rr='R-'+v
            gg='G-'+v
            eligible=[u for u in ls if u[v]['winner']]
            changed=[u for u in eligible if u['pred'][a]!=u['pred'][rr]]
            gen=[u for u in ls if u[v]['active']]
            wrote=[u for u in gen if u['pred'][gg]!=None]
            out['support'].append(dict(scope=g,view=v,n=len(ls),eligible=len(eligible),zero=sum(u[v]['support']==0 for u in eligible),
                one=sum(u[v]['support']==1 for u in eligible),two_plus=sum(u[v]['support']>=2 for u in eligible),
                majority=sum(u[v]['major']!=None for u in eligible),changed=len(changed),fixed=sum(tag(u,rr)=='correct' for u in changed),
                harmed=sum(tag(u,a)=='correct' for u in changed),wrong_again=sum(tag(u,a)==tag(u,rr)=='wrong' for u in changed),
                queries=len(gen),matched=sum(bool(u[v]['ties']) for u in gen),added=len(wrote),correct=sum(tag(u,gg)=='correct' for u in wrote),
                fp=sum(tag(u,gg)=='extra' for u in wrote),wrong=sum(tag(u,gg)=='wrong' for u in wrote),
                explicit=sum(tag(u,gg)=='correct' and u['y']==u['d']!=None for u in wrote)))
            if v=='U' and g=='all':
                locations=Counter()
                for u in wrote:
                    loc=set(itertools.chain.from_iterable(t[-1] for t in u[v]['ties']))
                    last=len(u['lines'])-1
                    locations['both' if last in loc and min(loc)<last else 'last_only' if last in loc else 'early_only']+=1
                out['locations'].append(dict(n=len(ls),added=len(wrote),**{k:locations[k] for k in ('both','last_only','early_only')}))
def stress(data,pairs,out):
    for g in ['all',*domains,'noRestaurants']:
        keys=[k for k,u in data.items() if g in ['all',dom(u)] or (g=='noRestaurants' and dom(u)!='Restaurants')]
        counts=Counter()
        for k in keys:
            u=data[k]
            r=u['U']
            for j,label in [('J','original'),('J-excl','excluded')]:
                if tag(u,j)=='correct'!=tag(u,'A-U'):counts[label]+=1
            counts['retained']+=int(tag(u,'J')==tag(u,'J-excl')=='correct'!=tag(u,'A-U'))
            if r['winner']==None:continue
            tr={i for i,z in data.items() if z['fold']!=u['fold'] and z['s']==u['s']}
            remove=set(r['excluded'])
            assert len(tr)==r['train'] and remove<=tr
            true={i for i in tr if data[i]['y']==u['y']}
            counts.update(dict(queries=1,train=len(tr),removed=len(remove),changed_set=int(bool(remove)),unsupported=int(not true),
                lost_class=int(bool(true) and true<=remove),empty_train=int(tr==remove),no_neighbors=int(not r['after']['n']),ties=int(r['after']['tied'])))
        def win(a,k,b):return all(tag(data[i],a)=='correct' for i in (k,b))
        seq=[(k,b) for k,b in pairs if k in keys and win('J',k,b) and not win('A-U',k,b)]
        out['stress'].append(dict(scope=g,n=len(keys),pair_wins=len(seq),pair_kept=sum(win('J-excl',k,b) for k,b in seq),
            **{z:counts[z] for z in 'queries train removed changed_set unsupported lost_class empty_train no_neighbors ties original excluded retained'.split()}))
def oracle(data,pairs,out):
    for label,ls in [('all',list(data.values())),('H0',[data[k] for k,b in pairs])]:
        assert all(data[b]['pred']['A-U']==None and not data[b]['U']['winner'] for k,b in pairs)
        def possible(u,m):
            return collapse(u['y'],u['d'],m) in {collapse(v,u['d'],m) for v in [None,*u['M'],*u['U']['aliases']]}
        fixed=0
        maps=defaultdict(Counter)
        for u in ls:
            w=u['U']['winner']
            if w:maps[u['s'],tuple(w)][u['y']]+=1
            else:fixed+=tag(u,'A-U')=='correct'
        best=sum(max([n for v,n in c.items() if v!=None],default=0) for c in maps.values())
        out['oracle'].append(dict(scope=label,n=len(ls),candidate=sum(possible(u,'strict') for u in ls),equiv=sum(possible(u,'equiv') for u in ls),
            presence=sum((u['y']==None)==(u['pred']['A-U']==None) for u in ls),keys=len(maps),covered=sum(c.total() for c in maps.values()),
            conflicts=sum(len(c)>1 for c in maps.values()),fixed=fixed,best=best,mapping=best+fixed,
            union=sum(any(tag(u,a)=='correct' for a in ['K-U','A-U']) for u in ls)))
    miss=[data[k] for k,b in pairs if all(tag(data[k],a)!='correct' for a in ['A-U','K-U'])]
    out['union'].append(dict(n=len(pairs),pair_best=sum(any(tag(data[k],a)==tag(data[b],a)=='correct' for a in ['A-U','K-U']) for k,b in pairs),
        missed=len(miss),R=sum(tag(u,'R-U')=='correct' for u in miss),G=sum(tag(u,'G-U')=='correct' for u in miss)))
def main():
    data,pairs,fore=assets()
    for k,u in data.items():
        u['pred'].update(fore[k]['pred'])
        u.update({v:fore[k][v] for v in 'TU'})
    gs,ps=group(data,pairs)
    out=defaultdict(list)
    mainrows(data,gs,ps,out)
    for unit,seq in [('dialog',[[k] for k in data]),('positive',[[k] for k,b in pairs]),('pair',pairs)]:
        x,y=[[all(tag(data[k],a)=='correct' for k in q) for q in seq] for a in ['K-U','A-U']]
        out['legacy'].append(dict(scope='all',unit=unit,**compare(x,y)))
    diagnostics(data,gs,ps,out)
    stress(data,pairs,out)
    put(V/'tables.json',out)
    put(D/'scored.json',dict(at=now(),seal=sha(D/'seal.json'),tables=sha(V/'tables.json')))
def informed():
    data,pairs,fore=assets()
    for k,u in data.items():
        u['U']=fore[k]['U']
        u['pred'].update(fore[k]['pred'])
    out=defaultdict(list)
    oracle(data,pairs,out)
    put(V/'oracle.json',out)
    put(D/'informed.json',dict(at=now(),oracle=sha(V/'oracle.json')))
