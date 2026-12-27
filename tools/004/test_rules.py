import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import *
def test():
    print(synthetic())
    d={'example':'ARB'}
    keys=dict(R='k',A='a',B='b')
    s=dict(type='object',properties={k:dict(type='string',enum=['xx'+k,'yy'+k]) for k in 'akb'},required=['k'],additionalProperties=False)
    q=dict(tool=dict(function=dict(name='example',parameters=s)),user='Use the example tool. xxb. XXK. xxa2. Include only explicit.')
    arms=languages(q,d)
    assert ORD[literal(q,d)]=='BRA'
    assert len(arms[-1])==66
    for b in [b'{}',b'{"k":"xxk","k":"yyk"}',b'{"k":"xxk","f":"zz"}',b'{"k":"??"}']:
        try:parse(b,s)
        except AssertionError:continue
        raise AssertionError('invalid accepted')
    a={'k':'xxk'}
    b=dict(a,a='xxa')
    z=dict(a,b='xxb')
    assert vote([a,a,b,b,z,z,z])==6
    assert vote([a,a,b,b,z,{},z])==0
    assert metrics(z,b,'k')['omit']==metrics(z,b,'k')['extra']==1
    v={i:bytes([i]) for i in range(256)}
    p=list(target(a,keys,'ARB'))+[151645]
    u=list(target(b,keys,'RAB'))+[151645]
    t=trace(p,v,a,keys,'ARB',b,u)
    assert t['live'] and t['u_follows'] and 'skip' in t['labels']
    t=trace(p,v,a,keys,'RAB',b,u)
    assert not t['live'] and 'early' in t['labels']
    assert trace(p,v,a,keys,'RAB',a,p) is None
    print('schema, parse, literal, vote, loss, prefix tests passed')
if __name__=='__main__':test()
