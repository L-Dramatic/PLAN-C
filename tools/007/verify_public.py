"""No private access. Recompute the decision rules and validate aggregate identities."""
import json,csv,hashlib
from pathlib import Path
from collections import defaultdict
from fractions import Fraction as F
from statistics import mean
root=Path(__file__).resolve().parents[2]
r=root/'reports/007'
def table(name):
    with (r/(name+'.csv')).open(encoding='utf8') as h:
        return [{k:int(v) if v.lstrip('-').isdigit() else v for k,v in z.items()} for z in csv.DictReader(h)]
def check(v,n,d):assert (v=='NA' if not d else abs(float(v)-n/d)<1e-12)
def sha(p):return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
def verify():
    assert __debug__
    if (r/'FILES.csv').exists():
        for x in table('FILES'):
            p=root/x['path']
            assert p.resolve().is_relative_to(root) and sha(p)==x['sha256']
            assert len(p.read_bytes().replace(b'\r\n',b'\n'))==x['bytes']
    lock=json.loads((r/'lock.json').read_bytes())
    for n,h in lock['code'].items():assert sha(root/'tools/007'/n)==h
    old={x['arm']:x for x in table('old')}
    for z in table('thresholds'):
        a=old[z['score']]
        assert z['errors']==a['fp']+a['fn'] and z['candidates']==z['unique']+1
        assert float(z['threshold']).hex()==z['hex']
        for k in ['tp','fp','tn','fn']:assert a[k]==z[k]
    freq=table('frequency')
    assert all(x['keep']==int(x['positive']>x['negative']) for x in freq)
    assert sum(x['positive'] for x in freq)==43 and sum(x['negative'] for x in freq)==63
    old_result={a:z['correct'] for a,z in old.items()}
    out=dict(old=old_result)
    funnel=table('funnel')
    for x in funnel:
        assert x['pool']==sum(x[k] for k in 'old source_old fold_old same_fold cap new'.split())
        assert x['new']==(0 if x['service']=='Travel_1' else 32)
    assert [sum(x[k] for x in funnel) for k in ('pool','old','new')]==[1246,112,224]
    if not (r/'summary.csv').exists():return dict(out,status='incomplete')
    scores={(x['scope'],x['arm']):x for n in ('summary','oracle') for x in table(n)}
    ds=sorted({s[2:] for s,a in scores if s.startswith('d_')})
    ss=sorted({s for s,a in scores if s.startswith('s_')})
    assert len(ds)==5 and len(ss)==7 and scores['all','g']['n']==224
    def splits(key,z,mapper):
        for k,v in z.items():
            if not isinstance(v,int):continue
            for hs in [['empty','nonempty'],ss,['d_'+d for d in ds]]:
                assert sum(mapper[(h,*key)][k] for h in hs)==v
            for d in ds:assert mapper[('d_'+d,*key)][k]+mapper[('drop_'+d,*key)][k]==v
    for (h,a),x in scores.items():
        if h=='all':splits((a,),x,scores)
        assert x['correct']+x['same_wrong']==x['keys']
        assert x['correct']==x['nonempty_ok']+x['empty']-x['false_empty']
        assert x['requested']+x['absent']==2*x['n'] and x['requested']==x['missing']+x['supplied']
        for k,b in zip('correct keys same_wrong false_empty nonempty_ok extra missing wrong'.split(),
                       'n n n empty nonempty absent requested supplied'.split()):
            check(x[k+'_rate'],x[k],x[b])
    for x in table('deletion'):
        h,a=x['scope'],x['arm']
        base='N-BA' if 'N-BA' in a else 'X.I' if a.startswith('X.') else 'E' if a=='E' else 'I'
        raw=scores[h,base]
        z=scores[h,a]
        assert x['kept_extra']==z['extra']==raw['extra']-x['removed_extra']
        assert x['kept_wrong']==z['wrong']==raw['wrong']-x['removed_wrong']
        assert z['missing']==raw['missing']+x['removed_ok']+x['removed_wrong']
    pairs={(x['scope'],x['a'],x['b']):x for x in table('paired')}
    for (h,a,b),x in pairs.items():
        if h=='all':splits((a,b),x,pairs)
        assert sum(x[k] for k in ['both','left','right','neither'])==x['n']
        assert x['both']+x['left']==scores[h,a]['correct'] and x['both']+x['right']==scores[h,b]['correct']
        assert x['both']<=x['equal']<=x['both']+x['neither'] and x['left']-x['right']==x['net']
        check(x['pp'],100*x['net'],x['n'])
    for x in table('macro'):
        a,b,k=x['a'],x['b'],x['metric']
        parts=[scores['d_'+d,b][k+'_rate'] if a=='metric' else pairs['d_'+d,a,b][k]/pairs['d_'+d,a,b]['n'] for d in ds]
        values=[float(z) for z in parts if z!='NA']
        assert len(values)==x['domains'] and abs(float(x['rate'])-mean(values))<1e-12
    for x in table('bootstrap'):
        vals=sorted(v['net'] for v in table('bootstrap_hist') if v['b']==x['b'] for _ in range(v['reps']))
        assert len(vals)==10000 and vals[249]==x['low'] and vals[9749]==x['high']
    for x in table('auc'):
        fields=[f for f in table('field_auc') if all(f[k]==x[k] for k in ['condition','score','layer','target'])]
        by=defaultdict(list)
        for f in fields:
            assert f['pos']*f['neg']==f['pairs']==f['win']+f['loss']+f['tie']
            v=F(2*f['win']+f['tie'],2*f['pairs'])
            check(f['auc'],v,1)
            by[f['domain']].append(v)
        assert len(fields)==x['fields'] and len(by)==x['domains']
        for k in ['win','tie','loss','pairs','pos','neg']:
            assert sum(f[k] for f in fields)==x[('c_' if k in ('pos','neg') else '')+k]
        assert x['pooled_pairs']==x['pos']*x['neg']==sum(x['pooled_'+k] for k in ['win','tie','loss'])
        check(x['pooled_auc'],2*x['pooled_win']+x['pooled_tie'],2*x['pooled_pairs'])
        check(x['weighted'],2*x['win']+x['tie'],2*x['pairs'])
        check(x['macro'],sum(mean(v) for v in by.values()),len(by))
    for x in table('flips'):
        assert sum(x[k] for k in ('both','left','right','neither'))==x['n']
    z,=table('changes')
    assert sum(z[k] for k in 'same_value different_value became_null became_string both_null'.split())==448
    for z in table('boundary'):
        assert z['n']==448 and not z['unresolved']
        if z['condition']=='X.I':assert not z['cross']
    z,=table('compute')
    assert z['paths']==1120 and z['cold_paths']==35 and z['forward']+z['shared_steps']==z['generated']
    result={s:{a:x['correct'] for (h,a),x in scores.items() if h==s} for s in ('all','empty','nonempty')}
    out.update(result)
    rivals=['L4.I','L4.N-BA']
    full=result['all']
    ne=result['nonempty']
    out['gain']={a:full['g']-full[a] for a in ['E','I','N-BA',*rivals,'frequency']}
    out['robust']={a:dict(positive=sum(pairs['d_'+d,'g',a]['net']>0 for d in ds),
                          min_drop=min(pairs['drop_'+d,'g',a]['net'] for d in ds)) for a in rivals}
    out['main']=min(out['gain'].values())>=12 and all(ne['g']>ne[a] for a in rivals) and (
        scores['all','g']['extra']<scores['all','I']['extra']) and all(z['positive']>=3 and z['min_drop']>0 for z in out['robust'].values())
    out['position_advantage']=full['g']-full['b']>=5 and ne['g']>=ne['b']
    out['boundary_alarm']=full['X.g']<=full['X.L4.I'] or ne['X.g']<=ne['X.L4.I'] or full['g']-full['X.g']>=12
    return out
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True,indent=2))
