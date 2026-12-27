"""Object-level pairing, overlap accounting, path comparisons, service-first optima."""
from collections import Counter,defaultdict
from itertools import combinations
from statistics import mean
from rules import *

def compare(rows,x,y):
    c=Counter(dict(both=0,left=0,right=0,neither=0,equal=0))
    for u,g in rows:
        a,b=[u['out'][k][0] for k in (x,y)]
        c[['neither','left','right','both'][int(a==g)+2*int(b==g)]]+=1
        c['equal']+=a==b
    return dict(n=len(rows),**c,net=c['left']-c['right'])

def scopes(data):
    yield 'all',data
    yield 'empty',[x for x in data if not x[1]]
    yield 'nonempty',[x for x in data if x[1]]
    for d in sorted({u['service'].split('_')[0] for u,g in data}):
        for yes in [True,False]:
            yield ('only_' if yes else 'drop_')+d,[r for r in data if r[0]['service'].startswith(d+'_')==yes]

def total(data,arm):
    c=Counter()
    src=arm.split('.')[0] if '.' in arm else None
    for u,g in data:
        y,calls0,calls1=u['out'][arm]
        c.update(n=1,correct=int(y==g),keys=int(y.keys()==g.keys()),same_wrong=int(y.keys()==g.keys() and y!=g),
            requested=len(g),absent=2-len(g),miss=len(g.keys()-y.keys()),extra=len(y.keys()-g.keys()),
            supplied=len(g.keys()&y.keys()),wrong=sum(g[k]!=y[k] for k in g.keys()&y.keys()),
            calls=calls0,skip=calls1)
        if src:
            K=set(u['keys'][src])
            c.update(K_ok=int(K==g.keys()),off_K=int(K!=y.keys()),K_ok_value_wrong=int(K==g.keys()==y.keys() and y!=g),
                K_ok_changed=int(K==g.keys()!=y.keys()),K_bad_fixed=int(K!=g.keys() and y==g),
                deletion_fix=int(K>g.keys() and y==g),K_bad_keys_fixed=int(K!=g.keys()==y.keys()))
    if not src:
        for k in 'K_ok off_K K_ok_value_wrong K_ok_changed K_bad_fixed deletion_fix K_bad_keys_fixed'.split():c[k]='NA'
    return dict(c)

def analyze(units,answers,tables):
    data=[(u,answers[i]) for i,u in units.items()]
    for k in KEYS:
        a=Counter(shape(u['fields'],u['keys'][k]) for u,g in data)
        tables['recognition'].append(dict(source=k,n=len(data),**{s:a[s] for s in ['empty','A','B','AB']},
            exact=sum(set(u['keys'][k])==g.keys() for u,g in data)))
    arms=sorted(data[0][0]['out'])
    pairs=[*combinations(['L4.'+x for x in ROUTES],2),
           ('N.Ps','N-AB'),('Dn','N-AB'),('N.Ps','Dn'),('I.Ps','I')]
    pairs+=[('L4.Ps','L4.'+x) for x in ('Dmap',)]
    for a,b in combinations(arms,2):
        if all(u['out'][a][0]==u['out'][b][0] for u,g in data):
            tables['equivalent'].append(dict(a=a,b=b,n=len(data)))
    for scope,rows in scopes(data):
        for a in arms:tables['summary'].append(dict(scope=scope,arm=a,**total(rows,a)))
        for a,b in pairs:tables['pairs'].append(dict(scope=scope,a=a,b=b,**compare(rows,a,b)))
    for a,b in pairs:
        parts=[r for r in tables['pairs'] if r['scope'].startswith('only_') and r['a']==a and r['b']==b]
        tables['macro'].append(dict(a=a,b=b,domains=len(parts),
            **{k:mean(z[k]/z['n'] for z in parts) for k in 'both left right neither equal net'.split()}))
    # Detached oracle. Only keys are passed to the router. Never used in C or score layers.
    oracle=[]
    for u,g in data:
        K=list(g)
        oracle.append((dict(u,keys={'oracle':K},out={'oracle.'+k:v for k,v in
            route(u['fields'],u['p'],K,'oracle')}),g))
    labels=list(oracle[0][0]['out'])
    for scope,rows in scopes(oracle):
        for a in labels:tables['oracle'].append(dict(scope=scope,arm=a,**total(rows,a)))
        for a,b in combinations(labels,2):
            tables['oracle_pairs'].append(dict(scope=scope,a=a,b=b,**compare(rows,a,b)))
    for j,fixed in [('P',P),('Q',Q)]:
        names=[j+'-'+x for x in [*fixed,'U']]
        services=sorted({u['service'] for u,g in data})
        by={t:[x for x in data if x[0]['service']==t] for t in services}
        for t,rows in by.items():
            for a in names:
                c=Counter(shape(u['fields'],u['p'][a]) for u,g in rows)
                tables['shapes'].append(dict(service=t,arm=a,n=len(rows),
                    **{s:c[s] for s in ['empty','A','B','AB']},modal=max(c.values()),types=len(c)))
        def match(rows,pick):
            c=Counter()
            for u,g in rows:
                x,y=pick(u)
                a,b=u['p'][names[x]],u['p'][names[y]]
                c.update(n=1,keys=int(a.keys()==b.keys()),objects=int(a==b),
                         paths=int(u['paths'][j][x]==u['paths'][j][y]),
                         correctness=int((a==g)==(b==g)),left=int(a==g),right=int(b==g))
            return dict(c)
        for x,y in combinations(range(len(names)),2):
            tables['agreement'].append(dict(a=names[x],b=names[y],**match(data,lambda u:(x,y))))
        for m in range(1,1<<len(fixed)):
            y=representative(j,m)
            for t,rows in [('all',data),*by.items()]:
                tables['masks'].append(dict(group=j,mask=m,rep=names[y],service=t,
                    **match(rows,lambda u:(u['sel'][j][m-1],y))))
        for scope in ('all','nonempty'):
            for t,rows in by.items():
                xs=[(u,g) for u,g in rows if scope=='all' or g]
                if not xs:continue
                cols=[sum(u['p'][names[u['sel'][j][i]]]==g for u,g in xs)
                      for i in range((1<<len(fixed))-1)]
                ctrl=[sum(u['p'][a]==g for u,g in xs) for a in C]
                for a,k in [('mask'+str(i+1),v) for i,v in enumerate(cols)]+list(zip(C,ctrl)):
                    tables['optima'].append(dict(scope=scope,group=j,service=t,arm=a,n=len(xs),correct=k))
                hits=[(any(u['p'][a]==g for a in names[:-1]),any(u['p'][a]==g for a in C),
                       u['p']['P-ARB']==g,shape(u['fields'],g)) for u,g in xs]
                O=sum(h for h,*_ in hits)
                W=[(z,s) for h,b,z,s in hits if h and not b]
                F,B=max(cols),max(ctrl)
                tables['diagnostics'].append(dict(scope=scope,group=j,service=t,n=len(xs),O=O,F=F,B=B,
                    G=O-max(F,B),W=len(W),Wplus=sum(not z for z,s in W),
                    W_only_B=sum(s=='B' for z,s in W),both=sum(h and b for h,b,z,s in hits),
                    reverse=sum(not h and b for h,b,z,s in hits),neither=sum(not h and not b for h,b,z,s in hits)))
