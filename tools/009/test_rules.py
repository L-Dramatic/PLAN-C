"""Only synthetic histories. No network, model or real examples."""
from pathlib import Path
import sys,itertools,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths import *
from branch import choose as winner,replay_branch
from scorer import verify,check_label_free
from sample009 import distinct
sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify_public import exact

def rejects(f):
    try:f()
    except (AssertionError,KeyError,ValueError):return
    raise AssertionError('invalid input accepted')

def run():
    assert __debug__
    spec=dict(required=['a','b'],properties={k:dict(enum=[None,'False','b"c']) for k in 'ab'})
    words={b' '+json.dumps(dict(a=a,b=b)).encode()+b'}' for a,b in itertools.product(spec['properties']['a']['enum'],repeat=2)}
    v={k:bytes([k]) for k in range(256)}
    v.update({256:b' "',257:b' "False", "b": ',258:b' {"b"',259:b' "False", "b": "False"'})
    rev=index(v)
    raw=b' {"a": "False", "b": "False"}}'
    h=[*raw[:6],257,*raw[6+len(v[257]):],EOS]
    assert b''.join(v[i] for i in h[:-1])==raw
    cache={}
    def fixture(h,force=False):
        b=b''
        tabs=[]
        masks=[]
        cold=[]
        for i,x in enumerate(h):
            actual=legal(words,b,rev)
            assert x in actual
            allowed=legal({w for w in words if json.loads(w[1:-1])['a'] is None},b,rev) if force and i>=6 else actual
            scores={k:0. for k in actual}
            scores[x]=2.
            if i==6:scores.update({257:4.,32:2.})
            # No scores from the reverse order may enter.
            assert winner(dict(scores,**{} )|{258:999.},allowed)[0]==x
            tabs.append(scores)
            masks.append(sorted(allowed))
            cold.append({k:scores[k] for k in allowed})
            if x!=EOS:b+=v[x]
        return dict(path=h,start=6,hit=7 if force else 6,rows=tabs,masks=masks,string=not force,cold=cold,near={})
    z=fixture(h)
    y=fixture([*b' {"a": null, "b": null}}',EOS],True)
    replay_branch(words,'a',z,y,v,rev)
    left=decode(words,spec,z,v,rev,cache,True)
    right=decode(words,spec,y,v,rev,cache,True,z)
    assert left['p']==dict(a='False',b='False') and right['p']=={} and right['valid']
    assert decode(words,spec,z,v,rev,{},True)==left
    assert spans({'a':'b"c'})['a']==(7,13)
    val,cross=average(dict(a='False',b='False'),[*h[:6],259,125,125,EOS],
      [{x:0.} for x in h[:6]]+[{259:1.,32:1.},{125:0.},{125:0.},{EOS:0.}],v)
    assert cross==1 and all(x==(.5,1) for x in val.values())
    assert average(dict(a=None),[EOS],[{EOS:1.}],v)[0]['a']==(1.,0)
    assert winner({1:2.,2:2.},{1,2})==(1,0.)
    rejects(lambda:winner({},set()))
    rejects(lambda:parse('{"a":null,"a":null,"b":null}',spec))
    rejects(lambda:parse('{"b":null}',spec))
    assert field_fit([(1,1),(2,1),(3,0)],4)==(4,None)
    assert field_fit([(1,0),(2,0),(3,1),(4,1)],4)[0]==2.5
    f=dict(keys={'t':['a','b']},A=1.,B=2.,g=3.,joint=2.,field={'t':{'a':4.,'b':4.}},avg=.8,freq={'t':{'a':True,'b':False}})
    assert threshold('key','a','ab',f,'t')==1 and threshold('pos','a','ab',f,'t')==2
    assert cut({'a':'False'},{'a':{'g':3}},'g',3)=={}
    seen=set()
    assert distinct(seen,'k') and not distinct(seen,'k')
    assert exact([{0:20}])[:2]==([0,0],0)
    u=dict(service='t',lex=[],fields=['a','b'],BA=left,AB=left,BA_alt=right,AB_alt=right,I=left,mechanism=False)
    u['out']=policy(u,f)
    units={'1':u,'2':u}
    assert list(check_label_free(units,f,[1,2]))==list(check_label_free(units,f,[2,1]))
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'dummy'
        p.write_bytes(b'one')
        seal={'dummy':digest(p)}
        verify(seal,Path(d))
        p.write_bytes(b'two')
        rejects(lambda:verify(seal,Path(d)))
    from stats import summarize,resample
    from mechanism import analyze
    tables=defaultdict(list)
    rows=[]
    from sample009 import TARGETS
    f['keys']={t:['a','b'] for t in TARGETS}
    for t in sorted(TARGETS):
        if t=='Travel_1':continue
        f['field'][t]=f['field']['t']
        f['freq'][t]=f['freq']['t']
        for i in range(20):
            x=dict(u,BA_alt=dict(right,score=dict(a=right["score"]["b"],b=right["score"]["a"])),service=t,domain=t.split('_')[0],id=str(i),gold={'a':'False'} if i%2 else {},
                cost={n:dict(calls=1,inputs=2,generated=3) for n in ['I','BA','AB','BA_alt','AB_alt']})
            x['out']=policy(x,f)
            from paths import repair
            x['repair']={o:repair(x,o,f['g']) for o in ['BA','AB']}
            rows.append(x)
    summarize(rows,tables)
    analyze(rows,tables,f,True)
    resample(rows,tables,True)
    assert len(tables['bootstrap'])==10 and len(tables['summary'])==21*20
    print('009 synthetic tests passed')
if __name__=='__main__':run()
