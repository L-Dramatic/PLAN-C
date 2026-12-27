"""Synthetic checks with fabricated scores and a reversible byte vocabulary."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rules import *
from margin import *
from diagnosis import rank
from paired import compare

def margin_tests():
    v={i:bytes([i]) for i in range(256)}
    v.update({256:b' n',257:b' "',258:b' null',259:b' "False"',260:b'": '})
    idx=index(v)
    prefix=b' {"k":'
    null=prefix+b' null}}'
    value=prefix+b' "False"}}'
    def test(s,head,t,tab):
        h=tuple(head)
        path=[*h,t,*s[len(b''.join(v[i] for i in h))+len(v[t]):],EOS]
        return diagnose('k',['False'],{null,value},path,v,idx,{h:tab})
    a=test(null,prefix+b' ',110,{34:1,110:2})
    assert a['m']==-1 and not a['has'] and not a['cross']
    b=test(value,prefix+b' ',34,{34:1,110:1})
    assert b['tie'] and b['top_tie'] and b['has'] and not b['shared']
    raw={32:4,256:3,257:5,258:2,259:1}
    c=test(value,prefix,257,raw)
    assert c['cross'] and c['overlap'] and c['shared'] and c['m']==1
    d=test(value,prefix,259,{**raw,259:9})
    assert d['has'] and d['m']==5 and d['gap']==4
    assert test(null,prefix,258,{**raw,258:8})['m']==-3
    assert 'error' in test(null,prefix,258,raw)
    assert 'error' in test(value,prefix,257,{257:1})
    assert 'error' in test(null,prefix+b' ',110,{34:1,110:1})
    assert test(value,[*prefix[:-2],260],34,{34:1,110:0})['m']==1

def tests():
    assert __debug__
    margin_tests()
    fields={'foo_bar':{'enum':['xxx']},'flag':{'enum':['False']}}
    assert lexical([('SYSTEM','foo bar'),('USER','foo'),('USER','bar falsehood')],fields)==['flag']
    p={k:{} for k in FIX+['P-RBA','P-ARB','P-RAB','P-ABR','Q-BA']}
    p['P-ARB']=p['Q-BA']=p['I']={'flag':'False','foo_bar':'xxx'}
    assert dict(route(fields,p,['flag'],'I'))['Ps'][0]==p['I']
    assert dict(route(fields,p,['foo_bar'],'N'))['Qs'][0]==p['I']
    assert dict(route(fields,p,[],'I'))['I']==({},2,2)
    assert dict(route(fields,p,[],'N'))['N-AB']==({},1,1)
    assert dict(route(fields,p,[],'L4'))['Dmap']==({},1,1)
    assert dict(route(fields,p,[],'L4'))['I']==({},2,0)
    assert representative('P',32)==3 and representative('P',16)==1 and representative('Q',3)==0
    assert rank([dict(y=True,m=3),dict(y=False,m=3),dict(y=False,m=2)],'m')['auc']==.75
    assert rank([dict(y=True,m=1)],'m')['auc']=='NA'
    a={'out':{'x':[{}],'y':[{'k':1}]}}
    z=compare([(a,{}),(a,{'k':1})],'x','y')
    assert z['net']==0 and z['left']==z['right']==1 and z['equal']==0
    print('synthetic prefix, tie, null, path, missing, routes, cost, AUC, pairing passed')
if __name__=='__main__':tests()
