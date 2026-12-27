"""Supplementary post-score checks on aggregates, without study imports."""
from pathlib import Path
import csv, json, hashlib, math
from collections import Counter
from fractions import Fraction
root=Path(__file__).resolve().parents[2]
folder=root/'reports/008'
def read(t):
    with (folder/(t+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
def ind(name,*keys):
    return {tuple(r[k] for k in keys):r for r in read(name)}
def run():
    assert __debug__
    lock=json.loads((folder/'lock.json').read_text(encoding='utf8'))
    checks=json.loads((folder/'checks.json').read_text(encoding='utf8'))
    assert lock['tau']==float.fromhex(lock['tau_hex'])
    assert checks['fit_time']<checks['seal_time']<lock['clock']['stop']
    assert all(checks['local'][k]==448 for k in 'byte disjoint first partition prefix step unique winner'.split())
    assert checks['local']['limit_pass']==checks['local']['bound_pass']==62
    assert checks['local']['unresolved']==checks['new_forwards']==0
    assert sum(int(x['fields']) for x in read('frequency'))==14
    z=ind('summary','scope','arm')
    fs=ind('field_stats','scope','arm')
    for (h,a),v in fs.items():
        if h!='all':continue
        for part in (['B','A'],['B','A_after_string','A_after_null'],
                     [s for s,b in fs if b==a and s.startswith('s_') and '.' in s]):
            for k,x in v.items():
                if k not in ('scope','arm'):assert int(x)==sum(int(fs[s,a][k]) for s in part)
        if a!='X':
            raw,cut=z[h,a],z[h,a+'.g']
            assert int(v['nonnull'])==int(raw['supplied'])+int(raw['extra'])
            assert int(v['kept'])==int(cut['supplied'])+int(cut['extra'])
            assert v['lost_ok']==cut['removed_ok'] and v['kept_extra']==cut['extra']
    for x in read('transition'):
        h=x['scope']
        assert int(fs[h,'I']['nonnull'])-int(x['lost'])==int(fs[h,'N']['nonnull'])-int(x['gained'])==int(x['same'])+int(x['different'])
    for x in read('cost'):
        assert int(x['calls'])=={'I':448,'N':224,'E':0}[x['source']]
        for k in ['calls','inputs','generated']:
            assert int(x['needed_'+k])<=int(x[k])
    mass=ind('mass','layer','metric')
    for h,t in mass:
        avg=lambda k:float(mass[h,k]['avg'])
        assert math.isclose(avg('a')+avg('z')+avg('w'),1,abs_tol=1e-12,rel_tol=0)
        assert abs(avg('p')-avg('r')-avg('delta'))<1e-12
        assert avg('a')<=avg('p')<=avg('a')+avg('w')
    assert float(mass['I_keep','w']['maximum'])<.001377
    for row in read('offsets'):
        assert int(row['test'])+int(row['train'])==1 and int(row['n'])==(224 if row['cell']=='global' else 16)
    dec=ind('decisions','score','rule','fold')
    for x in read('dual'):
        if x['scope']!='all':continue
        y=dec[x['score'],x['rule'],'all']
        assert int(x['both'])+int(x['right'])==int(z['all','I.g']['correct'])
        assert int(y['no_I'])==0 and (x['keys'],x['missing'],x['extra'])==(y['keys'],y['fn'],y['fp'])
        assert int(y['keys'])==int(z['all','I.g']['keys'])+int(y['gained_keys'])-int(y['lost_keys'])
    auc=ind('auc','arm','layer','target','score')
    for x in read('shift_stats'):
        if x['scope']!='all':continue
        assert int(x['tied'])==0
        for a,k in [('I','wl'),('X','lw')]:
            y=auc[a,x['layer'],'state',x['score']]
            assert int(x['ww'])+int(x[k])==int(y['win'])
    # Alternative exact marginal via a generating polynomial per service.
    pairs=ind('paired','scope','a','b')
    exact={}
    for x in read('bootstrap'):
        b=x['b']
        dist=Counter({0:1})
        for (h,a,c),v in pairs.items():
            if not h.startswith('s_') or a!='N.g' or c!=b:continue
            left,right=int(v['left']),int(v['right'])
            p=Counter()
            for i in range(33):
                for j in range(33-i):
                    val=math.comb(32,i)*math.comb(32-i,j)*left**i*right**j*(32-left-right)**(32-i-j)
                    if val:p[i-j]+=val
            out=Counter()
            for k,count in dist.items():
                for m,n in p.items():out[k+m]+=count*n
            dist=out
        assert sum(dist.values())==32**224
        assert Fraction(sum(i*c for i,c in dist.items()),32**224)==int(pairs['all','N.g',b]['net'])
        def quantile(j):
            acc=0
            for i in sorted(dist):
                acc+=dist[i]
                if acc*40>=j*32**224:return i
        exact[b]=[quantile(1),quantile(39)]
    print(json.dumps(dict(aggregate_checks=True,exact_marginal=exact),sort_keys=True))
if __name__=='__main__':run()
