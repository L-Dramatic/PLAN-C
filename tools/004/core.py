"""Language and deterministic path ordering. No reference data."""
import json, hashlib,itertools,re
from collections import Counter
from pathlib import Path
ORD='RAB RBA ARB ABR BRA BAR'.split()
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def atomic(p,o):
    p=Path(p)
    assert not p.exists()
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(o,allow_nan=False),encoding='utf8')
    tmp.replace(p)
def spec(q,layout):
    f=q['tool']['function']
    s=f['parameters']
    props=s['properties']
    d=layout[f['name']]
    keys=dict(zip(d,props,strict=True))
    assert d in ORD and s['required']==[keys['R']] and not s['additionalProperties']
    return s,keys,d
def parse(b,s):
    def clean(pairs):
        assert len(pairs)==len(dict(pairs))
        return dict(pairs)
    a=json.loads(b,object_pairs_hook=clean)
    assert isinstance(a,dict) and set(s['required'])<=a.keys()<=s['properties'].keys()
    assert all(v in s['properties'][k]['enum'] for k,v in a.items())
    return a
def target(obj,keys,order):
    return (' '+json.dumps({keys[k]:obj[keys[k]] for k in order if keys[k] in obj})+'}').encode()
def languages(q,layout):
    s,keys,d=spec(q,layout)
    objects=[{k:v for k,v in zip(s['properties'],values) if v is not None}
        for values in itertools.product(*(p['enum']+([] if k in s['required'] else [None]) for k,p in s['properties'].items()))]
    arms=[{target(a,keys,o) for a in objects} for o in ORD]
    arms.append(set.union(*arms))
    assert list(map(len,arms))==[18]*6+[66]
    for ss in arms:
        assert len({tuple(sorted(parse(b[1:-1],s).items())) for b in ss})==18
    return arms
def rank(paths,scores):
    # Tuple order uses the common history up to the first difference, EOS included.
    def key(p):
        return tuple((-scores[p[:i]][v],v) for i,v in enumerate(p))
    return sorted(range(len(paths)),key=lambda i:key(paths[i]))
def winner(order,mask):
    return next(i for i in order if mask>>i&1)
def vote(objs):
    tags=[tuple(sorted(x.items())) for x in objs]
    c=Counter(tags[:6])
    return next(i for i in [6,*range(6)] if c[tags[i]]==max(c.values()))
def literal(q,layout):
    s,keys,d=spec(q,layout)
    body=q['user'].split(' tool. ',1)[1].rsplit(' Include only ',1)[0]
    def pos(k):
        return min([m.start() for v in s['properties'][keys[k]]['enum']
            for m in re.finditer(r'\b'+re.escape(v)+r'\b',body,re.I)]+[len(body)+1])
    return ORD.index(''.join(sorted(d,key=pos)))
def synthetic():
    # 9 and 1,2 can denote the same byte string. 0 denotes EOS.
    L=[{(1,0),(1,2,0),(9,0)},{(1,0),(2,0)},{(1,2,0),(3,0)},{(1,0)},{(9,0)},{(2,0),(3,0)}]
    for perm in [*itertools.permutations([1,2,3,9]),(0,0,0,0)]:
        for f in (-1,0,1):
            scores={():dict(zip((1,2,3,9),perm)),(1,):{0:f,2:0}}
            for p in set.union(*L):
                scores.setdefault(p[:-1],{0:0})
            def walk(ss):
                h=()
                while not h or h[-1]!=0:
                    ids={p[len(h)] for p in ss if p[:len(h)]==h}
                    h+=min(ids,key=lambda t:(-scores[h][t],t)),
                return h
            paths=list(map(walk,L))
            priority=rank(paths,scores)
            for m in range(1,64):
                assert paths[winner(priority,m)]==walk(set.union(*(x for i,x in enumerate(L) if m>>i&1)))
    small=[{(1,0),(2,1,0)},{(1,0),(1,2,0)}]
    scores={():{1:0,2:1},(1,):{0:1,2:0},(2,):{1:0},(2,1):{0:0},(1,2):{0:0}}
    options=[walk(ss) for ss in [*small,set.union(*small)]]
    assert options==[(2,1,0),(1,0),(2,1,0)]
    for answers,H in [([(1,0),(2,1,0)],1),([(2,1,0)]*2,0)]:
        assert sum(x in options for x in answers)-max(answers.count(x) for x in options)==H
    return dict(exhaustive=75*63,H=[1,0])
if __name__=='__main__':print(synthetic())
