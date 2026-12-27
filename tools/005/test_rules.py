import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import *
from select_data import projection,canon
def test():
    print(synthetic())
    for matrix,c,expected in [([[1,0,1],[0,1,0]],[[1],[0]],(2,1,1,1,1,1)),
        ([[1,0,1],[0,1,0]],[[1,1],[0,1]],(2,1,1,2,0,0)),
        ([[1,1,1],[0,0,0]],[[1,1],[0,1]],(1,1,0,2,-1,0))]:
        m=diagnostic(matrix,c)
        assert tuple(m[k] for k in 'O F H B G W'.split())==expected
    fields={'active':dict(type='string',enum=['True','False'],description='a'),
            'size':dict(type='string',enum=['1','2'],description='b')}
    d=dict(active='False',size='dontcare')
    assert projection({},d,fields,d)==({},['active','size'])
    assert projection({'active':[' false ']},{'active':'False'},fields,d)==({'active':'False'},[])
    for state,params,reason in [({'size':['2','1']},{},'multi'),({'size':[]},{},'empty'),
            ({'size':['dontcare']},{},'dontcare'),({'size':['1']},{},'call_missing'),
            ({'size':['1']},{'size':'2'},'call_diff'),({},{'size':'2'},'call_extra')]:
        try:projection(state,params,fields,d)
        except ValueError as e:assert str(e)==reason
        else:raise AssertionError
    row=dict(service='s',turns=[['SYSTEM','False'],['USER','actives 12']])
    layout={'s':dict(method='m',fields=fields)}
    template=dict(head='x S / M \ny\nMODE',omit='z',null='n',intent='i',function='f')
    assert not lex(row,layout,'USER',False) and lex(row,layout,'USER',True)==['active']
    for j in GROUPS:
        _,keys,s=prepare(row,layout,j,template)
        arms=languages(keys,s,j)
        if j=='Q':
            assert all(b' {}}' in arm for arm in arms)
            assert len(arms[-1])==13
            for path in [b'{"active":"False","active":"True"}',b'{"size":"3"}',b'{}x',b'{"size":null}']:
                try:parse(path,s)
                except (ValueError,AssertionError):continue
                raise AssertionError
        if j=='N':
            assert normalized(b' {"active": "False", "size": null}}',s)=={'active':'False'}
    assert vote([{}, {},dict(x=1),dict(x=1),dict(y=2),dict(y=2),dict(y=2)])==6
    print('default, projections, union, null, duplicate, ties, lexical and H/G/W passed')
if __name__=='__main__':test()
