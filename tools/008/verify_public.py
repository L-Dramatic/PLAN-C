"""Reconstruct all decision gates from anonymous tables, with no private dependency."""
from pathlib import Path
import csv,hashlib,json
from fractions import Fraction as F
from statistics import mean
from collections import defaultdict,Counter
root=Path(__file__).resolve().parents[2]
r=root/'reports/008'
def load(n):
    with (r/(n+'.csv')).open(encoding='utf8') as f:
        return [{a:int(v) if v.lstrip('-').isdigit() else v for a,v in z.items()} for z in csv.DictReader(f)]
def mapby(n,keys):
    z=load(n)
    m={tuple(x[k] for k in keys.split()):x for x in z}
    assert len(m)==len(z)
    return m
def near(x,a,b=1):
    assert (x=='NA' if not b else abs(float(x)-a/b)<1e-12)
def verify():
    assert __debug__
    if (r/'FILES.csv').exists():
        for x in load('FILES'):
            p=root/x['path']
            assert p.resolve().is_relative_to(root)
            b=p.read_bytes().replace(b'\r\n',b'\n')
            assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256']
    lock=json.loads((r/'lock.json').read_bytes())
    for n,h in lock['code'].items():
        p=root/'tools/008'/n
        assert hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h
    old=mapby('old','arm')
    for x in load('thresholds'):
        assert x['candidates']==x['unique']+1 and x['errors']==x['fp']+x['fn']
        assert x['n']==sum(x[k] for k in ['tp','tn','fp','fn'])
        assert float(x['threshold']).hex()==x['hex']
    freq=load('frequency')
    assert all(x['keep']==int(x['yes']>x['no']) for x in freq)
    assert sum(x['yes'] for x in freq)==old['N',]['given']
    assert sum(x['no'] for x in freq)==old['N',]['extra']
    z=mapby('summary','scope arm')
    pairs=mapby('paired','scope a b')
    services=sorted({s for s,a in z if s.startswith('s_')})
    ds=sorted({s[2:] for s,a in z if s.startswith('d_')})
    assert len(ds)==5 and len(services)==7 and z['all','N']['n']==224
    def totals(data):
        for (s,*key),x in data.items():
            if s!='all':continue
            for k,v in x.items():
                if type(v)!=int:continue
                for sub in [['empty','nonempty'],services,['d_'+d for d in ds]]:
                    assert v==sum(data[h,*key][k] for h in sub)
                for d in ds:assert v==data['d_'+d,*key][k]+data['drop_'+d,*key][k]
    oracle=mapby('oracle','scope arm')
    for d in [z,pairs,oracle]:totals(d)
    for (s,a),x in {**z,**oracle}.items():
        assert x['correct']==x['keys']-x['same_wrong']==x['nonempty_ok']+x['empty']-x['false_empty']
        assert x['requested']+x['absent']==2*x['n'] and x['requested']==x['missing']+x['supplied']
        base='I' if a in ['I','I.g','L4.I','true.I'] else 'E' if a=='E' else 'N'
        raw=z[s,base]
        assert raw['extra']==x['extra']+x['removed_extra']
        assert raw['wrong']==x['wrong']+x['removed_wrong']
        assert x['missing']==raw['missing']+x['removed_ok']+x['removed_wrong']
        for k,f in zip('correct keys same_wrong false_empty nonempty_ok extra missing wrong'.split(),
                       'n n n empty nonempty absent requested supplied'.split()):near(x[k+'_rate'],x[k],x[f])
    for (h,a,b),x in pairs.items():
        assert x['n']==x['both']+x['neither']+x['left']+x['right']
        assert x['left']+x['both']==z[h,a]['correct'] and x['right']+x['both']==z[h,b]['correct']
        assert x['net']==x['left']-x['right'] and x['both']<=x['equal']<=x['both']+x['neither']
        near(x['pp'],100*x['net'],x['n'])
    for x in load('macro'):
        a,b,k=x['a'],x['b'],x['metric']
        if a=='metric':
            vals=[z['d_'+d,b] for d in ds]
            vals=[v[k]/v['n'] if k.startswith('removed') else v[k+'_rate'] for v in vals]
        else:vals=[pairs['d_'+d,a,b][k]/pairs['d_'+d,a,b]['n'] for d in ds]
        good=[float(v) for v in vals if v!='NA']
        assert len(good)==x['domains']
        near(x['rate'],mean(good))
    for x in load('bootstrap'):
        vals=sorted(v['net'] for v in load('histogram') if v['b']==x['b'] for _ in range(v['count']))
        assert len(vals)==10000 and vals[249]==x['low'] and vals[9749]==x['high']
        # Exact marginal distribution from service four-cell counts.
        c=Counter({0:1})
        for h in services:
            y=pairs[h,'N.g',x['b']]
            for _ in range(32):
                new=Counter()
                for i,n in c.items():
                    for j,w in [(1,y['left']),(0,y['both']+y['neither']),(-1,y['right'])]:
                        if w:new[i+j]+=n*w
                c=new
        assert sum(c.values())==32**224 and set(vals)<=c.keys()
        assert sum(i*n for i,n in c.items())==32**224*pairs['all','N.g',x['b']]['net']
    fields=load('auc_cells')
    auc=mapby('auc','arm layer target score')
    for key,x in auc.items():
        parts=[v for v in fields if tuple(v[k] for k in ['arm','layer','target','score'])==key]
        dom=defaultdict(list)
        for v in parts:
            assert v['pairs']==v['pos']*v['neg']==v['win']+v['tie']+v['loss']
            a=F(2*v['win']+v['tie'],2*v['pairs'])
            near(v['auc'],a)
            dom[v['domain']].append(a)
        assert len(parts)==x['fields'] and len(dom)==x['domains']
        for k in ['pos','neg','win','tie','loss','pairs']:
            assert sum(y[k] for y in parts)==x[('c_' if k in ['pos','neg'] else '')+k]
        near(x['macro'],sum(mean(v) for v in dom.values()),len(dom))
        near(x['weighted'],2*x['win']+x['tie'],2*x['pairs'])
        assert x['pool_pairs']==x['pos']*x['neg']==sum(x['pool_'+k] for k in ['win','tie','loss'])
        near(x['pool_auc'],2*x['pool_win']+x['pool_tie'],2*x['pool_pairs'])
    for x in load('shift_stats'):
        assert x['n']==x['up']+x['down']+x['equal']
        near(x['delta_avg'],float(x['X_avg'])-float(x['I_avg']))
        if x['scope']=='all':
            for a,k in [('I','tie_I'),('X','tie_X')]:
                y=auc[a,x['layer'],'state',x['score']]
                assert y['pairs']==sum(x[c] for c in ['ww','ll','wl','lw','tied']) and y['tie']==x[k]
    for x in load('mass'):
        near(x['rate'],x['above'],x['valid'])
        if x['valid']:assert list(map(float,[x[k] for k in ['minimum','q1','med','q3','maximum']]))==sorted(float(x[k]) for k in ['minimum','q1','med','q3','maximum'])
    for x in load('transition'):
        assert x['n']==sum(x[k] for k in ['both_null','lost','gained','same','different'])
        assert x['same']==sum(x[k] for k in ['retain_both','only_I','only_N','retain_neither'])
    for x in load('cost'):assert x['calls']==x['needed_calls']+x['skippable']
    dec=mapby('decisions','score rule fold')
    recover={}
    for (s,h,f),x in dec.items():
        assert x['n']==x['tp']+x['fp']+x['tn']+x['fn']==x['same']+x['opened']+x['closed']
        assert x['same']==x['both']+x['neither'] and x['both']+x['opened']==x['tp']+x['fp']
        assert x['opened']==x['new_fp']+x['fixed_fn'] and x['closed']==x['fixed_fp']+x['new_fn']
        near(x['precision'],x['tp'],x['tp']+x['fp'])
        near(x['recall'],x['tp'],x['tp']+x['fn'])
        near(x['recover'],x['both'],x['both']+x['closed'])
        if f=='all':
            for k in 'n dialogs both opened closed neither tp tn fp fn keys no_X no_I'.split():
                assert x[k]==dec[s,h,0][k]+dec[s,h,1][k]
            if s=='m':
                assert x['both']+x['closed']==62 and x['neither']+x['opened']==386
                recover[h]=dict(recalled=x['both'],opened=x['opened'],passes=x['both']>=56 and x['opened']<=6)
    for x in load('dual'):
        assert x['correct']==x['both']+x['left'] and x['net']==x['correct']-z[x['scope'],'I.g']['correct']
    gates={}
    for a in ['N.g','N.m','joint','position']:
        def diff(h,b):return z[h,a]['correct']-z[h,b]['correct']
        dl=diff('all','L4.N')
        dn=diff('nonempty','L4.N')
        di=diff('all','I.g')
        ni=diff('nonempty','I.g')
        dom={d:diff('d_'+d,'L4.N') for d in ds}
        drop={d:diff('drop_'+d,'L4.N') for d in ds}
        c1=dl>=12 and dn>0
        c2=di>=-5 and ni>=-3 and z['all',a]['extra']<z['all','N']['extra']
        c3=sum(v>0 for v in dom.values())>=3 and min(drop.values())>0
        gates[a]=dict(vs_L4=dl,vs_L4_nonempty=dn,vs_I=di,vs_I_nonempty=ni,domain=dom,drop=drop,
                      criteria=[c1,c2,c3],passes=c1 and c2 and c3)
    return dict(gates=gates,recovery=recover,correct={a:x['correct'] for (h,a),x in z.items() if h=='all'})
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True,indent=2))
