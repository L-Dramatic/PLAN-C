"""Additional post-freeze, read-only validation. No changes to choices, inputs or fitting."""
from fixed import *
from fractions import Fraction
def verify():
    seal=read(D/'seal.json')
    assert digest(D/'forward.json')==digest(D/'reverse.json')==seal['forecast']
    assert digest(D/'tables.json')==read(D/'decision.json')['tables']
    tables=read(D/'tables.json')
    current=read(D/'reverse.json')['units']
    mapping=read(V/'mapping.json')
    labels=read(V/'gold.json')
    allrows=defaultdict(list)
    for k in sorted(mapping):
        t=mapping[k]['service']
        u=current.get(mapping[k]['key'],dict(paths={}))
        y={i:labels[k]['answer'].get(j) for i,j in zip('AB',original[t][1:])}
        rec={'y':y}
        for o,z in u['paths'].items():
            if o in ['IA','IB']:continue
            for n,p in z['pred'].items():rec[o+'.'+n]={j:p.get(j) for j in 'AB'}
            rec[o+'.O']={j:z['p'].get(j) if y[j]!=None else None for j in 'AB'}
        allrows[t].append(rec)
        if t in primary:allrows['main'].append(rec)
    matches=0
    for r in tables['summary']:
        xs=allrows[r['scope']]
        key=r['arm']
        score=Counter()
        for u in xs:
            p,y=u[key],u['y']
            null=all(v==None for v in y.values())
            keys=all((p[j]==None)==(y[j]==None) for j in 'AB')
            score.update(n=1,correct=int(p==y),keys=int(keys),same_wrong=int(keys and p!=y),
                nonempty_ok=int(not null and p==y),nonempty=int(not null),empty=int(null),false_empty=int(null and p!=y))
            for j in 'AB':
                left=p[j]!=None
                right=y[j]!=None
                score.update(extra=int(left and not right),absent=int(not right),missing=int(right and not left),
                    supplied=int(left and right),wrong=int(left and right and p[j]!=y[j]),requested=int(right))
        assert all(r[k]==v for k,v in score.items())
        matches+=len(score)
    for r in tables['paired']:
        z=Counter()
        for u in allrows[r['scope']]:
            if r['stratum']!='all' and any(x!=None for x in u['y'].values())!=(r['stratum']=='nonempty'):continue
            p,q=u[r['a']],u[r['b']]
            z[['neither','left','right','both'][int(p==u['y'])+2*int(q==u['y'])]]+=1
            z['equal']+=int(p==q)
        for j in ['neither','left','right','both','equal']:assert z[j]==r[j]
        matches+=5
    for r in tables['risk']:
        prefix=r['order']+'.'
        counts=Counter()
        for u in allrows[r['scope']]:
            B=u['y']['B']
            G,C=[u[prefix+x]['B'] for x in 'GC']
            counts.update(R=int(B!=None and B==G),L=int(B!=None and B==G and B!=C),
                net=int(u[prefix+'C']==u['y'])-int(u[prefix+'G']==u['y']),
                deleted_extra=int(G!=None and C==None and B==None),deleted_wrong=int(G!=None and C==None and B!=None and B!=G))
        assert all(v==r[k] for k,v in counts.items())
        matches+=len(counts)
    g=read(D/'decision.json')['gates']
    for o in ['BA','V']:
        if g[o]=='incomplete':continue
        sufficient=True
        R0=L0=net=0
        good=True
        for t in primary:
            xs=allrows[t]
            G=o+'.G'
            c=o+'.C'
            required=[u for u in xs if u['y']['B']!=None]
            ok=[u for u in required if u[G]['B']==u['y']['B']]
            R0+=len(ok)
            L0+=sum(u[c]['B']!=u['y']['B'] for u in ok)
            sufficient&=len(xs)>=15 and 3<=len(required)<=len(xs)-5 and len(ok)>=3
            wins=[int(u[c]==u['y'])-int(u[G]==u['y']) for u in xs]
            net+=sum(wins)
            good&=sum(wins)>0 and sum(x for x,u in zip(wins,xs) if any(v!=None for v in u['y'].values()))>=0
        if o=='BA':good&=net>=max(3,math.ceil(Fraction(len(allrows['main']),25)))
        assert g[o]==('insufficient' if not sufficient or R0<10 else 'pass' if good and L0==0 else 'fail')
    print(json.dumps(dict(checked=matches,errors=0,primary=g['BA'],variant=g['V'])))
if __name__=='__main__':
    assert __debug__
    verify()
