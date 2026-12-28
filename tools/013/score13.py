"""Score only after the two blind traversals agree. Preserve strict labels."""
from base13 import *
from lexical13 import extract
def load():
    gate()
    z=read(D/'seal.json')
    assert z['controller']==digest(D/'selection.json')
    meta=read(D/'selection.json')
    for p,h in meta['hashes'].items():assert digest(W/p)==h
    assert z['forecast']==digest(D/'forward.json')==digest(D/'reverse.json')
    assert digest(O/'forward.json')==read(D/'freeze.json')['source']['forecast']
    assert digest(L/'vault/gold.json')==read(P/'sample.json')['files']['vault/gold.json']
    raw=read(V/'rows.json')
    lex=read(D/'forward.json')
    assert raw.keys()==lex.keys()
    prior_pred=read(O/'forward.json')
    labels=read(L/'vault/gold.json')
    names=read(P/'freeze.json')['original']
    for k,u in raw.items():
        s=u['s']
        u['template']=lex[k]['template']
        u['matches']=dict(zip(u['order'],lex[k]['slots'],strict=True))
        pred={'E':{}}
        for a in 'UL':pred[a]={j:q[a] for j,q in u['matches'].items() if q[a]!=None}
        if u['pool']=='old':
            w=u['key']
            label=labels[w]
            u['labels']={j:dict(y=label['answer'].get(v),added=v in label['added'],status='ok') for j,v in zip('AB',names[s][1:])}
            assert s==prior_pred[w]['t']
            for arm in arms:
                o,m=arm.split('.')
                path=prior_pred[w]['paths'][o]
                pred[arm]=path['pred'][m] if m!='O' else {j:v for j,v in path['p'].items() if u['labels'][j]['y']!=None}
            assert pred['V.R']==pred['BA.C'] and pred['V.E']=={}
        for p in pred.values():
            assert set(p)<=u['fields'].keys() and all(x in u['fields'][j]['values'] for j,x in p.items())
        u['pred']=pred
        u['y']={j:q['y'] for j,q in u['labels'].items() if q['status']=='ok' and q['y']!=None}
        u['complete']=all(x['status']=='ok' for x in u['labels'].values())
        u['stratum']='empty' if not u['y'] else 'explicit' if any(v==u['fields'][j]['d'] for j,v in u['y'].items()) else 'other'
    return raw
def fold(p,fields,mode):
    return {j:x for j,x in p.items() if x!=None and not ((mode=='equiv' or mode==j) and x==fields[j]['d'])}
def obj(p,y):
    return dict(n=1,correct=int(p==y),empty=int(not y),false_fill=int(not y and bool(p)),nonempty=int(bool(y)),nonempty_ok=int(bool(y) and p==y),
        keys_wrong_value=int(p!=y and p.keys()==y.keys()))
def classify(p,y,d):
    return dict(n=1,empty=int(y==None),explicit=int(y!=None and y==d),other=int(y!=None and y!=d),
        extra_default=int(y==None and p!=None and p==d),extra_other=int(y==None and p!=None and p!=d),
        missed_default=int(y!=None and y==d and p==None),missed_other=int(y!=None and y!=d and p==None),
        supplied=int(y!=None and p!=None),wrong=int(p!=None and y!=None and p!=y),correct=int(p==y))
def code(a,b):return 'both' if a and b else 'left' if a else 'right' if b else 'neither'
def pairrow(a,b,y):
    tag=code(a==y,b==y)
    return dict(n=1,**{k:int(k==tag) for k in ['both','left','right','neither']},equal=int(a==b))
def scopes(u):
    if u['pool']=='old':
        return ['service/'+u['s']]+(['main','stratum/'+u['stratum']] if u['s']!=ref else [])
    return groups(u)
def tabulate(data):
    counts=defaultdict(Counter)
    out=defaultdict(list)
    def bump(name,key,delta):counts[name,key].update(delta)
    for u in data.values():
        pool=u['pool']
        spec=u['fields']
        methods=u['pred']
        strata=scopes(u)
        modes=['strict','equiv']+(['A','B'] if u['s']==flight else [])
        tests=plain_pairs+(pairs if pool=='old' else [])
        results={}
        for mode in modes:
            y=fold(u['y'],spec,mode)
            forecasts={a:fold(p,spec,mode) for a,p in methods.items()}
            results[mode]={a:v==y for a,v in forecasts.items()}
            for a,p in forecasts.items():
                if u['complete']:
                    stats=obj(p,y)
                    for scope in strata:bump('summary',(pool,scope,mode,a),stats)
                if mode in ['strict','equiv']:
                    for j,info in spec.items():
                        if u['labels'][j]['status']!='ok':continue
                        row=classify(p.get(j),y.get(j),info['d'])
                        if pool=='old':
                            gs=['service/'+u['s']+'/'+j]+(['main/'+j,'main'] if u['s']!=ref else [])
                        else:gs=groups(u,j)
                        for g in gs:bump('fields',(pool,g,mode,a),row)
            if u['complete']:
                for a,b in tests:
                    stat=pairrow(forecasts[a],forecasts[b],y)
                    for scope in strata:bump('paired',(pool,scope,mode,a,b),stat)
        if not u['complete']:continue
        strict,eq=results['strict'],results['equiv']
        for a in methods:
            assert not strict[a] or eq[a]
            if u['s']==flight:
                x,z=results['A'][a],results['B'][a]
                assert not (x and z) or strict[a]
                assert not (x or z) or eq[a]
                bump('recovery',(a,),dict(n=1,strict=int(strict[a]),A_only=int(x and not strict[a]),B_only=int(z and not strict[a]),
                     joint=int(eq[a] and not (x or z)),equiv=int(eq[a])))
        if pool=='old':
            for a,b in tests:
                start,end=code(strict[a],strict[b]),code(eq[a],eq[b])
                for g in strata:bump('transition',(g,a,b),{start+'_'+end:1})
    for (n,key),c in sorted(counts.items()):
        headings={'summary':'pool scope mode arm','fields':'pool scope mode arm','paired':'pool scope mode a b',
                  'transition':'scope a b','recovery':'arm'}[n]
        z=dict(zip(headings.split(),key,strict=True))
        if n=='transition':
            states=['both','left','right','neither']
            c={i+'_'+j:c[i+'_'+j] for i in states for j in states}
        if n=='paired':c.update(net=c['left']-c['right'])
        if n=='paired':c['pp']=c['net']*100/c['n']
        if n=='summary':c['accuracy']=rate(c['correct'],c['n'])
        out[n].append(dict(**z,**c))
    for n in ['summary','paired','fields']:
        agg=defaultdict(list)
        for row in out[n]:
            if not row['scope'].startswith('service/') or row['mode'] not in ['strict','equiv']:continue
            if row['pool']=='old' and row['scope'].split('/')[1]==ref:continue
            group=(n,row['pool'],row['mode'],row.get('arm',row.get('a')),row.get('b','NA'))
            agg[group,row['scope'].split('/')[1]].append(row)
        values=defaultdict(list)
        for (key,s),ls in agg.items():
            measure='net' if n=='paired' else 'correct'
            values[key].append(sum(x[measure] for x in ls)/sum(x['n'] for x in ls))
        for (kind,pool,mode,a,b),v in values.items():
            out['macro'].append(dict(unit=kind,pool=pool,mode=mode,a=a,b=b,services=len(v),rate=mean(v)))
    return out
def verify_history(out):
    def get(s,m,a):
        x,=[r for r in out['summary'] if (r['pool'],r['scope'],r['mode'],r['arm'])==('old',s,m,a)]
        return x
    diff=[]
    for x in rows(Path('reports/012/summary.csv')):
        if x['arm'] not in arms or x['scope']=='Restaurants_2':continue
        z=get('main' if x['scope']=='main' else 'service/'+x['scope'],'strict',x['arm'])
        for field in ['correct','nonempty','nonempty_ok','n']:
            if z[field]!=int(x[field]):diff.append((x['scope'],x['arm'],field,z[field],x[field]))
    checks=[]
    def test(s,m,a,lo,hi=None,k='correct'):
        x=get(s,m,'V.'+a)[k]
        checks.append(dict(scope=s,mode=m,arm=a,metric=k,low=lo,high=hi or lo,observed=x,ok=int(lo<=x<=(hi or lo))))
    for m,n in zip(['C','S','F','LV','R','M','O'],[65,68,106,113,105,104,119]):test('main','strict',m,n)
    for g,n,expected in zip(['empty','explicit','other'],[76,28,16],[[44,65,71],[9,26,28],[15,15,14]]):
        test('stratum/'+g,'strict','C',n,k='n')
        for a,e in zip(['S','F','LV'],expected):test('stratum/'+g,'strict',a,e)
    for a,lo,hi in [('C',55,55),('S',58,58),('F',79,83),('LV',86,88)]:test('service/'+flight,'A',a,lo,hi)
    put(D/'history.json',dict(diff=diff,checks=checks))
    assert not diff and all(x['ok'] for x in checks)
    out['expectations']=checks
def main():
    from support13 import audit
    data=load()
    out=tabulate(data)
    verify_history(out)
    result=audit(data,out)
    put(V/'tables.json',out)
    put(D/'decision.json',dict(at=now(),gates=result,tables=digest(V/'tables.json'),sealed=digest(D/'seal.json')))
    print(result)
if __name__=='__main__':main()
