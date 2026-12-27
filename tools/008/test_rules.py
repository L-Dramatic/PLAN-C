"""Entirely synthetic. No data files or inference."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from recover import *
from fit import choose
from evaluate import errors
from diagnostics import rho,ranks,order_changes
from extract import shift
from itertools import product

def rejects(f):
    try:f()
    except (AssertionError,ValueError,KeyError):return
    raise AssertionError('accepted invalid fixture')

def test():
    assert __debug__
    objects=[dict(b=x,a=y) for x,y in product(['False',None],repeat=2)]
    words={b' '+json.dumps(o).encode()+b'}':o for o in objects}
    other={b' '+json.dumps(o,sort_keys=True).encode()+b'}' for o in objects}
    union=set(words)|other
    s=next(iter(words))
    v={k:bytes([k]) for k in range(256)}
    v.update({256:s,257:next(iter(other)),258:b' "',259:b' "False", "a": ',260:b' n'})
    rev=index(v)
    def make(path):
        b=b''
        raw=[]
        for t in path:
            row={k:10. if k==t else 0. for k,x in v.items() if any(z.startswith(b+x) for z in union)}
            if 257 in row:row[257]=1000.
            if b in words:row={EOS:0.}
            raw.append(row)
            if t!=EOS:b+=v[t]
        return raw
    path=[256,EOS]
    raw=make(path)
    y,z,_,n=walk(words,['b','a'],path,raw,v,rev,union=union)
    assert n and z['a']['i']==z['b']['i']==0 and z['a']['g']==10 and y=={'b':'False','a':'False'}
    assert z['b']['overlap'] and z['b']['shared']
    alt=[*s,EOS]
    assert walk(words,['b','a'],alt,make(alt),v,rev,union=union)[0]==y
    start=s.index(v[259])
    p=[*s[:start],259,*s[start+len(v[259]):],EOS]
    assert walk(words,['b','a'],p,make(p),v,rev,union=union)[0]==y
    rejects(lambda:walk(words,['b','a'],path,raw,v,rev))
    rejects(lambda:walk(words,['b','a'],path[:-1],raw,v,rev,union=union))
    rejects(lambda:walk(words,['b','a'],path,[{},raw[1]],v,rev,union=union))
    tied=make(alt)
    tied[0][256]=10.
    walk(words,['b','a'],alt,tied,v,rev,union=union)
    raw[0][32]=10.
    rejects(lambda:walk(words,['b','a'],path,raw,v,rev,union=union))
    spec=dict(required=['b','a'],properties={k:dict(enum=['False',None]) for k in 'ba'})
    assert parse('{"b":null,"a":"False"}',spec)==dict(b=None,a='False')
    for x in ['{}','{"b":null,"a":false}','{"a":null,"a":null,"b":null}','{"a":null,"b":null,"c":null}']:
        rejects(lambda:parse(x,spec))
    assert errors({'k':'x'},{'k':'y'})['same_wrong']==1 and errors({},dict(k='x'))['missing']==1
    assert choose([(1.,True),(2.,False)])['threshold']==2
    assert choose([(0.,True)])['threshold']==-1 and choose([(0.,False)])['threshold']==0
    assert cut({'k':'False'},{'k':dict(g=1)},'g',1)=={}
    assert rho([1,2],[1,1])=='NA' and ranks([3,3,0])==[2.5,2.5,1]
    assert qtile([1,3],.25)==1.5
    a,b=mass({1:2000,2:2000},[{1},{2}])
    assert a==[.5,.5]
    def stub(i):
        return dict(t=str(i//32),fields=['a','b'],score={x:{k:dict(m=v,s=v) for k in 'ab'}
            for x,v in [('I',1.+2*(i%2)),('X',0.)]})
    units={str(i).zfill(3):stub(i) for i in range(224)}
    rev_units=dict(reversed(list(units.items())))
    assert shift(units,2)==shift(rev_units,2) and units==rev_units
    assert all(z['flags']['s']['a']['field_shift']==(not z['fold']) for z in units.values())
    print('synthetic joint, union, EOS, missing, lexical values, ties, offsets, folds and order passed')
if __name__=='__main__':test()
