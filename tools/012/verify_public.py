"""Independent arithmetic on the released files only, with no project imports."""
from pathlib import Path
import hashlib,csv,json,itertools,math
root=Path(__file__).resolve().parents[2]
r=root/'reports/012'
def digest(p):return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
def read(n):return json.loads((r/(n+'.json')).read_bytes())
def number(v):
    try:return int(v)
    except ValueError:
        try:return float(v)
        except ValueError:return v
def rows(n):
    with (r/(n+'.csv')).open(encoding='utf8') as file:return [{k:number(v) for k,v in x.items()} for x in csv.DictReader(file)]
def check():
    assert __debug__
    lock,record=read('lock'),read('checks')
    if (r/'FILES.csv').exists():
        for row in rows('FILES'):assert digest(root/row['path'])==row['sha256']
    assert digest(r/'lock.json')==record['freeze']==record['blind']['freeze']
    for n,h in lock['code'].items():assert digest(root/'tools/012'/n)==h
    assert digest(r/'access.csv')==record['blind']['access']
    for name,count in record['public'].items():assert len(rows(name))==count
    for way in ['forward','reverse']:
        items=[x for x in rows('access') if x['direction']==way]
        assert sum(x['n'] for x in items)==704 and all(x['opens']==x['n']*2 for x in items)
    a,b='Flights_3','Hotels_4'
    tabs={(x['scope'],x['arm']):x for x in rows('summary')}
    def score(t,m,k='correct'):return tabs[t,m][k]
    for (t,m),x in tabs.items():
        assert x['correct']==x['keys']-x['same_wrong']==x['empty']-x['false_empty']+x['nonempty_ok']
        assert x['supplied']+x['missing']==x['requested'] and x['absent']+x['requested']==2*x['n']
        for k,v in x.items():
            if t=='main' and isinstance(v,int) and not k.endswith('_rate'):assert v==score(a,m,k)+score(b,m,k)
    for x in rows('objects'):
        t,m=x['scope'],x['arm']
        assert x['ok']==score(t,m) and x['A']+x['B']+x['AB']+x['ok']==x['n']
        rr=[v for v in rows_risk if v['scope']==t and v['arm']==m]
        for k in ('missing','extra','wrong','supplied'):assert sum(q[k] for q in rr)==score(t,m,k)
        for q in rr:assert sum(q[k] for k in ('extra','missing','wrong'))==x[q['field']]+x['AB']
    for x in rows('cross'):
        assert sum(x[k] for k in ['empty','appear','vanish','same','different'])==x['n']
        assert sum(x[k] for k in ['keep_keep','keep_drop','drop_keep','drop_drop'])==x['n']
        for o,count in [('BA',x['keep_keep']+x['keep_drop']),('V',x['keep_keep']+x['drop_keep'])]:
            v=risk[x['scope'],o+'.C',x['field']]
            assert v['extra']+v['supplied']==count
    pairs={(x['scope'],x['a'],x['b']):x for x in rows('paired') if x['stratum']=='all'}
    for (t,l,h),x in pairs.items():
        assert x['net']==x['left']-x['right'] and sum(x[k] for k in ('both','left','right','neither'))==x['n']
        assert x['both']+x['left']==score(t,l) and x['both']+x['right']==score(t,h)
        assert x['both']<=x['equal']<=x['both']+x['neither']
        if t=='main':
            for k in ('both','left','right','neither','net','equal'):assert x[k]==pairs[a,l,h][k]+pairs[b,l,h][k]
    for x in rows('intervals'):
        l,h=x['a'],x['b']
        assert x['net']==pairs['main',l,h]['net']
        assert math.isclose(x['macro_pp'],(pairs[a,l,h]['pp']+pairs[b,l,h]['pp'])/2,abs_tol=1e-12)
        raw=sorted(i['delta'] for i in rows('histogram') if (i['a'],i['b'])==(l,h) for _ in range(i['count']))
        assert len(raw)==10000 and [raw[249],raw[9749]]==[x['low'],x['high']]
    for x in rows('tokens'):
        assert x['equal']+x['unequal']==x['n']
        assert x['opposite']==x['string_null']+x['null_string']
        assert x['other_possible']==x['opposite']+x['string_shared']+x['null_shared']
    ranks={}
    auc={}
    for x in rows('ranking')+rows('single'):
        s=x['service']+'.'+x['field']
        assert x['pos']+x['neg']==x['n'] and x['pairs']==x['pos']*x['neg']
        assert x['n']+x['different_excluded']+x['no_candidate']+x['wrong_excluded']==lock['sizes'][x['service']]
        assert x['supported']==int(min(x['pos'],x['neg'])>=5)
        if x['subset']=='same' and x['score']=='s':
            ranks[s]='insufficient' if not x['supported'] else 'reversal' if x['flips'] else 'no_counterexample'
            if x['supported']:auc[s]=[x['BA_auc'],x['V_auc'],x['flips'],x['pairs'],x['affected']]
        if not x['supported']:continue
        arms=[x['subset']] if x['subset'] in ['BA','V'] else ['BA','V']
        codes=[''.join(w) for w in itertools.product('LWT',repeat=len(arms))]
        assert sum(x[w] for w in codes)==x['pairs']
        for i,o in enumerate(arms):
            assert sum(x[w]*'LTW'.index(w[i]) for w in codes)/(2*x['pairs'])==x[o+'_auc']
        if len(arms)==2:assert x['WL']+x['LW']==x['flips'] and x['affected']==x['affected_pos']+x['affected_neg']
    for x in rows('folds'):
        cut=float.fromhex(lock['cut_hex']['tau' if x['field']=='A' else 'b'])
        assert x['d']+cut==x['cut'] and abs(x['d']-x['separate'])<1e-12
    for x in rows('limits'):
        assert x['S']<=x['bound']==min(x['O'],x['n']-x['missed_A' if x['sign']=='nonnegative' else 'extra_B'])
    for t in [a,b,'Hotels_1']:
        for m in 'SFC':assert sum(x[m] for x in rows('limits') if x['service']==t)==score(t,'V.'+m)
    lost=sum(risk['main','V.F',j]['lost'] for j in 'AB')
    def cnt(m,k='correct'):return score('main','V.'+m,k)
    def ne(m):return cnt(m,'nonempty_ok')
    passed=not lost and all(cnt('F')-cnt(m)>=5 and ne('F')>=ne(m) and min(pairs[t,'V.F','V.'+m]['net'] for t in [a,b])>=0 for m in 'SC')
    simple=[m for m in ['Uhigh','L4','LN','LV'] if cnt(m)>=cnt('F') or ne(m)>ne('F')]
    gates=dict(screen=passed,lost=lost,simple=simple,old=[m for m in 'RM' if cnt(m)>=cnt('F')],ranks=ranks)
    assert gates==record['gates']
    bounds=[91-risk[a,'V.C','A']['missing'],91-risk[a,'V.C','B']['extra']]
    p=record['proof']
    assert bounds==[p['A_bound'],p['B_bound']]
    assert [y+score(b,'V.O') for y in bounds]==[p['total_A'],p['total_B']]
    assert p['M_floor']==score('main','BA.C')+cnt('O')-120<=cnt('M')
    diag={(x['scope'],x['arm']):x['correct'] for x in rows('diagnostic')}
    for o in ['BA','V']:
        assert diag['main',o+'.ZL_HotelC']==diag[a,o+'.ZL']+score(b,o+'.C')
    for x in rows('zl_pairs'):
        assert x['both']+x['left']==diag[a,x['a']] and x['both']+x['right']==score(a,x['b'])
    return dict(gates=gates,same=auc,main={m:[x['correct'],x['nonempty_ok']] for (t,m),x in tabs.items() if t=='main'},
        flight_limits=bounds,flight_ZL=[diag[a,o+'.ZL'] for o in ['BA','V']],paired=len(pairs),histograms=len(rows('intervals')))
if __name__=='__main__':
    rows_risk=rows('risk')
    risk={(x['scope'],x['arm'],x['field']):x for x in rows_risk}
    print(json.dumps(check(),sort_keys=True))
