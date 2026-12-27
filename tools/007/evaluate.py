"""Locked scoring and descriptive intervals. Only aggregate exports."""
import json,csv,hashlib,sys,random,time
from pathlib import Path
from collections import Counter,defaultdict
from fractions import Fraction
from statistics import mean
from itertools import product
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'005'),str(here.parent/'006')]
from predict import deploy
from diagnosis import rank
def read(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ratio(n,d):return n/d if d else 'NA'
def errors(p,y):
    shared=p.keys()&y.keys()
    return dict(n=1,correct=int(p==y),keys=int(p.keys()==y.keys()),same_wrong=int(p!=y and p.keys()==y.keys()),
        requested=len(y),absent=2-len(y),extra=len(p.keys()-y.keys()),missing=len(y.keys()-p.keys()),
        supplied=len(shared),wrong=sum(p[k]!=y[k] for k in shared),
        empty=int(not y),false_empty=int(not y and bool(p)),nonempty=int(bool(y)),nonempty_ok=int(bool(y) and y==p))
rates={'correct':'n','keys':'n','same_wrong':'n','false_empty':'empty','nonempty_ok':'nonempty',
       'extra':'absent','missing':'requested','wrong':'supplied'}
def deletion(base,p,y):
    assert all(base[k]==v for k,v in p.items())
    lost=base.keys()-p.keys()
    return dict(removed_extra=len(lost-y.keys()),removed_ok=sum(base[k]==y[k] for k in lost&y.keys()),
        removed_wrong=sum(base[k]!=y[k] for k in lost&y.keys()),kept_extra=len(p.keys()-y.keys()),
        kept_wrong=sum(p[k]!=y[k] for k in p.keys()&y.keys()))
def origin(a):
    if a=='E':return 'E'
    if 'N-BA' in a:return 'N-BA'
    if a.startswith('X.'):return 'X.I'
    return 'I'
def groups(rows):
    yield 'all',rows
    for s in sorted({z['service'] for z in rows}):yield 's_'+s,[z for z in rows if z['service']==s]
    for d in sorted({z['domain'] for z in rows}):
        yield 'd_'+d,[z for z in rows if z['domain']==d]
        yield 'drop_'+d,[z for z in rows if z['domain']!=d]
    for m in [0,1]:yield ['empty','nonempty'][m],[z for z in rows if bool(z['gold'])==m]
def compare(a,b,y):
    return dict(both=int(a==y==b),left=int(a==y!=b),right=int(b==y!=a),neither=int(a!=y and b!=y),equal=int(a==b))
def scoring(rows,tables):
    arms=sorted(rows[0]['pred'])
    pairs=[('g',a) for a in arms if a!='g']+[('X.g',a) for a in ['X.I','X.L4.I','X.b','g']]
    macro=defaultdict(list)
    for h,items in groups(rows):
        for a in arms+['oracle.I','oracle.N-BA','oracle.X.I']:
            z=Counter()
            cut=Counter()
            for u in items:
                p=u['pred']
                y=u['gold']
                if a.startswith('oracle.'):
                    base=p[a[7:]]
                    obj={k:v for k,v in base.items() if k in y}
                else:
                    obj=p[a]
                    base=p[origin(a)]
                z.update(errors(obj,y))
                cut.update(deletion(base,obj,y))
            rec=dict(scope=h,arm=a,**z,**{k+'_rate':ratio(z[k],z[d]) for k,d in rates.items()})
            if a.startswith('oracle.'):tables['oracle'].append(rec)
            else:
                tables['summary'].append(rec)
                tables['deletion'].append(dict(scope=h,arm=a,n=len(items),**cut))
                if h.startswith('d_'):
                    for k,d in rates.items():
                        if z[d]:macro['metric',a,k].append(z[k]/z[d])
        for a,b in pairs:
            z=Counter()
            for u in items:z.update(compare(u['pred'][a],u['pred'][b],u['gold']))
            n=len(items)
            tables['paired'].append(dict(scope=h,a=a,b=b,n=n,**z,net=z['left']-z['right'],pp=100*(z['left']-z['right'])/n))
            if h.startswith('d_'):
                for k,x in dict(z,net=z['left']-z['right']).items():macro[a,b,k].append(x/n)
    for (a,b,k),v in macro.items():tables['macro'].append(dict(a=a,b=b,metric=k,domains=len(v),rate=mean(v)))
    for arm in arms:
        calls=0 if arm=='E' else 1 if 'N-BA' in arm else 2
        skip=sum(not z['L4'] for z in rows)*calls if 'L4.' in arm else 0
        tables['calls'].append(dict(arm=arm,nominal=calls*len(rows),skippable=skip,needed=calls*len(rows)-skip))

def bootstrap(rows,tables):
    rng=random.Random(7)
    others=['L4.I','L4.N-BA','I','b']
    blocks=[]
    for t in sorted({x['service'] for x in rows}):
        sub=sorted((u for u in rows if u['service']==t),key=lambda z:z['key'])
        assert len(sub)==32
        blocks.append([tuple(int(u['pred']['g']==u['gold'])-int(u['pred'][a]==u['gold']) for a in others) for u in sub])
    reps=[]
    for _ in range(10000):
        z=[s[rng.randrange(32)] for s in blocks for _ in range(32)]
        reps.append(tuple(map(sum,zip(*z))))
    for a,series in zip(others,zip(*reps)):
        xs=sorted(series)
        hist=Counter(series)
        for x,v in sorted(hist.items()):tables['bootstrap_hist'].append(dict(b=a,net=x,reps=v))
        tables['bootstrap'].append(dict(b=a,reps=len(xs),low=xs[249],high=xs[9749],low_pp=100*xs[249]/224,high_pp=100*xs[9749]/224))

def diagnostic(rows,tables):
    for cond in ['','X.']:
        data=[]
        for u in rows:
            for k in u['fields']:
                g=u['gold']
                p=u['pred'][cond+'I']
                x=u['scores'][cond+'I'][k]
                assert x['has']==(k in p)
                data.append(dict(x,key=u['key'],t=u['service'],k=k,miss=k not in u['L4'],
                   present=k in g,correct=k in g and k in p and p[k]==g[k]))
        for layer in ('all','value','miss'):
            xs=[x for x in data if layer=='all' or x['has'] and (layer=='value' or x['miss'])]
            for target in (['present'] if layer=='all' else ['present','correct']):
                for score in (['m','signed'] if layer=='all' else ['g','m','b']):
                    meta=dict(condition=cond+'I',layer=layer,target=target,score=score)
                    bins=defaultdict(list)
                    yy=[dict(z,y=z[target]) for z in xs]
                    for z in yy:bins[z['t'],z['k']].append(z)
                    valid=[]
                    dom=defaultdict(list)
                    stats=[]
                    for (t,k),items in bins.items():
                        a=rank(items,score)
                        if not a['pairs']:continue
                        pos=sum(x['y'] for x in items)
                        valid.extend(items)
                        d=t.split('_')[0]
                        dom[d].append(Fraction(2*a['win']+a['tie'],2*a['pairs']))
                        stats.append(dict(**meta,domain=d,pos=pos,neg=len(items)-pos,**a))
                    tables['field_auc'].extend(sorted(stats,key=lambda x:tuple(x.values())))
                    c=Counter()
                    for v in stats:c.update({k:v[k] for k in ['win','tie','loss','pairs']})
                    pooled=rank(yy,score)
                    tables['auc'].append(dict(**meta,n=len(yy),dialogs=len({x['key'] for x in yy}),
                        pos=sum(x['y'] for x in yy),neg=sum(not x['y'] for x in yy),
                        c_pos=sum(x['y'] for x in valid),c_neg=sum(not x['y'] for x in valid),
                        c_dialogs=len({x['key'] for x in valid}),fields=len(stats),domains=len(dom),
                        **{k:c[k] for k in ['win','tie','loss','pairs']},
                        macro=float(mean(mean(v) for v in dom.values())) if dom else 'NA',
                        weighted=ratio(2*c['win']+c['tie'],2*c['pairs']),
                        **{'pooled_'+k:v for k,v in pooled.items()}))

def boundary(rows,tables):
    c=Counter()
    stat=defaultdict(Counter)
    histories=defaultdict(Counter)
    decisions=defaultdict(Counter)
    for u in rows:
        p=u['pred']
        y=u['gold']
        for k in u['fields']:
            diff=u['diff'][k]
            c.update(n=1,common_histories=diff['histories'],set_changes=diff['changes'],
                     changed_sets=int(diff['first'] is not None),winner_changes=int(diff['split'] is not None))
            for x in ('first','split'):histories[x][str(diff[x])]+=1
            left,right=p['I'].get(k),p['X.I'].get(k)
            same=left is not None and left==right
            event=('same_value' if same else 'different_value' if left!=None and right!=None else
                   'became_null' if left!=None else 'became_string' if right!=None else 'both_null')
            c[event]+=1
            for pre in ('','X.'):
                z=u['scores'][pre+'I'][k]
                a=stat[pre+'I']
                a.update(n=1,positive=int(z['has']),cross=int(z['cross']),overlap=int(z['overlap']),
                         shared=int(z['shared']),tie=int(z['tie']),m_tie=int(z['m_tie']),
                         equal_m_g=int(z['has'] and z['m']==z['g']),equal_signed=int(z['m']==z['signed']),
                         equal_b_g=int(z['has'] and z['b']==z['g']),unresolved=0)
                histories[pre+'step'][str(z['i'])]+=1
                histories[pre+'byte'][str(z['p'])]+=1
                for s in ('m','b'):
                    a['decision_g_'+s]+=int((k in p[pre+'g'])!=(k in p[pre+s]))
            for s in ('g','b','m'):
                for group in ['all']+(['same_value'] if same else []):
                    x=decisions[s,group]
                    a=k in p[s]
                    b=k in p['X.'+s]
                    x.update(n=1,both=int(a and b),left=int(a and not b),right=int(b and not a),neither=int(not a and not b))
                    for tag,raw,keep in [('orig',left,a),('forced',right,b)]:
                        removed=raw is not None and not keep
                        x[tag+'_extra']+=int(removed and k not in y)
                        x[tag+'_ok']+=int(removed and raw==y.get(k))
                        x[tag+'_wrong']+=int(removed and k in y and raw!=y[k])
    tables['changes'].append({k:c[k] for k in 'n common_histories set_changes changed_sets winner_changes same_value different_value became_null became_string both_null'.split()})
    for k,v in stat.items():tables['boundary'].append(dict(condition=k,**v))
    for (s,g),v in decisions.items():tables['flips'].append(dict(score=s,scope=g,**v))
    for k,h in histories.items():
        for i,n in sorted(h.items()):tables['positions'].append(dict(metric=k,position=i,n=n))

def main(w):
    d=w/'private'
    seal=read(d/'seal.json')
    assert all(digest(w/n)==h for n,h in seal['files'].items())
    units=read(d/'units.json')
    fits=read(d/'fitted.json')
    assert all(digest(w/n)==h for n,h in read(d/'sample.json').items())
    gold=read(d/'gold.json')
    assert len(gold)==224 and units.keys()==gold.keys()
    rows=[]
    labels=[g['answer'] for g in gold.values()]
    random.Random(7).shuffle(labels)
    assert labels!=[g['answer'] for g in gold.values()]
    def attach(u,y):
        p=u['pred']
        z=deploy({a:p[a] for a in ['I','X.I','N-BA']},u['scores'],u['L4'],fits['rate'][u['service']],fits['fits'])
        return z,u['scores'],y
    for (key,u),alt in zip(units.items(),labels,strict=True):
        y=gold[key]['answer']
        assert attach(u,y)[:2]==attach(u,alt)[:2]==(u['pred'],u['scores'])
        assert all(k in u['fields'] for k in y)
        rows.append(dict(u,gold=y,key=key,domain=u['service'].split('_')[0]))
    tables=defaultdict(list)
    scoring(rows,tables)
    bootstrap(rows,tables)
    diagnostic(rows,tables)
    boundary(rows,tables)
    cost=Counter()
    for u in rows:cost.update(u['cost'])
    tables['compute'].append(dict(cost,seconds=sum(u['seconds'] for u in rows),peak_kib=max(u['peak'] for u in rows),
                               **{j:sum(u['times'][j] for u in rows) for j in ['IA','IB','N']}))
    for name,data in tables.items():
        with (w/'public/reports/007'/(name+'.csv')).open('x',newline='') as h:
            f=csv.DictWriter(h,list(data[0]),lineterminator='\n')
            f.writeheader()
            f.writerows(data)
    print('scored',len(rows),len(tables))

if __name__=='__main__':
    assert __debug__
    main(Path(sys.argv[1]))
