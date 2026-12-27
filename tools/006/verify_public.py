"""Recompute aggregate comparisons with no private inputs and no prior executable."""
import csv,json,hashlib,itertools,sys
from pathlib import Path
from collections import Counter,defaultdict
from fractions import Fraction as F
from statistics import mean

root=Path(__file__).resolve().parents[2]
R=root/'reports/006'
def rows(name):
    with (R/(name+'.csv')).open(encoding='utf8') as f:
        return [{k:int(v) if v.lstrip('-').isdigit() else v for k,v in r.items()}
                for r in csv.DictReader(f)]
def near(x,y):assert (x=='NA' and y is None) or (x!='NA' and abs(float(x)-y)<1e-14)
def auc(r,prefix=''):
    w,t,l,n=[r[prefix+x] for x in ['win','tie','loss','pairs']]
    assert w+t+l==n and min(w,t,l)>=0
    return F(2*w+t,2*n) if n else None

def verify():
    assert __debug__
    if (R/'FILES.csv').exists():
        for x in rows('FILES'):
            p=root/x['path']
            assert p.resolve().is_relative_to(root)
            b=p.read_bytes().replace(b'\r\n',b'\n')
            assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256']
    checks=json.loads((R/'checks.json').read_bytes())
    lock=json.loads((R/'lock.json').read_bytes())
    for name,h in lock['code'].items():
        assert hashlib.sha256((root/'tools/006'/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h
    summary={}
    result={}
    for file in ['summary','oracle']:
        data=rows(file)
        score={(x['scope'],x['arm']):x for x in data}
        assert len(score)==len(data)
        summary.update(score)
        for (s,a),x in score.items():
            assert x['correct']+x['same_wrong']==x['keys']
            assert x['requested']+x['absent']==2*x['n'] and x['requested']==x['miss']+x['supplied']
            assert x['calls']>=x['skip']>=0
            if x['K_ok']!='NA':
                assert x['correct']==x['K_ok']-x['K_ok_changed']-x['K_ok_value_wrong']+x['K_bad_fixed']
            if s!='all':continue
            ds=[k for k,b in score if b==a and k.startswith('only_')]
            for col,v in x.items():
                if type(v)!=int:continue
                assert v==sum(score[k,a][col] for k in ds)==score['empty',a][col]+score['nonempty',a][col]
                for k in ds:assert v==score[k,a][col]+score[k.replace('only_','drop_'),a][col]
        result[file]={a:x['correct'] for (s,a),x in score.items() if s=='all'}
        pairs=rows('pairs' if file=='summary' else 'oracle_pairs')
        p={(x['scope'],x['a'],x['b']):x for x in pairs}
        assert len(pairs)==len(p)
        for (s,a,b),x in p.items():
            assert x['both']+x['left']==score[s,a]['correct']
            assert x['both']+x['right']==score[s,b]['correct']
            assert x['net']==x['left']-x['right']
            assert x['both']<=x['equal']<=x['both']+x['neither']
            assert x['both']+x['neither']+x['left']+x['right']==x['n']==score[s,a]['n']
            if s!='all':continue
            for k in 'both left right neither equal net'.split():
                assert x[k]==sum(p[d,a,b][k] for d in ds)==p['empty',a,b][k]+p['nonempty',a,b][k]
                for d in ds:assert x[k]==p[d,a,b][k]+p[d.replace('only_','drop_'),a,b][k]
        if file=='summary':
            for x in rows('macro'):
                a,b=x['a'],x['b']
                for k in 'both left right neither equal net'.split():
                    near(x[k],mean(F(p[d,a,b][k],p[d,a,b]['n']) for d in ds))
            result['cover']={a:p['all','L4.Ps','L4.'+a]['left']==0 for a in ['N-BA','I']}
    for x in rows('recognition'):
        assert x['empty']+x['A']+x['B']+x['AB']==x['n']
        assert summary['all',x['source']+'.Ps']['K_ok']==x['exact']
    for x in rows('shapes'):
        ns=[x[s] for s in ['empty','A','B','AB']]
        assert max(ns)==x['modal'] and sum(ns)==x['n'] and sum(n>0 for n in ns)==x['types']
    opts=defaultdict(dict)
    for x in rows('optima'):opts[x['scope'],x['group'],x['service']][x['arm']]=x['correct']
    totals=defaultdict(Counter)
    domain=defaultdict(Counter)
    for x in rows('diagnostics'):
        s,j,t=x['scope'],x['group'],x['service']
        z=opts[s,j,t]
        masks=[v for a,v in z.items() if a.startswith('mask')]
        ctrl=[v for a,v in z.items() if not a.startswith('mask')]
        assert len(masks)==(63 if j=='P' else 3) and len(ctrl)==16
        O=x['both']+x['W']
        assert O+x['neither']+x['reverse']==x['n'] and x['Wplus']<=x['W']
        assert (O,max(masks),max(ctrl),O-max(z.values()))==(x['O'],x['F'],x['B'],x['G'])
        totals[s+j].update({k:x[k] for k in 'n O F B G W Wplus W_only_B'.split()})
        domain[s+j][t.split('_')[0]]+=x['G']
    result['diagnostics']={k:dict(v,drop={d:v['G']-g for d,g in domain[k].items()}) for k,v in totals.items()}
    for x in rows('agreement')+rows('masks'):
        assert 0<=x['paths']<=x['objects']<=min(x['keys'],x['correctness'])<=x['n']
    ms=rows('masks')
    for j in 'PQ':
        parts=[x for x in ms if x['group']==j and x['service']!='all']
        for x in parts:
            m=x['mask']
            rep=('AB' if m%2 else 'BA') if j=='Q' else next(o for i,o in
                [(0,'RAB'),(1,'RBA'),(4,'RBA'),(2,'ARB'),(3,'ABR'),(5,'ABR')] if (m>>i)&1)
            z=opts['all',j,x['service']]
            assert x['rep']==j+'-'+rep and x['left']==z['mask'+str(m)]
            i=('RAB RBA ARB ABR BRA BAR' if j=='P' else 'AB BA').split().index(rep)
            assert x['right']==z['mask'+str(2**i)]
        for x in ms:
            if x['group']==j and x['service']=='all':
                for k in 'n keys objects paths correctness left right'.split():
                    assert x[k]==sum(z[k] for z in parts if z['mask']==x['mask'])
        result['mismatch_'+j]={k:sum(x['n']-x[k] for x in parts) for k in 'keys objects paths correctness'.split()}
    layers={x['layer']:x for x in rows('layers')}
    fields=rows('fields')
    groups=rows('auc')
    for s,x in layers.items():
        assert x['n']==x['pos']+x['neg']==x['valid']+x['unresolved']
        assert x['filled']==x['ok']+x['wrong']==x['pos']-x['missing']
    assert layers['all']['n']==2*checks['dialogs'] and layers['all']['pos']==checks['given']
    diag={}
    for r in groups:
        s,k,h=r['layer'],r['score'],r['scope']
        xs=[x for x in fields if x['layer']==s and x['score']==k and
            (h=='all' or h=='only_'+x['domain'] or h.startswith('drop_') and h!='drop_'+x['domain'])]
        means=defaultdict(list)
        for x in xs:
            assert x['pairs']==x['pos']*x['neg']>0
            val=auc(x)
            near(x['auc'],val)
            means[x['domain']].append(val)
        for c in 'win tie loss pairs pos neg'.split():
            assert sum(x[c] for x in xs)==r[('c_' if c in ('pos','neg') else '')+c]
        assert r['fields']==len(xs) and r['domains']==len(means)
        assert r['comparable']==r['c_pos']+r['c_neg']<=r['n']
        assert r['pooled_pairs']==r['pos']*(r['n']-r['pos'])
        near(r['pooled_auc'],auc(r,'pooled_'))
        near(r['weighted'],auc(r))
        a=mean(mean(v) for v in means.values()) if means else None
        near(r['macro'],a)
        if h=='all':
            assert r['n']==layers[s]['n' if k=='votes' else 'valid']
            diag[s+'/'+k]=str(a) if a is not None else 'NA'
        if (s,k,h)==('main','m','all'):
            ok=r['c_pos']>=12 and r['c_neg']>=12 and len(xs)>=4 and len(means)>=3 and not layers['all']['unresolved']
            vals=list(map(mean,means.values()))
            passed=ok and a>=F(65,100) and sum(v>F(1,2) for v in vals)>=3 and min(
                mean(vals[:i]+vals[i+1:]) for i in range(len(vals)))>F(55,100)
            result['gate']='insufficient' if not ok else 'consider' if passed else 'below'
    result['macro_exact']=diag
    return result

if __name__=='__main__':print(json.dumps(verify(),sort_keys=True,indent=2))
