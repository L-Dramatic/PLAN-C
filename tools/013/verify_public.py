"""Public-only arithmetic and release integrity, independent of private storage."""
from pathlib import Path
import csv,hashlib,json,math
root=Path(__file__).resolve().parents[2]
R=root/'reports/013'
def digest(p):return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
def get(n):return json.loads((R/(n+'.json')).read_bytes())
def rows(n):
    def parse(x):
        try:return int(x)
        except ValueError:
            try:return float(x)
            except ValueError:return x
    with (R/(n+'.csv')).open(encoding='utf8') as h:return [{k:parse(v) for k,v in x.items()} for x in csv.DictReader(h)]
def verify():
    assert __debug__
    if (R/'FILES.csv').exists():
        for x in rows('FILES'):assert digest(root/x['path'])==x['sha256']
    lock=get('lock')
    c=get('checks')
    assert digest(R/'lock.json')==c['freeze']
    for n,h in lock['scripts'].items():assert digest(root/'tools/013'/n)==h
    for n,v in c['public'].items():assert len(rows(n))==v
    assert c['at']<c['receipt']['at']<c['decision']['at']
    summary={(x['pool'],x['scope'],x['mode'],x['arm']):x for x in rows('summary')}
    strict={}
    for (pool,g,m,a),x in summary.items():
        assert x['n']==x['empty']+x['nonempty']
        assert x['correct']==x['empty']-x['false_fill']+x['nonempty_ok']
        assert x['accuracy']==x['correct']/x['n']
        if m=='strict' and (pool,g,'equiv',a) in summary:
            assert summary[pool,g,'equiv',a]['correct']>=x['correct']
        if pool=='old' and g=='main':
            if m=='strict':
                assert sum(summary[pool,'stratum/'+s,m,a]['correct'] for s in ['empty','explicit','other'])==x['correct']
            for k in ['n','correct','empty','nonempty_ok']:
                assert sum(summary[pool,'service/'+s,m,a][k] for s in ['Flights_3','Hotels_4'])==x[k]
            strict.setdefault(a,{})[m]=x['correct']
    for x in rows('expectations'):
        assert x['observed']==summary['old',x['scope'],x['mode'],'V.'+x['arm']][x['metric']]
        assert x['low']<=x['observed']<=x['high']
    for x in rows('recovery'):
        assert x['strict']+x['A_only']+x['B_only']+x['joint']==x['equiv']
        for mode in ('A','B'):
            assert x['strict']+x[mode+'_only']==summary['old','service/Flights_3',mode,x['arm']]['correct']
    for x in rows('fields'):
        assert x['n']==x['empty']+x['explicit']+x['other']
        assert x['correct']+sum(x[k] for k in ['missed_default','missed_other','extra_default','extra_other','wrong'])==x['n']
    pairs={}
    states=['both','left','right','neither']
    for x in rows('paired'):
        p,g,m,a,b=[x[k] for k in ['pool','scope','mode','a','b']]
        assert x['both']+x['left']==summary[p,g,m,a]['correct']
        assert x['both']+x['right']==summary[p,g,m,b]['correct']
        assert x['net']==x['left']-x['right'] and sum(x[k] for k in states)==x['n']
        if p=='old' and g=='main':pairs[m,a,b]=x
    for x in rows('transition'):
        for i in states:
            assert sum(x[i+'_'+j] for j in states)==pairs['strict',x['a'],x['b']][i]
            assert sum(x[j+'_'+i] for j in states)==pairs['equiv',x['a'],x['b']][i]
    f,=rows('funnel')
    assert f['active']==sum(f[n] for n in ['prior','repeat','reserve','explore'])
    cat=rows('catalog')
    schema=dict(services=len({x['service'] for x in cat}),intents=len(rows('methods')),fields=len(cat),single=sum(x['width']==1 for x in rows('methods')))
    bounds={x['scope']:x for x in rows('bounds')}
    z=bounds['total']
    assert f['explore']==z['conversations']
    assert z['complete_dialogues']==summary['train','total','strict','E']['n']
    for x in bounds.values():
        assert x['valid']==x['empty']+x['explicit']+x['other']==x['positions']-x['invalid']
        assert x['other']==x['other_hit']+x['other_miss'] and x['strict']>=x['equiv']
    for k in ('strict','equiv','valid','other_hit','other_miss'):
        assert sum(x[k] for g,x in bounds.items() if g.startswith('type/'))==z[k]
    assert sum(x['n'] for x in rows('evidence') if x['scope']=='total' and x['state']=='other' and x['hit'] in ('none','miss'))==z['other_miss']
    for mode in ['strict','equiv']:
        for a in ['E','U']:
            x,=[r for r in rows('fields') if r['pool']=='train' and r['scope']=='total' and r['arm']==a and r['mode']==mode]
            assert x['n']-x['correct']>=z[mode]
    support={(x['scope'],x['mode'],x['kind']):x for x in rows('support')}
    for k,x in support.items():
        assert x['pairs']<=x['minimum']<=min(x['neg'],x['pos'])
        assert x['pairs']==x['remaining']+x['max_domain'] and x['kept']>=2*x['pairs']
        assert x['pairs']==x['text']+x['bool']+x['digit']
        if x['domains5']:
            assert x['domains5']==sum((y['scope'],y['mode'],y['kind'])==k for y in rows('domains'))
    for x in rows('overlap'):
        assert x['union']+x['intersection']==2*sum(support[x['scope'],x['mode'],k]['pairs'] for k in ['H0','H1'])
    results={}
    for k in ['H0','H1']:
        z1=support['nonbool','raw',k]
        n=z1['pairs']
        d=z1['domains5']
        t=support['text','raw',k]['pairs']
        u=support['nonbool','template',k]['pairs']
        results[k]=dict(nonbool=n,domains5=d,text=t,template=u,passed=n>=30 and d>=3 and t>=10 and u>=15)
    assert results==c['decision']['gates']
    return dict(old=strict,schema=schema,train=z,gate=results)
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True))
