"""Exact next-token sets and controlled greedy checks without any labels."""
from boundary import options, winners, EOS
import json

def split(ss,key):
    return {b:{s for s in ss if (json.loads(s[1:-1])[key] is not None)==b} for b in (False,True)}

def decisive(sides,b):
    return {k for k,v in sides.items() if any(x.startswith(b) for x in v)}

def target(sides,b,rev):
    return options(sides,b,rev,None)

def choose(tab,legal):
    assert legal and legal<=tab.keys()
    return winners({i:tab[i] for i in legal})

def replay_branch(ss,key,node,other,v,rev):
    sides=split(ss,key)
    h=node['start']
    want=not node['string']
    assert h==other['start'] and other['string']==want
    assert node['path'][:h]==other['path'][:h] and node['path'][h]!=other['path'][h]
    for z in [node,other]:
        b=b''
        arm=sides[z['string']]
        for i,(raw,t) in enumerate(zip(z['rows'],z['path'],strict=True)):
            assert raw.keys()==target(ss,b,rev)
            if i>=h:
                allowed=target(arm,b,rev)
                assert choose(raw,allowed)[0]==t
                if len(decisive(sides,b))==1:assert allowed==raw.keys()
            else:assert winners(raw)[0]==t
            if t!=EOS:b+=v[t]
        assert b in arm and t==EOS
