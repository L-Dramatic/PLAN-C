"""Only fixed, historical aggregate checks. No search."""
import csv,json,hashlib,sys
from collections import Counter
from pathlib import Path
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(c,h):
    for base in [c,h]:
        for n,v in read(base/'private/seal.json')['files'].items():assert sha(base/n)==v
    assert sha(c/'private/gold.json')==read(c/'private/sample.json')['private/gold.json']
    assert sha(h/'private/analysis.json')==sha(h/'private/analysis_reverse.json')
    gold=read(c/'private/gold.json')
    units=read(h/'private/analysis.json')['units']
    assert gold.keys()==units.keys() and len(units)==224
    out=Counter()
    for key,u in units.items():
        a,b=u['fields']
        i,n,f=u['p']['I'],u['p']['N'],u['out']['N.g']
        g=gold[key]['answer']
        for k in [a,b]:
            if i.get(k)!=n.get(k):out['present' if k in g else 'absent']+=1
        if b in n and b not in f:
            out['deleted']+=1
            out['upper']+=int(b not in g and f.get(a)!=g.get(a))
        if b in f and b not in g:out[u['t']+'.'+b]+=1
    def rows(t):
        with Path('reports',t,'summary.csv').open(encoding='utf8') as fp:
            return {r['scope']:r for r in csv.DictReader(fp) if r['arm']=='L4.I'}
    x,y=rows('007'),rows('008')
    assert x.keys()==y.keys()
    for k,v in x.items():
        for name in v.keys()&y[k].keys():assert v[name]==y[k][name],(k,name)
    assert [int(y['all'][k]) for k in ['wrong','supplied','removed_wrong']]==[0,48,1]
    return dict(out,scopes=len(x))
if __name__=='__main__':
    z=check(*map(Path,sys.argv[1:]))
    print(json.dumps(z))
    assert z.pop('upper')<=2 and z=={'absent':177,'present':3,'deleted':94,'Hotels_1.star_rating':9,'Flights_1.seating_class':3,'scopes':20}
