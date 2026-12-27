"""Predeclared dialogue-level summaries and paired resampling."""
from pathlib import Path
import sys,random
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths import *
from evaluate import errors,groups,compare,rates,deletion
excluded={'Homes_1','Hotels_2'}
controls=['L4.BA','I.g','AB.g','BA.field','BA.avg','BA.pos','BA.joint']
def core(a):
    if a=='E':return a
    return a.split('.')[-1] if a.startswith('L4.') else a.split('.')[0]
def subsets(rows):
    yield from groups(rows)
    yield 'reduced',[r for r in rows if r['service'] not in excluded]
def summarize(rows,out):
    arms=sorted(rows[0]['out'])
    contrasts=[('BA.g',x) for x in arms if x!='BA.g']+[('AB.g',x) for x in ['L4.AB','AB.pos','AB.key','AB.field']]+[('BA.field','BA.joint')]
    macro=defaultdict(list)
    for h,sub in subsets(rows):
        for name in arms+['true.I','true.AB','true.BA']:
            c=Counter()
            for u in sub:
                y=u['gold']
                oracle=name.startswith('true.')
                base=u['out'][name[5:] if oracle else core(name)]
                p={k:v for k,v in base.items() if k in y} if oracle else u['out'][name]
                c.update(errors(p,y))
                c.update(deletion(base,p,y))
                c.update(raw_extra=len(base.keys()-y.keys()),raw_ok=sum(base[k]==y[k] for k in base.keys()&y.keys()),
                         raw_wrong=sum(base[k]!=y[k] for k in base.keys()&y.keys()))
            den=dict(rates,removed_extra='raw_extra',removed_ok='raw_ok',removed_wrong='raw_wrong',kept_wrong='raw_wrong')
            if not sub:
                c=Counter(dict.fromkeys([*errors({},{}),*deletion({},{},{}),'raw_extra','raw_ok','raw_wrong'],0))
            out['oracle' if name.startswith('true.') else 'summary'].append(dict(scope=h,arm=name,**c,
                 **{k+'_rate':ratio(c[k],c[d]) for k,d in den.items()}))
            if h.startswith('d_') and not name.startswith('true.'):
                for k,d in den.items():
                    l=macro['arm',name,k]
                    if c[d]:l.append(c[k]/c[d])
        for a,b in contrasts:
            c=Counter(dict.fromkeys(compare({},{},{}),0))
            for u in sub:c.update(compare(u['out'][a],u['out'][b],u['gold']))
            c['net']=c['left']-c['right']
            out['paired'].append(dict(scope=h,a=a,b=b,n=len(sub),**c,pp=ratio(100*c['net'],len(sub))))
            if h.startswith('d_'):
                for k,v in c.items():macro[a,b,k].append(v/len(sub))
    for (a,b,k),ls in macro.items():out['macro'].append(dict(a=a,b=b,metric=k,domains=len(ls),rate=mean(ls) if ls else 'NA'))
    for name in arms:
        c=Counter(calls=0,inputs=0,generated=0)
        needed=c.copy()
        for u in rows:
            if name=='E':continue
            v=u['cost'][core(name)]
            c.update(v)
            if not (name.startswith('L4.') and not u['lex']):needed.update(v)
        out['cost'].append(dict(arm=name,**c,**{'needed_'+k:v for k,v in needed.items()},skipped=c['calls']-needed['calls']))
    for name in arms:
        if '.' not in name or name.startswith('L4.'):continue
        base=core(name)+'.g'
        opened=closed=0
        for u in rows:
            a,b=[u['out'][z].keys() for z in [name,base]]
            opened+=len(a-b)
            closed+=len(b-a)
        out['changes'].append(dict(arm=name,base=base,opened=opened,closed=closed,changed=opened+closed))
    for n in ['I','BA','AB']:
        c=Counter()
        for u in rows:
            c['cross']+=u[n]['cross']
            for k,s in u[n]['score'].items():
                c.update(n=1,strings=int(s['has']),no_step=int(s['steps']==0),empty_score=int(s['g'] is None),
                         tie=int(s['tie']),mtie=int(s['mtie']),shared=int(s['shared']),overlap=int(s['overlap']),
                         gm=int(s['has'] and s['g']==s['m']),sm=int(s['s']==s['m']))
            c['simultaneous']+=int(n!='I' and len({z['i'] for z in u[n]['score'].values()})==1)
        out['decision_checks'].append(dict(arm=n,**c))

def resample(rows,out,mech):
    ids=controls+['reduced']+(['Dg','D0'] if mech else [])
    blocks=[]
    for t in sorted({u['service'] for u in rows}):
        block=[]
        for u in sorted((v for v in rows if v['service']==t),key=lambda x:x['id']):
            ok=lambda a:int(u['out'][a]==u['gold'])
            vals=[ok('BA.g')-ok(a) for a in controls]
            vals.append(vals[0]*int(t not in excluded))
            if mech:vals.extend([u['Dg'],u['D0']])
            block.append(vals)
        assert len(block)==20
        for name,ls in zip(ids,zip(*block),strict=True):
            if name=='reduced' and t in excluded:continue
            for v,n in sorted(Counter(ls).items()):out['increments'].append(dict(test=name,service=t,value=v,count=n))
        blocks.append(block)
    rng=random.Random(9)
    reps=[]
    for _ in range(10000):
        draw=[b[rng.randrange(20)] for b in blocks for _ in range(20)]
        reps.append(tuple(map(sum,zip(*draw))))
    for n,values in zip(ids,zip(*reps),strict=True):
        x=sorted(values)
        out['bootstrap'].append(dict(test=n,n=len(x),low=x[249],high=x[9749]))
        for v,m in sorted(Counter(x).items()):out['histogram'].append(dict(test=n,value=v,count=m))
