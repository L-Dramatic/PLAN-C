"""All synthetic tests. No corpus access."""
import sys,subprocess,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shared14 import *
from predict14 import rule,aliases,features,solve,unique_max,find,vote
from run14 import payload
from control14 import assign
from score14 import event,collisions,recovery
def main():
    assert __debug__
    food=['inexpensive','moderate','expensive','very expensive']
    cars=['Compact','Standard','Full-size']
    years=[str(i) for i in range(2010,2020)]
    assert [sum(len(aliases[k]) for k in v) for v in (food,cars,years)]==[32,26,40]
    assert rule(['not expensive'],food)['A']=='expensive'
    assert rule(['very pricey'],food)['A']=='very expensive'
    assert rule(['small car','large vehicle'],cars)['A']=='Full-size'
    assert rule(['economy','car'],cars)['A']==None
    assert rule(['moderately priced','expensive'],food)['A']=='expensive'
    assert rule(['two thousand and thirteen'],years)['A']=='2013'
    assert rule(['20 19'],years)['A']=='2019' and rule(['120 19'],years)['A']==None
    assert rule(['twenty tenth'],years)['A']==None
    assert find(['t'],{'a':['t'],'b':['t']},False)==(['a','b'],None)
    assert label('0',None,'equiv')=='0' and label('False',None,'strict')=='False'
    assert unique_max({'a':1,'b':1})==None
    assert vote([(str(i),1) for i in range(4)],{str(i):{'label':str(i%2)} for i in range(4)})['n']==4
    assert not ('USER','b','a','b') in features([['USER','a'],['USER','b']])
    assert ('USER','u','2') in features([['USER','two']])
    def make(i,v):
        return dict(s='x',turns=[['USER','z'],['SYSTEM','p'],['USER','abc']],y=v,d=None,template=str(i),key=str(i),M=[])
    data={str(i):make(i,v) for i,v in enumerate([None,'x','x','x'])}
    data['1']['template']='0'
    assign(data,[('1','2')])
    assert len({data[str(i)]['fold'] for i in range(3)})==1
    for i,u in data.items():u['fold']=int(i=='0')
    assert collisions(data,list(data),'strict','T',False)['lower']==1
    data['0']['pred']={'E':None,'x':'x'}
    assert recovery(list(data.values())[:1],'x')['net']==-1
    assert event(data['0'],'x','strict')['extra']==1
    def view(v):return payload(data,'knn',v,1)
    initial=json.loads(compact({v:view(v) for v in views}))
    data['0']['turns'][1][1]='other'
    assert all((view(v)==initial[v])==(v in ['T','Uall']) for v in views)
    before=view('T')
    data['0']['y']='x'
    after=view('T')
    assert before==after
    changed=payload(data,'knn','T',1)
    for q in changed['train'].values():q['label']=None
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        vals=[]
        for i,x in enumerate([before,after,changed]):
            p=folder/str(i)
            put(p,x)
            truth=folder/('blocked'+str(i))
            put(truth,dict(test=None if i==0 else 'x'))
            dst=p.with_suffix('.out')
            log=p.with_suffix('.log')
            subprocess.run([sys.executable,'-ISB',T/'predict14.py','knn','forward' if i!=1 else 'reverse',p,dst,log,truth],check=True)
            assert log.read_text().splitlines()==['DENY','input']
            vals.append(read(dst))
        assert vals[0]==vals[1] and vals[0]['results']['0']['value']=='x' and vals[2]['results']['0']['value']==None
    before['test']['0']['x']=[['USER','']]
    assert solve(before,'knn',False)['results']['0']['zero']
    assert solve(before,'knn',False)['results']['0']['value']==None
    print('OK: synthetic views, closure, aliases, 3 denials, held-label invariance and training sensitivity')
if __name__=='__main__':main()
