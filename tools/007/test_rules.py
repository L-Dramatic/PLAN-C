"""No model calls. Fabricated paths and labels only."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'005'),str(here.parent/'006')]
from fit import choose
from boundary import *
from core import parse
from select_new import distinct,priority
from evaluate import errors,deletion,compare
from predict import deploy

def raises(f):
    try:f()
    except (AssertionError,KeyError,ValueError):return
    raise AssertionError('unexpected success')

def tests():
    assert __debug__
    z=b' {"k": null}}'
    a=b' {"k": "False"}}'
    ss={a,z}
    v={k:bytes([k]) for k in range(256)}
    v.update({256:b' "',257:b' n',258:b' "False"',259:b'": ',260:b'null',261:b' "F'})
    rev=index(v)
    d=offset(ss)
    assert proof(ss,rev,d)==2
    for s in ss:
        for i in range(len(s)+1):
            raw=options(ss,s[:i],rev,None)
            assert filter_ids(raw,v,i,d)==options(ss,s[:i],rev,d)
    assert 259 in options(ss,a[:d-3],rev,d) and 260 in options(ss,a[:d],rev,d)
    assert 258 not in options(ss,a[:d-1],rev,d)
    for s,path,force in [(a,[*a[:d-1],258,125,125,EOS],False),
                         (a,[*a,EOS],True),(z,[*z[:d],260,125,125,EOS],True)]:
        b=b''
        rows=[]
        for tok in path:
            tab={k:float(k==tok) for k in options(ss,b,rev,d if force else None)}
            rows.append(tab)
            if tok!=EOS:b+=v[tok]
        _,x=replay(ss,path,rows,v,rev,force)
        assert x['has']==(s==a) and x['cross']==(not force)
        if not force:assert x['overlap'] and x['shared']
        rows[0]={}
        raises(lambda:replay(ss,path,rows,v,rev,force))
    assert winners({4:1,2:1})==(2,0)
    spec={'required':['k'],'properties':{'k':{'enum':[None,'False']}}}
    assert parse(a[1:-1],spec)['k']=='False' and parse(z[1:-1],spec)['k'] is None
    for invalid in ['{"k":null,"k":null}','{}','{"k":false}','{"k":null,"other":1}']:
        raises(lambda:parse(invalid,spec))
    assert choose([(0.,True)])['threshold']==-1
    assert choose([(4.,False)])['threshold']==4
    assert choose([(0.,True),(1.,False)])['ties']==2
    assert choose([(0.,True),(1.,False)])['threshold']==1
    assert choose([(1.,False),(math.nextafter(1.,2.),True)])['threshold']==1
    assert errors({'k':'x'},{'k':'v'})['wrong']==1 and errors({},{'k':'v'})['missing']==1
    assert deletion({'k':'q','b':'v'},{},{'k':'x'})['removed_wrong']==1
    assert compare({},dict(k=2),{})['left']==1
    used=set()
    assert distinct(used,'fold') and not distinct(used,'fold') and priority('a')!=priority('b')
    p={'I':{'k':'False'},'X.I':{},'N-BA':{}}
    x={'I':{'k':dict(g=1.,m=1.,b=0.)}}
    args=(p,x,[],{'k':True},{s:{'threshold':1.} for s in 'gb'})
    labels=[{},dict(k='False')]
    assert [deploy(*args) for _ in labels]==[deploy(*args) for _ in reversed(labels)]
    assert deploy(*args)['g']=={}
    print('synthetic ok')
if __name__=='__main__':tests()
