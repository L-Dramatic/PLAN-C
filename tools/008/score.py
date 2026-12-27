"""Only this entry point opens the 007 answer file, after checking the seal."""
import sys,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from comparisons import summarize,bootstrap,transitions,flatten
from diagnostics import ordering,local_mass,shifts
from extract import shift

def main(root,w):
    d=w/'private'
    r=w/'public/reports/008'
    seal=read(d/'seal.json')
    assert all(digest(w/n)==h for n,h in seal['files'].items())
    assert digest(d/'analysis.json')==digest(d/'analysis_reverse.json')
    result=read(d/'analysis.json')
    units=result['units']
    fit=read(d/'calibration.json')
    assert digest(d/'calibration.json')==read(d/'calibration_seal.json')['fit']
    assert len(units)==224
    assert digest(root/'private/sample.json')==read(root/'private/seal.json')['files']['private/sample.json']
    path=root/'private/gold.json'
    assert digest(path)==read(root/'private/sample.json')['private/gold.json']
    gold={k:v['answer'] for k,v in read(path).items()}
    assert units.keys()==gold.keys()
    alt=list(gold.values())
    random.Random(8).shuffle(alt)
    assert alt!=list(gold.values())
    def attach(us,labels):
        # Labels are joined after the label-free transforms.
        offsets=shift(us,fit['tau'])
        assert offsets==result['offsets']
        for (i,z),y in zip(us.items(),labels,strict=True):
            yield (i,policies(z,fit),z['score'],z['flags'],z['fold']),y
    replay=read(d/'analysis_reverse.json')['units']
    for (a,y),(b,other) in zip(attach(units,gold.values()),attach(replay,alt),strict=True):
        assert a==b and a[1]==units[a[0]]['out']
    rows=[dict(u,id=i,gold=gold[i],service=u['t'],domain=u['d']) for i,u in units.items()]
    tables=defaultdict(list)
    summarize(rows,tables)
    anchors={('N','N-BA'),('I','I'),('I.g','g'),('L4.N','L4.N-BA'),('L4.I','L4.I'),('E','E')}
    with (root/'public/reports/007/summary.csv').open(encoding='utf8') as h:
        prev={(x['scope'],x['arm']):x for x in csv.DictReader(h)}
    check=0
    for x in tables['summary']:
        for a,b in anchors:
            if x['arm']!=a:continue
            for key in ('n','correct','keys','same_wrong','empty','false_empty','nonempty_ok','requested','absent','extra','missing','supplied','wrong'):
                assert x[key]==int(prev[x['scope'],b][key])
            check+=1
    raw=next(x for x in tables['summary'] if x['scope']=='all' and x['arm']=='N')
    assert [raw[k] for k in ['correct','supplied','extra','wrong']]==[76,77,232,2]
    bootstrap(rows,tables)
    data=flatten(rows)
    transitions(data,tables,fit['tau'])
    ordering(data,tables)
    tests=local_mass(data,tables)
    shifts(rows,result['offsets'],tables)
    old=read(d/'old.json')
    checks=dict(anchors=check,dialogs=len(rows),positions=len(data),old_dialogs=len(old['units']),
        old_removed_from_union=sum(u['discarded'] for u in old['units'].values()),
        same_token_dialogues=sum(x['same_step'] for x in data)//2,
        old_same_token=sum(len({s['i'] for s in u['score']['N'].values()})==1 for u in old['units'].values()),
        old_whitelist=old['opened'],analysis_whitelist=result['opened'],byte_coverage=256,
        two_reconstructions=True,reverse_identical=True,permuted_join=True,label_shuffle_seed=8,
        pre_score_seal=digest(d/'seal.json'),calibration_seal=digest(d/'calibration_seal.json'),
        seal_time=seal['at'],fit_time=read(d/'calibration_seal.json')['at'],
        fold_counts=dict(Counter(u['fold'] for u in rows)),local=tests,new_forwards=0,expenses=0)
    for name,values in tables.items():table(r,name,values)
    put(r/'checks.json',checks)
    print(checks)
if __name__=='__main__':
    assert __debug__
    main(*map(Path,sys.argv[1:]))
