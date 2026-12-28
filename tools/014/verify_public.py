"""Reconstruct public gates without importing the experimental implementation."""
from pathlib import Path
import hashlib,json,csv,math
root=Path(__file__).resolve().parents[2]
R=root/'reports/014'
def digest(p):return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
def parse(v):
    try:return int(v)
    except ValueError:
        try:return float(v)
        except ValueError:return v
def rows(n):
    with (R/(n+'.csv')).open(encoding='utf8') as h:return [{k:parse(v) for k,v in r.items()} for r in csv.DictReader(h)]
def read(n):return json.loads((R/(n+'.json')).read_bytes())
def verify():
    assert __debug__
    if (R/'FILES.csv').exists():
        for x in rows('FILES'):assert digest(root/x['path'])==x['sha256']
    z=read('lock')
    c=read('checks')
    assert c['freeze']==digest(R/'lock.json')
    for n,h in z['code'].items():assert digest(root/'tools/014'/n)==h
    assert z['at']<c['selected']<c['seal']['at']<c['decision']['at']<c['independent']['at']
    for n,k in c['public'].items():assert len(rows(n))==k
    assert len(rows('access'))*2==len(rows('runtime'))==c['seal']['workers']
    assert all(r['exit']==0 for r in rows('runtime'))
    assert sum(r['test'] for r in rows('folds'))==sum(r['dialogs'] for r in rows('components'))==343
    for x in rows('fields'):
        if x['service']=='all':continue
        for k in ['n','complete','strict','equiv','strict_E','strict_U','strict_L','equiv_E','equiv_U','equiv_L']:
            assert sum(t[k] for t in rows('fields') if t['service']!='all')==next(t[k] for t in rows('fields') if t['service']=='all')
    totals=next(x for x in rows('fields') if x['service']=='all')
    s={(x['scope'],x['mode'],x['arm']):x for x in rows('summary')}
    h={(x['scope'],x['mode'],x['arm']):x for x in rows('H0')}
    ds=['Restaurants','RentalCars','Music']
    for (g,m,a),x in s.items():
        assert x['n']==x['correct']+x['extra']+x['missing']+x['wrong']
        assert x['accuracy']==x['correct']/x['n']
        if m=='strict':assert x['correct']<=s[g,'equiv',a]['correct']
        if g=='all':
            for k in ['n','correct','extra','wrong','missing','other_ok','explicit_ok']:
                assert sum(s[d,m,a][k] for d in ds)==x[k]
                assert s[ds[1],m,a][k]+s[ds[2],m,a][k]==s['noRestaurants',m,a][k]
            if a in ['E','U','L']:assert totals[m+'_'+a]==x['correct']
    for (g,m,a),x in h.items():
        assert x['n']==x['both']+x['neither']+x['pos_only']+x['neg_only']
        assert x['positive']==x['pos_only']+x['both'] and x['negative']==x['neg_only']+x['both']
        if g=='all':
            assert x['n']==44 and x['positive']+x['negative']==s['H0',m,a]['correct']
            assert sum(h[d,m,a]['both'] for d in ds)==x['both']
    for n,t,key in [('paired',s,'correct'),('pair_contrast',h,'both')]:
        for x in rows(n):
            g,m=x['scope'],x['mode']
            assert x['both']+x['left']==t[g,m,x['a']][key]
            assert x['both']+x['right']==t[g,m,x['b']][key]
            assert x['n']==x['both']+x['left']+x['right']+x['neither']
            assert x['net']==x['left']-x['right'] and abs(x['pp']-100*x['net']/x['n'])<1e-10
    for x in rows('views'):assert x['n']==x['single']+x['multi'] and x['multi']==x['previous']
    for x in rows('cues'):assert sum(x[k] for k in ['T','earlier_only','system_only','residual'])==x['n']
    for x in rows('recovery'):
        assert x['required']+x['empty']+x['explicit']==x['n'] and x['recovered']-x['fp']==x['net']
        if x['scope']=='all' and ('nohit','strict',x['arm']) in s:
            assert x['recovered']+x['explicit_ok']+x['empty']-x['fp']==s['nohit','strict',x['arm']]['correct']
    lower={(x['scope'],x['mode'],x['normal'],x['view']):x['lower'] for x in rows('collisions')}
    for g,m,f,v in lower:
        for a in ['Uall','P']:assert lower[g,m,f,'FULL']<=lower[g,m,f,a]<=lower[g,m,f,'T']
    def points(a,m='strict',g='all'):return s[g,m,a]['correct']
    def both(a):return h['all','strict',a]['both']
    simple={a:both(a)>=30 and points(a)>288 and points(a,'equiv')>=296 for a in ['A-T','A-U','K-T','K-U']}
    hist={}
    for a,b in [('K-FULL','K-U'),('K-U','K-T'),('A-U','A-T')]:
        tests=[points(a)-points(b)>=5,both(a)-both(b)>=5,points(a,'equiv')>=points(b,'equiv'),points(a,g='noRestaurants')>points(b,g='noRestaurants')]
        if a=='K-FULL':tests.extend([points(a)>288,points(a)>points('A-U')])
        hist[a]=dict(criteria=tests,passed=all(tests))
    gates=dict(simple=simple,history=hist)
    assert gates==c['decision']['gates']
    return dict(gates=gates,results={a:[points(a),points(a,'equiv'),both(a)] for a in z['arms']},
        ceilings=[totals['n']-totals[m] for m in ['strict','equiv']],H0=44)
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True))
