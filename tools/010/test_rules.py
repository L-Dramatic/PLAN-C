from pathlib import Path
import sys,os,subprocess,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from blind import predict,restrict,split,other
from diagnostic import *

def child(folder):
    folder=Path(folder)
    p=str(folder/'features')
    log=sys.stdout
    restrict({p:'FEATURES'},log)
    try:read(folder/'gold')
    except PermissionError:pass
    else:raise AssertionError()
    print(json.dumps(predict({'a':'v'},read(Path(p)),TAU)))

def tests():
    assert __debug__
    words={b'a':{'a':None},b'b':{'a':'yes'}}
    v={1:b'a',2:b'b',3:b'c'}
    p,s,_,r=walk(words,['a'],[2,EOS],[{1:1,2:2,3:9},{EOS:1}],v,{b:i for i,b in v.items()},union=set(words)|{b'c'})
    assert r==1 and s['a']['g']==1 and p=={'a':'yes'}
    assert field_fit([(2,True),(3,False)],TAU)==(TAU,None)
    assert choose([(0,True),(2,True)])['threshold']==-1
    assert predict({'b':'v','a':'x'},{j:{'g':3} for j in 'ab'},{'a':2,'b':3})=={'a':'x'}
    for p,q,d in [('v','v',0),('v','x',1)]:
        assert events({'b':p},{'b':q},{'b':'v'},'a','b',1)['different']==d
    e=events({'a':'x'},{'a':'x','b':'v'},{'b':'v'},'a','b',1)
    assert e['onlyZ']==e['blocked_rescue']==1 and not e['upper']
    assert effect([e]*20)['H20']==0
    ls=shuffle_pair([(i,1-i) for i in range(20)],random.Random(10))
    assert all(x+y==1 for x,y in ls) and sorted(ls)!=ls and len(set(ls))==20
    f=split(range(20))
    assert other({i:10*f[i] for i in f},f,0)==10
    with tempfile.TemporaryDirectory() as folder:
        p=Path(folder)
        put(p/'features',{'a':{'g':9}})
        results=[]
        for g in [{'a':'v'},{}]:
            (p/'gold').write_text(json.dumps(g))
            lines=subprocess.check_output([sys.executable,'-ISB',str(Path(__file__).resolve()),folder],text=True).splitlines()
            assert lines[:2]==['DENY','FEATURES']
            pred=json.loads(lines[2])
            results.append((pred,errors(pred,read(p/'gold'))['correct']))
        assert results[0][0]==results[1][0] and [x[1] for x in results]==[1,0]
    print('PASS synthetic mask, name, equality, fallback, branches, blocking, constant, pairs, folds, two denials, scoring')
if __name__=='__main__':
    if len(sys.argv)>1:child(sys.argv[1])
    else:tests()
