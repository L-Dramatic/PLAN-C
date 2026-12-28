import sys,subprocess,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fixed import *
from select011 import add,duplicate,hashes,projection
from blind011 import policies,second,checkcold,walk,winners,parse,EOS
from metrics import per,transition,build,scores
def reject(fn):
    try:fn()
    except (AssertionError,ValueError,KeyError):return
    raise AssertionError('accepted')
def probe(folder):
    x=folder/'visible'
    guarded({str(x):'ok'},sys.stdout)
    try:read(folder/'label')
    except PermissionError:pass
    else:raise AssertionError()
    print(json.dumps(keep({'B':'False'},read(x),(tau,b))))
def main():
    assert __debug__
    spec={'k':{'enum':['False','True']},'j':{'enum':['0','1']}}
    default={'k':'False','j':'0'}
    assert projection({},default,spec,default)==({},['k','j'])
    y,added=projection({'k':['False'],'j':['0']},default,spec,default)
    assert y==default and not added
    for x in ['other',False,None,'dontcare','']:
        reject(lambda:projection({'k':[x]},default,spec,default))
    assert rules('Flights_3')['T']==(tau,f) and rules('Hotels_4')['T']==(tau,h) and 'T' not in rules('Restaurants_2')
    for t,(_,_,x,y) in variant.items():
        reverse={x:'A',y:'B'}
        assert list(map(reverse.get,[y,x]))==['B','A'] and len(set(original[t][1:]))==2
    def mapped(v):assert v==['0','1','2']
    reject(lambda:mapped(['0','2','1']))
    reject(lambda:rules('Flights_2')['T'])
    seen=[set() for _ in range(3)]
    add(hashes('Flights_3',[['USER','A  B']]),seen)
    assert duplicate(hashes('Hotels_4',[['USER','a b']]),seen)==[0,0,1]
    assert winners({2:1.,1:1.})==(1,0.)
    assert keep({'B':'False'},{'B':b},(tau,b))=={}
    reject(lambda:parse(b'{"a":"x","a":"x"}',{'required':['a'],'properties':{'a':{'enum':['x']}}}))
    reject(lambda:parse(b'{"a":"z"}',{'required':['a'],'properties':{'a':{'enum':['x']}}}))
    v={1:b' ',2:b' "a"',3:b'n',4:b'"a"',5:b'z'}
    words={b' "a"':{'x':'a'},b' n':{'x':None}}
    p,g,_,r=walk(words,['x'],[1,4,EOS],[{1:3,2:1,5:8},{3:1,4:2},{EOS:1}],v,{v:k for k,v in v.items()},union=set(words)|{b'z'})
    assert p=={'x':'a'} and g['x']['i']==1 and r==1
    reject(lambda:checkcold(dict(cold=[{'1':0,'2':1}],rows=[{'1':1,'2':0}],path=[1],near=True,first=False)))
    data={t:[] for t in primary}
    for t in primary:
        for i in range(16):
            u=dict(paths={},y={} if i<8 else {'B':'x'},added=[],explicit=[])
            for o in ('BA','AB','V','I'):
                vals={'A':tau,'B':[tau,b,h,f,14.0][i%5]}
                p={'A':'False','B':'x'}
                res=policies(t,o,p,vals,[],[])
                assert res==second(t,o,p,vals,[],[])
                if o=='BA':assert res['D'].keys()<=res['Uhigh'].keys()<=res['Ulow'].keys()<=res['C'].keys()<=res['G'].keys()
                u['paths'][o]=dict(p=p,g=vals,pred=res,cost=dict(calls=1))
            build(u)
            data[t].append(u)
    data['main']=sum([data[t] for t in primary],[])
    out=defaultdict(list)
    gates=scores(data,out)
    assert gates['BA']=='fail' and all(x['n']==x['raw_same'] for x in out['switch'])
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d)
        put(folder/'visible',dict(B=14.0))
        vals=[]
        for y in [{'B':'False'},{}]:
            (folder/'label').write_text(json.dumps(y))
            lines=subprocess.check_output([sys.executable,'-ISB',str(Path(__file__).resolve()),d],text=True).splitlines()
            assert lines[:2]==['DENY','ok']
            p=json.loads(lines[2])
            vals.append((p,p==read(folder/'label')))
        assert vals[0][0]==vals[1][0] and vals[0][1] and not vals[1][1]
    print('011 synthetic PASS')
if __name__=='__main__':
    if len(sys.argv)>1:probe(Path(sys.argv[1]))
    else:main()
