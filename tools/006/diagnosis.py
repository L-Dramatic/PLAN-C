"""Fixed layers, within-field ranking, pooled sensitivity and exact fractions."""
from fractions import Fraction
from collections import defaultdict,Counter
from itertools import product
from statistics import mean

def ratio(a,b):
    return float(a/b) if b else 'NA'

def rank(rows,name):
    pos=[z[name] for z in rows if z['y']]
    neg=[z[name] for z in rows if not z['y']]
    wins=sum(x>y for x,y in product(pos,neg))
    ties=sum(x==y for x,y in product(pos,neg))
    n=len(pos)*len(neg)
    # Cross-check via sorted rank sum with average ranks for exact ties.
    groups=defaultdict(Counter)
    for z in rows:groups[z[name]][z['y']]+=1
    before=total=0
    for _,freq in sorted(groups.items()):
        total+=freq[True]*(2*before+freq[False])
        before+=freq[False]
    assert 2*wins+ties==total
    return dict(win=wins,tie=ties,loss=n-wins-ties,pairs=n,auc=ratio(total,2*n))

def counts(rows):
    pos=sum(z['y'] for z in rows)
    filled=sum(z['has'] and z['y'] for z in rows)
    ok=sum(z['ok'] for z in rows)
    return dict(n=len(rows),dialogs=len({z['id'] for z in rows}),pos=pos,neg=len(rows)-pos,
        filled=filled,ok=ok,wrong=filled-ok,extra=sum(z['has'] and not z['y'] for z in rows),
        missing=pos-filled,unresolved=sum('error' in z for z in rows))

def detail(rows):
    good=[x for x in rows if 'error' not in x]
    return dict(**counts(rows),valid=len(good),equal_gap=sum(z['m']==z['gap'] for z in good),
        **{k:sum(z[k] for z in good) for k in ('overlap','shared','tie','top_tie','cross')})

def analyze(units,answers,tables):
    allrows=[]
    domains=set()
    for i,u in units.items():
        t=u['service']
        d=t.split('_')[0]
        domains.add(d)
        for f in u['fields']:
            g=answers[i]
            p=u['p']['I']
            allrows.append(dict(u['margins'][f],id=i,service=t,field=f,domain=d,
                has=f in p,y=f in g,ok=f in p and f in g and p[f]==g[f]))
    layers={'all':allrows,'miss':[x for x in allrows if x['miss']],
            'value':[x for x in allrows if x['has']]}
    layers['main']=[x for x in layers['miss'] if x['has']]
    layers['exclusive']=[x for x in layers['main'] if not x.get('shared',True)]
    for s,rows in layers.items():
        tables['layers'].append(dict(layer=s,**detail(rows)))
        for name in ['m','gap','votes']:
            good=[x for x in rows if name=='votes' or 'error' not in x]
            byfield=defaultdict(list)
            for x in good:byfield[x['service'],x['field']].append(x)
            active=[]
            values=defaultdict(list)
            # Unordered within domain. No stable field label or individual output.
            tmp=[]
            for (t,f),xs in byfield.items():
                d=t.split('_')[0]
                a=rank(xs,name)
                if a['pairs']:
                    values[d].append(Fraction(2*a['win']+a['tie'],2*a['pairs']))
                    active+=xs
                    tmp.append(dict(layer=s,score=name,domain=d,pos=sum(x['y'] for x in xs),
                        neg=sum(not x['y'] for x in xs),**a))
            tables['fields'].extend(sorted(tmp,key=lambda z:tuple(z.values())))
            for scope in ['all',*['only_'+d for d in sorted(domains)],*['drop_'+d for d in sorted(domains)]]:
                ds={d for d in domains if scope=='all' or scope=='only_'+d or
                    (scope.startswith('drop_') and scope!='drop_'+d)}
                sel=[x for x in good if x['domain'] in ds]
                comp=[x for x in active if x['domain'] in ds]
                aa=counts(comp)
                parts=[x for x in tmp if x['domain'] in ds]
                total=sum(x['pairs'] for x in parts)
                won=sum(x['win'] for x in parts)
                tie=sum(x['tie'] for x in parts)
                avg=[mean(values[d]) for d in sorted(ds) if values[d]]
                raw=rank(sel,name)
                tables['auc'].append(dict(layer=s,score=name,scope=scope,n=len(sel),
                    dialogs=len({x['id'] for x in sel}),pos=sum(x['y'] for x in sel),
                    comparable=aa['n'],c_dialogs=aa['dialogs'],c_pos=aa['pos'],c_neg=aa['neg'],
                    fields=len(parts),domains=len(avg),win=won,tie=tie,loss=total-won-tie,pairs=total,
                    macro=float(mean(avg)) if avg else 'NA',weighted=ratio(2*won+tie,2*total),
                    **{'pooled_'+k:v for k,v in raw.items()}))
