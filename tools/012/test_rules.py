"""Synthetic only. No experiment inputs required."""
import subprocess,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base12 import *
from blind12 import flags,role,match,mask,transfer,lexical
from rank12 import kind,ranking
from stats12 import pair,risk,cross
def probe(folder):
    x=folder/'visible'
    guarded({str(x):'ok'},sys.stdout)
    try:read(folder/'label')
    except PermissionError:pass
    else:raise AssertionError()
    print(json.dumps(mask(read(x),['A'])))
def test():
    assert __debug__
    assert flags(['No bags','ZERO!'])==dict(zero=True,digit=False,word=True,bags=True)
    assert not any(flags(['100 10th x0 zeros bagel handbags']).values())
    assert match('False',['not false']) and match('0',['zero']) and not match('0',['10'])
    assert not match('no bags',['no','bags']) and not match('bag',['bags'])
    q=dict(service='s',turns=[('SYSTEM','False'),('USER','five')])
    d={'s':{'fields':{'k':{'enum':['False']},'l':{'enum':['5']}}}}
    assert lexical(q,d,'s',True)==['B'] and not lexical(q,d,'s')
    assert role({1,2},{2,3},2)=='shared' and role({1},{2},1)=='string'
    assert [kind(x,y) for x,y in [(None,None),(None,'0'),('0',None),('0','0'),('0','False')]]==['empty','appear','vanish','same','different']
    assert mask({'A':'0'},['B'])=={}
    def obs(a,c):return dict(sc=dict(A=dict(s=a),B=dict(s=c)))
    def refset(v):return dict(BA=obs(0,0),V=obs(v,-v))
    x=dict(obs(tau,b),p=dict(A='0',B='False'))
    assert transfer(x,[])==None and transfer(x,[refset(0)])['F']['p']=={}
    folds=fold('dcba')
    assert folds==dict(a=0,b=1,c=0,d=1)
    refs={k:refset(2) for k in folds}
    def fit():return transfer(x,[refs[k] for k in folds if folds[k]!=folds['a']])
    pred=fit()
    refs['a']=refset(-42)
    assert fit()==pred and pred['S']['p']=={} and pred['F']['p']==dict(B='False')
    assert transfer(dict(obs(9,9),p={}),[refset(5)])['F']['p']=={}
    def unit(a,c):return dict(BA=dict(s=a),V=dict(s=c))
    r=ranking([unit(1,0)],[unit(0,1),unit(1,0)],['BA','V'],'s')
    assert r['TT']==r['WL']==1 and r['BA_auc']==.75 and r['V_auc']==.25 and r['affected']==2
    assert ranking([],[],['BA'],'s')['BA_auc']=='NA'
    ls=[dict(a={},b=dict(A='0'),y={}),dict(a={},b={},y={})]
    assert pair(ls,'a','b')==dict(n=2,both=1,left=1,right=0,neither=0,equal=1,net=1,pp=50.)
    z={'BA.raw':{'A':'0'},'V.raw':{'A':'0'},'BA.C':{'A':'0'},'V.C':{},'y':{'A':'0'}}
    assert cross(z,'A')['same_damage']==risk(z,'V.C','A')['deleted_correct']==1
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        put(folder/'visible',dict(A='0'))
        results=[]
        for label in [{},dict(A='0')]:
            (folder/'label').write_text(json.dumps(label))
            raw=subprocess.check_output([sys.executable,'-ISB',Path(__file__).resolve(),folder])
            assert raw.splitlines()[:-1]==[b'DENY',b'ok']
            results.append((raw,errors(json.loads(raw.splitlines()[-1]),read(folder/'label'))['correct']))
        assert results[0][0]==results[1][0] and [x[1] for x in results]==[0,1]
    print('OK synthetic, denied twice')
if __name__=='__main__':
    if len(sys.argv)>1:probe(Path(sys.argv[1]))
    else:test()
