"""Synthetic only. Reference fixed rule entries by index."""
from pathlib import Path
import sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common15 import *
from worker15 import p,learn,grams,trace,majority,generate,join
from audit15 import payload
def main():
    assert __debug__
    a,b,c=list(p.words())[:3]
    word=p.words()[a][0]
    def unit(lines,y=None):return dict(lines=lines,s='s',vs=[a,b,c],y=y)
    tr={'1':unit([word,word],b),'2':unit([word],None)}
    r,g=learn(tr)
    t=tuple(p.split(word,False))
    assert r[t]==g[t]==Counter({None:1,b:1}) and majority(r[t])==None
    assert majority(Counter())==majority(Counter({b:1}))==majority(Counter({None:2,b:1}))==None
    assert generate(g,[word])==(None,[])
    assert generate({('xx',):Counter({a:2}),('yy',):Counter({b:2})},['xx yy'])[0]==None
    assert ('xx','yy') not in grams(['xx','yy']) and ('xx','yy') in grams(['xx yy'])
    assert ('20','15') in grams(['20 15'])
    years=list(p.words())[-10:]
    assert p.rule([p.words()[years[3]][0]],years)['A']==years[3]
    cars=list(p.words())[4:7]
    assert p.rule([p.words()[cars[0]][0]],cars)['A']==cars[0]
    assert p.rule([word+' '+b],[a,b])['A']==b and trace(unit([word]))[0]['M']==[]
    assert join(None,a,True)==None and join(a,None,True)==join(a,b,False)==a
    assert p.vote([(i,0.5) for i in range(4)],{i:{'label':i%2} for i in range(4)})['n']==4
    from score15 import collapse
    assert collapse(cars[1],cars[1],'equiv')==None and collapse('0',None,'strict')=='0'
    data={str(i):dict(s='s',values=[a,b,c],lines=[word,word],fold=int(i==0),y=b) for i in range(4)}
    with tempfile.TemporaryDirectory() as td:
        f=Path(td)
        def check(v,way,i):
            z=payload(data,v,1)
            dest=f/str(i)
            put(dest,z)
            block=f/(str(i)+'b')
            put(block,dict(y=data['0']['y']))
            subprocess.run([sys.executable,'-ISB',T/'worker15.py',v,way,dest,dest.with_suffix('.res'),dest.with_suffix('.log'),block],check=True)
            assert dest.with_suffix('.log').read_text().splitlines()==['DENY','input']
            return z,rd(dest.with_suffix('.res'))
        left=check('T','forward',0)
        data['0']['y']=a
        assert check('T','reverse',1)==left
        data['0']['lines'][0]='zz'
        assert check('T','forward',2)==left
        u=check('U','forward',3)
        assert u==check('U','reverse',4)
        x=u[1]['results']['0']
        assert x['R']==b and x['after']['value']==None and not x['after']['rank'] and len(x['excluded'])==3
        for i in range(1,4):data[str(i)]['y']=c
        assert check('T','reverse',5)[1]['results']['0']['R']==c
        for r in data.values():r['lines']=['zz zz']
        assert check('U','forward',6)[1]['results']['0']['G']==c
    print('OK synthetic: isolation, rules, support, exclusion, votes, generation, 7 audited workers')
if __name__=='__main__':main()
