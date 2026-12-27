"""Only the old split is accepted here."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from fit import choose

def main(old,w):
    d=w/'private'
    r=w/'public/reports/008'
    assert digest(d/'old.json')==digest(d/'old_reverse.json')
    u=read(d/'old.json')['units']
    assert len(u)==112 and not (d/'analysis.json').exists()
    h=read(d/'inputs.json')
    gold=old/'answers/gold.json'
    assert digest(gold)==read(old/'freeze.json')['hashes']['answers/gold.json']
    y={i:x['answer'] for i,x in read(gold).items()}
    assert u.keys()==y.keys()
    groups=defaultdict(list)
    freq=defaultdict(dict)
    anchors=Counter()
    for i,z in u.items():
        p=z['p']['N']
        g=y[i]
        anchors.update(correct=int(p==g),given=len(p.keys()&g.keys()),extra=len(p.keys()-g.keys()),
                       wrong=sum(v!=g[k] for k,v in p.items() if k in g))
        for j,k in zip('AB',z['fields']):
            count=freq[z['t']].setdefault(k,[0,0])
            if k in p:
                row=(z['score']['N'][k]['g'],k in g)
                groups[j].append(row)
                groups['joint'].append(row)
                count[int(k in g)]+=1
    assert anchors==dict(correct=40,given=43,extra=105,wrong=2)
    fit=dict(tau=h['tau'],freq={t:{k:y>x for k,(x,y) in c.items()} for t,c in freq.items()})
    summary=[]
    for a in ['joint','B','A']:
        data=groups[a]
        assert data
        fit[a]=choose(data)
        summary.append(dict(position=a,n=len(data),**fit[a]))
    table(r,'thresholds',summary)
    table(r,'frequency',[dict(yes=b,no=a,keep=int(b>a)) for a,b in sorted(x for f in freq.values() for x in f.values())])
    totals=defaultdict(Counter)
    for i,z in u.items():
        for name,p in policies(z,fit).items():
            g=y[i]
            totals[name].update(n=1,correct=int(p==g),empty=int(not g),nonempty_ok=int(bool(g) and p==g),
                given=len(p.keys()&g.keys()),extra=len(p.keys()-g.keys()),miss=len(g.keys()-p.keys()),
                wrong=sum(v!=g[k] for k,v in p.items() if k in g))
    table(r,'old',[dict(arm=k,**x) for k,x in totals.items()])
    put(d/'calibration.json',fit)
    put(d/'calibration_seal.json',dict(fit=digest(d/'calibration.json'),at=time.time(),units=digest(d/'old.json'),
        old_files={n:digest(r/n) for n in ['thresholds.csv','frequency.csv','old.csv']}))
    print(summary)

if __name__=='__main__':
    assert __debug__
    main(*map(Path,sys.argv[1:]))
