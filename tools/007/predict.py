"""Private reconstruction after return. No answer access."""
import sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'005'),str(here.parent/'006')]
from rebuild import *
from boundary import *
from generate import guard
from rules import lexical

def deploy(p,scores,L4,freq,fit):
    out={'E':{},**p,'L4.N-BA':{k:v for k,v in p['N-BA'].items() if k in L4},
         'frequency':{k:v for k,v in p['I'].items() if freq[k]}}
    for prefix in ('','X.'):
        y=p[prefix+'I']
        out[prefix+'L4.I']={k:v for k,v in y.items() if k in L4}
        for z in ('g','b','m'):
            lim=fit['b' if z=='b' else 'g']['threshold']
            out[prefix+z]={k:v for k,v in y.items() if scores[prefix+'I'][k][z]>lim}
    return out

def main(w,tok,out):
    d=w/'private'
    r=w/'run'
    e=w/'returned'
    stamps=read(d/'input_lock.json')
    files={w/n for n in stamps}|{tok}|{e/f'q{i:03}.json' for i in range(224)}
    pres=set(e.glob('pre*.json'))
    seen=guard(files|pres)
    for n,h in stamps.items():assert sha((w/n).read_bytes())==h
    assert sha(tok.read_bytes())==read(r/'config.json')['files']['tokenizer.json']
    lock=sha((r/'lock.json').read_bytes())
    v=vocabulary(tok)
    rev=index(v)
    layout=read(r/'schema.json')
    rows=read(r/'input.json')
    template=read(r/'template.json')
    fitted=read(d/'fitted.json')
    pre={p.name:read(p)['prompts'] for p in pres}
    services=set()
    units={}
    firsts=Counter()
    for i,q in enumerate(rows):
        t=q['service']
        key=q['key']
        fields=list(layout[t]['fields'])
        L4=lex(q,layout,'USER',True)
        assert L4==lexical(q['turns'],layout[t]['fields'])
        a=read(e/f'q{i:03}.json')
        assert a['lock']==lock and a['key']==key and a['first']==(t not in services)
        services.add(t)
        assert a['prompt']==pre[f"pre{a['attempt']}.json"][i]
        p={'I':{},'X.I':{}}
        scores={'I':{},'X.I':{}}
        diff={}
        cost=Counter()
        times={}
        for j,part in a['groups'].items():
            msg,keys,s=prepare(q,layout,j,template)
            ss=languages(keys,s,j)[-1]
            rec=part['paths']
            cost.update(part['cost'])
            times[j]=part['seconds']
            assert set(rec)==({'N-BA'} if j=='N' else {j,'BA_I_'+j[1]})
            visited=set()
            for z,x in rec.items():
                path=x['path']
                bound=z.startswith('BA_I')
                b,info=replay(ss,path,x['rows'],v,rev,bound,j!='N')
                obj=normalized(b,s)
                assert len(x['cold'])==(len(path) if a['first'] else 0)
                for h,row in enumerate(x['rows']):
                    visited.add(tuple(path[:h]))
                    _,gap=winners({int(t):val for t,val in row.items()})
                    near=gap is not None and gap<=1e-4
                    assert near==(str(h) in x['near'])
                    for cold in ([x['cold'][h]] if a['first'] else [])+([x['near'][str(h)]] if near else []):
                        assert cold.keys()==row.keys() and winners({int(t):val for t,val in cold.items()})[0]==path[h]
                if j=='N':p['N-BA']=obj
                else:
                    name='X.I' if bound else 'I'
                    k=keys[j[1]]
                    p[name].update(obj)
                    scores[name][k]=info
                    if bound:diff[k]=contrast(rec[j],x)
            assert len(visited)==part['cost']['forward']
            assert sum(len(x['path']) for x in rec.values())==part['cost']['generated']
        # Cloud Counter addition omits zero entries, update preserves them.
        assert all(v>=0 for v in cost.values())
        assert dict(+cost)==a['cost'] and cost['paths']==5 and len(diff)==2
        assert cost['cold_paths']==5*int(a['first'])
        assert cost['near_calls']==sum(len(x['near']) for part in a['groups'].values() for x in part['paths'].values())
        assert key not in units
        units[key]=dict(service=t,fields=fields,L4=L4,scores=scores,diff=diff,cost=cost,
            seconds=a['elapsed'],times=times,peak=a['peak_kib'],
            pred=deploy(p,scores,L4,fitted['rate'][t],fitted['fits']))
    assert len(units)==224 and seen==files|pres
    out.write(json.dumps(units,allow_nan=False).encode())
    print('verified',len(units),len(seen))

if __name__=='__main__':
    assert __debug__
    w,tok,out=map(lambda x:Path(x).resolve(),sys.argv[1:])
    with out.open('xb') as h:main(w,tok,h)
