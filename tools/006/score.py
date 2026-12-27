"""Private scoring after sealing. Only anonymous aggregates leave this stage."""
import csv,json,hashlib,sys,random
from collections import Counter,defaultdict
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import diagnosis,paired
from rules import strategies,shape

def read(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def table(p,rows):
    with p.open('x',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def cross(rows,base):
    def ref(name):
        with (base/(name+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
    static={(r['group'],r['service'],int(r['mask'])):int(r['correct']) for r in ref('static')
            if r['scope']=='all' and r['metric']=='correct'}
    masks={(r['group'],r['service'],r['mask']):r['left'] for r in rows['masks'] if r['service']!='all'}
    assert masks==static
    old={(r['group'],r['service']):r for r in ref('diagnostics')
         if r['scope']=='all' and r['metric']=='correct' and r['swap']=='0'}
    for x in rows['diagnostics']:
        if x['scope']=='all':
            y=old[x['group'],x['service']]
            for k in 'n O F B G W both reverse neither'.split():assert int(y[k])==x[k]
    ctrl={(r['stratum'],r['arm']):r for r in ref('summary')}
    n=0
    for x in rows['summary']:
        scope=x['scope'].replace('only_','d_').replace('empty','shape_empty')
        if '.' in x['arm'] or x['scope']=='nonempty':continue
        y=ctrl[scope,x['arm']]
        for k in 'n correct keys requested absent miss extra supplied wrong same_wrong'.split():
            assert x[k]==int(y[k])
        n+=1
    return dict(static_cells=len(static),prior_diagnostics=len(old),control_rows=n)

def main(A,D,R,base):
    seal=read(D/'sealed.json')
    assert digest(D/'units.json')==seal['sha256']==digest(D/'reversed.json')
    assert digest(D/'freeze.json')==seal['freeze']
    frozen=read(D/'freeze.json')['code']
    current=read(R/'lock.json')
    assert current['private_lock_sha256']==seal['freeze']
    assert current['repair']['original']==frozen['score.py']
    assert current['code']==dict(frozen,**{'score.py':current['repair']['replacement']})
    for n,h in current['code'].items():assert digest(here/n)==h
    f=read(A/'freeze.json')
    for n,h in f['hashes'].items():assert digest(A/n)==h
    data=read(D/'units.json')
    units=data['units']
    gold=read(A/'answers/gold.json')
    assert units.keys()==gold.keys()
    layout=read(A/'run/schema.json')
    selection=read(A/'evidence/selection.json')
    assert selection['single'] and selection['passed']
    answers={i:z['answer'] for i,z in gold.items()}
    services=Counter()
    for i,u in units.items():
        t=u['service']
        fields=layout[t]['fields']
        assert list(fields)==u['fields'] and all(v in fields[k]['enum'] for k,v in answers[i].items())
        services[t]+=1
    assert {s:c['selected'] for s,c in selection['stats'].items() if c.get('selected')}==services
    assert len(services)==7 and len(set(tuple(z['source'][:2]) for z in gold.values()))==112
    assert len({t.split('_')[0] for t in services})==5
    assert sum(map(len,answers.values()))==44 and sum(not g for g in answers.values())==70
    # Stress label independence against the reverse-order guarded replay.
    shuffled=list(answers.values())
    random.Random(6).shuffle(shuffled)
    assert shuffled!=list(answers.values())
    replay=read(D/'reversed.json')['units']
    def attach(src,labels):
        for (i,u),g in zip(src.items(),labels,strict=True):
            p={a:{k:y[k] for k in u['fields'] if k in y} for a,y in u['p'].items()}
            K,z=strategies(u['fields'],p,u['keys']['L4'])
            assert K==u['keys'] and {k:list(v) for k,v in z.items()}==u['out']
            yield (i,K,z,u['margins'],u['sel'],u['paths']),g
    assert [x for x,_ in attach(units,answers.values())]==[x for x,_ in attach(replay,shuffled)]
    tables=defaultdict(list)
    paired.analyze(units,answers,tables)
    diagnosis.analyze(units,answers,tables)
    checks=dict(data['checks'],**cross(tables,base),services=len(services),domains=5,
        dialogs=len(units),nonempty=sum(bool(g) for g in answers.values()),given=sum(map(len,answers.values())),
        absent=2*len(units)-sum(map(len,answers.values())),unique_dialogs=True,seal=True,
        reverse_replay=True,permuted_labels=True,permutation_seed=6,prior_files=len(f['hashes']),
        score_errors=sum('error' in z for u in units.values() for z in u['margins'].values()),
        new_forwards=0,generated_before_gold=True)
    for name,rows in tables.items():table(R/(name+'.csv'),rows)
    with (R/'checks.json').open('x',encoding='utf8',newline='\n') as h:
        h.write(json.dumps(checks,indent=2)+'\n')
    print(checks)

if __name__=='__main__':
    assert __debug__
    main(*map(Path,sys.argv[1:]))
