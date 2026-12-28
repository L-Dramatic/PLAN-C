"""Synthetic checks only, including two independently launched denied reads."""
from pathlib import Path
import sys,subprocess,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base13 import *
from select13 import first,choose,project
from lexical13 import forecast,extract,template
from score13 import fold,obj
from support13 import match,endpoint
from independent13 import matching
def probe(folder):
    p=folder/'allowed'
    guard({str(p):'allowed'},sys.stdout)
    try:read(folder/'gold')
    except PermissionError:pass
    else:raise AssertionError('gold readable')
    print(json.dumps(forecast(read(p))))
def test():
    assert __debug__
    fr=dict(service='s',state=dict(active_intent='x',slot_values={'a':['False']}))
    call=dict(service='s',service_call=dict(method='x',parameters=dict(a='False',b='0')))
    good=dict(speaker='SYSTEM',frames=[call])
    pre=dict(speaker='USER',frames=[fr],utterance='no')
    def candidate(turns,services=['s']):return first(dict(services=services,turns=turns),{('s','x'):{}},Counter())
    assert candidate([pre,good]) and not candidate([pre,good],['s','q'])
    assert not candidate([pre,dict(good,frames=[call,call]),pre,good])
    fr['state']['active_intent']='y'
    assert not candidate([pre,good])
    spec=dict(a=field(['False','True'],'False'),b=field(['0','1'],'0'))
    def outcome(v,params=call['service_call']):return project(dict(state=dict(slot_values=v)),params,spec)
    result=outcome({'a':['False']})
    assert result['a']['y']=='False' and not result['a']['added'] and result['b']['added']
    assert outcome({'b':['0']})['b']['y']=='0'
    for v,reason in [([None],'nonstring'),(['dontcare'],'dontcare'),(['0','1'],'multi'),(['1'],'call_diff'),(['2'],'unmapped')]:
        x=outcome({'b':v})
        assert x['b']['status']==reason and x['a']['status']=='ok'
    assert outcome({'b':['0']},dict(parameters={}))['b']['status']=='call_missing'
    assert default('dontcare',['dontcare'])[0]==default('a',['A','a'])[0]==default('',[])[0]==None
    p=dict(a='False',b='0')
    assert fold(p,spec,'strict')==p and fold(p,spec,'a')=={'b':'0'} and not fold(p,spec,'equiv')
    assert fold({'a':None},spec,'strict')=={}
    v=['Premium Economy','Economy']
    assert extract(['Premium Economy'],v)==dict(M=sorted(v),U=None,L=v[0])
    assert extract(['Premium','Economy'],v)['M']==['Economy']
    assert extract(['Premium Economy','Economy'],v)['L']=='Economy'
    assert extract(['none 10 fifth zeros'],['0','1','5'])['M']==[]
    assert extract(['zero zero','0'],['0','1'])['U']=='0'
    assert extract(['one'],['one','1'])['L']==None
    assert template(['one','2'])==template(['3','4'])!=template(['1 2'])
    assert endpoint('False','False',[])==None and endpoint(None,'0',[])=='H0' and endpoint('1','0',['1'])=='H1'
    keys=next(x for i in range(100) if reserve((x:=hashes('s','m',[['USER',str(i)]]))[2]))
    seen={}
    assert choose(keys,[set()]*3,(0,0),{},seen,'s','m',Counter())=='reserve'
    assert choose(keys,[set()]*3,(1,0),{},seen,'q','m',Counter())=='repeat'
    assert choose(keys,[set(),set(),{keys[2]}],(1,0),{},{},'q','m',Counter())=='prior'
    assert rate(0,0)=='NA'
    cand={b'a':[['1','2'],['3']],b'b':[['1','2'],['4']]}
    tmp={'1':'a','2':'a','3':'b','4':'c'}
    r=[(k,tmp[k],z,i==0) for z,sides in cand.items() for i,v in enumerate(sides) for k in v]
    for on in [False,True]:
        z=match(cand,tmp if on else None)
        assert [list(x) for x in z[1]]==matching(r,on) and len(z[1])==2-int(on)
    from release13 import safe
    assert not safe(4) and safe(5)
    with tempfile.TemporaryDirectory() as q:
        folder=Path(q)
        put(folder/'allowed',dict(users=['zero'],values=[['0','1']]))
        vals=[]
        for gold in [{},{'A':'0'}]:
            (folder/'gold').write_bytes(compact(gold))
            raw=subprocess.check_output([sys.executable,'-ISB',Path(__file__).resolve(),folder])
            assert raw.splitlines()[:-1]==[b'DENY',b'allowed']
            vals.append((raw,obj({'A':json.loads(raw.splitlines()[-1])['slots'][0]['U']},gold)['correct']))
        assert vals[0][0]==vals[1][0] and [v for r,v in vals]==[0,1]
    print('synthetic checks passed and two reads denied')
if __name__=='__main__':
    if len(sys.argv)>1:probe(Path(sys.argv[1]))
    else:test()
