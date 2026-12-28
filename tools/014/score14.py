"""Scoring after all jobs are sealed. One outcome per dialogue and method."""
from shared14 import *
from run14 import load
from predict14 import split,rule
def cat(u):return 'empty' if u['y']==None else 'explicit' if u['y']==u['d'] else 'other'
def event(u,a,mode):
    y=label(u['y'],u['d'],mode)
    x=label(u['pred'][a],u['d'],mode)
    tag=cat(u)
    return dict(n=1,correct=int(x==y),empty=int(y==None),extra=int(y==None!=x),missing=int(x==None!=y),wrong=int(x!=None and y!=None and x!=y),
        explicit=int(tag=='explicit'),explicit_ok=int(tag=='explicit' and x==y),other=int(tag=='other'),other_ok=int(tag=='other' and x==y))
def compare(x,y):
    return dict(n=len(x),both=sum(a and b for a,b in zip(x,y)),left=sum(a and not b for a,b in zip(x,y)),
        right=sum(b and not a for a,b in zip(x,y)),neither=sum(not a and not b for a,b in zip(x,y)),
        net=sum(x)-sum(y),pp=100*(sum(x)-sum(y))/len(x))
def matchups(tag,ls,vals,out):
    for a,b in contrasts:out.append(dict(**tag,a=a,b=b,**compare(vals[a],vals[b])))
def collisions(data,keys,mode,v,norm):
    sets=defaultdict(Counter)
    for k in keys:
        u=data[k]
        x=project(u['turns'])[v]
        if norm:x=folded(x)
        sets[u['s'],compact(x)][label(u['y'],u['d'],mode)]+=1
    return dict(n=len(keys),groups=len(sets),repeat_groups=sum(sum(z.values())>1 for z in sets.values()),
        covered=sum(sum(z.values()) for z in sets.values() if sum(z.values())>1),conflicts=sum(len(z)>1 for z in sets.values()),
        lower=sum(sum(z.values())-max(z.values()) for z in sets.values()))
def diagnostics(data,gs,out):
    for u in data.values():
        users=[t for a,t in u['turns'] if a=='USER']
        sy=[t for a,t in u['turns'] if a=='SYSTEM']
        y=u['y']
        vs=u['values']
        x,z=u['rules']['T'],u['rules']['Uall']
        last=rule(sy[-1:],vs)
        early=rule(sy[:-1],vs)
        prior=rule(users[:-1],vs)
        direct=y in last['M'] or y in early['M']
        u['context']=dict(n=1,single=int(not sy),multi=int(bool(sy)),previous=int(bool(sy)),positive=int(y!=None),
            sys_last=int(y in last['M']),sys_early_only=int(y in early['M'] and y not in last['M']),sys_any=int(direct))
        if u['side']=='positive':
            t=x['A']==y
            p=y in prior['aliases']
            a=y in x['aliases']
            syst=y in last['aliases'] or y in early['aliases']
            u['cues']=dict(n=1,T=int(t),earlier_only=int(not t and p),system_only=int(not t and not p and direct),
                residual=int(not t and not p and not direct),no_cue=int(not a and not p and not direct and not syst),
                earlier_any=int(p),T_alias=int(a),system_direct=int(direct),system_alias=int(syst),T_earlier=int(t and p),
                T_system=int(t and direct),earlier_system=int(p and direct),triple=int(t and p and direct),
                U_not_T=int(not t and z['A']==y),T_not_U=int(t and z['A']!=y))
    for g,keys in gs.items():
        ls=[data[k] for k in keys]
        out['views'].append(dict(scope=g,**sumrows([u['context'] for u in ls])))
        for v in ['T','Uall']:
            events=[]
            for u in ls:
                item=u['rules'][v]
                hit=bool(item['aliases'])
                exact=bool(item['M'])
                events.append(dict(n=1,exact=int(exact),any_alias=int(hit),overlap=int(hit and exact),eligible=int(not exact),
                    triggered=int(not exact and hit),used=int(not exact and item['A']!=None),
                    recovered=int(not exact and item['A']==u['y']!=None),fp=int(not exact and item['A']!=None==u['y']),
                    conflict=int(hit and item['choice']==None)))
            out['aliases'].append(dict(scope=g,view=v,**sumrows(events)))
        pos=[u['cues'] for u in ls if u['side']=='positive']
        if pos:out['cues'].append(dict(scope=g,**sumrows(pos)))
        for mode in modes:
            for norm in (False,True):
                lower={}
                for v in views:
                    q=collisions(data,keys,mode,v,norm)
                    lower[v]=q['lower']
                    out['collisions'].append(dict(scope=g,mode=mode,normal=int(norm),view=v,**q))
                assert lower['FULL']<=min(lower['P'],lower['Uall'])<=max(lower['P'],lower['Uall'])<=lower['T']
def sumrows(xs):
    c=Counter()
    for x in xs:c.update(x)
    return dict(c)
def recovery(ls,a):
    sub=[u for u in ls if not u['M']]
    e=[u for u in sub if cat(u)=='empty']
    p=[u for u in sub if cat(u)=='other']
    d=[u for u in sub if cat(u)=='explicit']
    T=sum(u['pred'][a]==u['y'] for u in p)
    fp=sum(u['pred'][a]!=None for u in e)
    return dict(n=len(sub),required=len(p),empty=len(e),explicit=len(d),explicit_ok=sum(u['pred'][a]==u['y'] for u in d),
        recovered=T,fp=fp,net=T-fp,wrong=sum(u['pred'][a]!=None and u['pred'][a]!=u['y'] for u in p))
def signatures(u,kind):
    sy=[t for a,t in u['turns'] if a=='SYSTEM']
    if kind=='last':sy=sy[-1:]
    return compact([['#' if w.isdigit() else w for w in split(t)] for t in sy])
def inspect(data,gs,out):
    for arm in arms:
        for g in ['all',*domains,'H0','text','noRestaurants',*routes]:
            if g in gs:out['recovery'].append(dict(scope=g,arm=arm,**recovery([data[k] for k in gs[g]],arm)))
    for g in ['all',*domains,'H0','noRestaurants']:
        for side in ['left','right']:
            ls=[data[k] for k in gs[g] if (data[k]['pred']['K-FULL']==data[k]['y'],data[k]['pred']['K-U']==data[k]['y'])==(side=='left',side=='right')]
            for name in ['last','all']:
                c=Counter(signatures(u,name) for u in ls if len(u['turns'])>1)
                out['system'].append(dict(scope=g,side=side,signature=name,n=len(ls),with_system=sum(c.values()),distinct=len(c),
                    peak=max(c.values(),default=0),repeated=sum(v for v in c.values() if v>=2)))
    for i in range(5):
        for s in [*routes,'all']:
            block=[u for u in data.values() if s in ('all',u['s'])]
            tr=[u for u in block if u['fold']!=i]
            te=[u for u in block if u['fold']==i]
            def strata(u):return [v for v in tr if v['s']==u['s']]
            missing=sum(u['y'] not in {x['y'] for x in strata(u)} for u in te)
            repeats=sum(any(u['turns'][-1]==v['turns'][-1] for v in strata(u)) for u in te)
            out['folds'].append(dict(fold=i,scope=s,train=len(tr),test=len(te),components=len({x['component'] for x in te}),
                unsupported=missing,repeat=repeats,repeat_rate=rate(repeats,len(te)),fallback=sum(u['fallback'] for u in te)))
            for v in views:
                nn=[x['neighbors'][v] for x in te]
                out['neighbors'].append(dict(fold=i,scope=s,view=v,n=len(te),comparisons=sum(len(x['rank']) for x in nn),
                    neighbors=sum(x['n'] for x in nn),zero=sum(x['zero'] for x in nn),none=sum(not x['n'] for x in nn),
                    short=sum(0<x['n']<3 for x in nn),expanded=sum(x['n']>3 for x in nn),tie=sum(x['tied'] for x in nn)))
    c=Counter(x['component'] for x in data.values())
    for n,size in sorted(Counter(c.values()).items()):out['components'].append(dict(size=n,count=size,dialogs=n*size))
def decisions(out):
    def get(n,**keys):
        z,=[r for r in out[n] if all(r[k]==v for k,v in keys.items())]
        return z
    def score(a,m='strict',g='all'):return get('summary',arm=a,scope=g,mode=m)['correct']
    def both(a):return get('H0',arm=a,scope='all',mode='strict')['both']
    simple={a:both(a)>=30 and score(a)>288 and score(a,'equiv')>=296 for a in ['A-T','A-U','K-T','K-U']}
    hist={}
    for a,b in [('A-U','A-T'),('K-U','K-T'),('K-FULL','K-U')]:
        conditions=[score(a)-score(b)>=5,both(a)-both(b)>=5,score(a,'equiv')>=score(b,'equiv'),score(a,g='noRestaurants')>score(b,g='noRestaurants')]
        if a=='K-FULL':conditions.extend([score(a)>288,score(a)>score('A-U')])
        hist[a]=dict(criteria=conditions,passed=all(conditions))
    return dict(simple=simple,history=hist)
def main():
    data,pairs=load()
    gs=groups(data)
    ps=pairsets(data,pairs)
    out=defaultdict(list)
    diagnostics(data,gs,out)
    inspect(data,gs,out)
    for mode in modes:
        for g,keys in gs.items():
            header=dict(scope=g,mode=mode)
            vals={}
            for arm in arms:
                events=[event(data[k],arm,mode) for k in keys]
                c=sumrows(events)
                assert c['n']==c['correct']+c['extra']+c['missing']+c['wrong']
                out['summary'].append(dict(**header,arm=arm,**c,accuracy=c['correct']/c['n'],fp_rate=rate(c['extra'],c['empty'])))
                vals[arm]=[x['correct'] for x in events]
            matchups(header,keys,vals,out['paired'])
        for g,seq in ps.items():
            header=dict(scope=g,mode=mode)
            vals={}
            for arm in arms:
                p,n=[[event(data[r[i]],arm,mode)['correct'] for r in seq] for i in range(2)]
                v=compare(p,n)
                out['H0'].append(dict(**header,arm=arm,n=len(seq),positive=sum(p),negative=sum(n),both=v['both'],pos_only=v['left'],
                    neg_only=v['right'],neither=v['neither']))
                vals[arm]=[x*y for x,y in zip(p,n)]
                if arm in ['E','U','L']:assert sum(p)==sum(vals[arm])==0 and sum(n)==len(seq)
            matchups(header,seq,vals,out['pair_contrast'])
        for arm in arms:
            parts=[r for r in out['summary'] if r['scope'] in domains and r['mode']==mode and r['arm']==arm]
            out['macro'].append(dict(mode=mode,arm=arm,domains=len(parts),accuracy=mean(x['accuracy'] for x in parts),
                fp_rate=mean(x['fp_rate'] for x in parts) if all(x['empty'] for x in parts) else 'NA'))
    put(V/'tables.json',out)
    result=decisions(out)
    put(D/'decision.json',dict(at=now(),seal=digest(D/'seal.json'),tables=digest(V/'tables.json'),gates=result))
    print(result)
if __name__=='__main__':main()
