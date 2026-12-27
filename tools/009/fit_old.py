"""Old BA only. No selection or new answers are accepted."""
import sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths import *
from evaluate import errors

def main(a,h,tok,w):
    d=w/'private'
    r=w/'public/reports/009'
    assert not (w/'run/input.json').exists() and not (d/'gold.json').exists()
    freeze=read(a/'freeze.json')
    assert digest(a/'answers/gold.json')==freeze['hashes']['answers/gold.json']
    old=read(h/'private/old.json')['units']
    assert digest(h/'private/old.json')==read(h/'private/calibration_seal.json')['units']
    lock=read(h/'public/reports/008/lock.json')
    assert digest(tok)==lock['tokenizer']
    v=vocabulary(tok)
    rev=index(v)
    gold=read(a/'answers/gold.json')
    rows,layout,template=[read(a/'run'/(n+'.json')) for n in ['input','schema','template']]
    assert len(rows)==len(old)==112 and old.keys()==gold.keys()
    hist=read(h/'private/inputs.json')['old']
    for n,x in hist.items():assert digest(a/n)==x
    data=defaultdict(list)
    groups=defaultdict(list)
    units={}
    totals=Counter()
    for i,q in enumerate(rows):
        k=q['key']
        prior=old[k]
        y=gold[k]['answer']
        raw=read(a/'returned'/f'q{i:03}.json')
        assert raw['key']==k
        n=raw['groups']['N']
        path=n['paths'][-1]
        words,keys,s,langs=language(q,layout,template,'N')
        lookup={tuple(h):{int(j):v for j,v in scores.items()} for h,scores,_ in n['rows']}
        full=[lookup[tuple(path[:j])] for j in range(len(path))]
        p,sc,_,removed=walk(words,keys,path,full,v,rev,trace=n['traces'][-1],union=set.union(*langs))
        assert p==prior['p']['N'] and sc==prior['score']['N']
        tabs=[]
        b=b''
        for x,tab in zip(path,full,strict=True):
            subset=legal(words,b,rev)
            tabs.append({j:tab[j] for j in subset})
            if x!=EOS:b+=v[x]
        av,cross=average(words[b],path,tabs,v)
        totals.update(removed=removed,correct=int(p==y),i=len(prior['p']['I']),iy=len(y.keys()&prior['p']['I'].keys()),cross=cross)
        t=q['service']
        for pos,j in zip('BA',keys):
            groups[t,j]
            if j not in p:continue
            sc[j].update(avg=av[j][0],steps=av[j][1])
            totals['no_step']+=int(av[j][1]==0)
            pair=(sc[j]['g'],j in y)
            groups[t,j].append(pair)
            data[pos].append(pair)
            data['joint'].append(pair)
            data['avg'].append((av[j][0],j in y))
        units[k]=dict(service=t,BA=dict(p=p,score=sc),I=dict(p=prior['p']['I'],score=prior['score']['I']),lex=prior['l4'])
    assert [totals[x] for x in ('removed','correct','i','iy')]==[400,40,106,43]
    tau=lock['tau']
    assert tau.hex()=='0x1.a58ee80000000p+2'
    fit=dict(g=tau,keys={t:list(layout[t]['fields']) for t in layout if t!='Travel_1'},freq=defaultdict(dict),field=defaultdict(dict))
    details=[]
    for n,x in data.items():
        f=choose(x)
        fit[n]=f['threshold']
        details.append(dict(group=n,n=len(x),**f))
    assert [fit[k] for k in ['joint','B','A']]==[7.877897262573242,9.800541877746582,7.729240417480469]
    assert len(data['joint'])==148 and sum(y for _,y in data['joint'])==43 and len(groups)==14
    private=[]
    for (t,j),xs in sorted(groups.items()):
        chosen,f=field_fit(xs,tau)
        fit['field'][t][j]=chosen
        fit['freq'][t][j]=2*sum(y for _,y in xs)>len(xs)
        totals['fallback']+=int(f is None)
        totals['eligible']+=int(f is not None)
        private.append(dict(service=t,key=j,n=len(xs),f=f,threshold=chosen,hex=chosen.hex(),pos=sum(y for _,y in xs)))
        if f:details.append(dict(group='field',n=len(xs),**f))
    results=defaultdict(Counter)
    for k,u in units.items():
        out=policy(u,fit)
        for name,p in out.items():
            z=results[name]
            z.update(errors(p,gold[k]['answer']))
            z['decision_changes']+=len(p.keys()^out['BA.g'].keys()) if name.startswith('BA.') else 0
    table(r,'old',[dict(arm=n,**z) for n,z in results.items()])
    table(r,'cuts',sorted(details,key=lambda x:(x['group'],x['threshold'])))
    put(d/'old_detail.json',dict(details=private,units=units))
    put(d/'fitted.json',fit)
    put(d/'fit_lock.json',dict(at=time.time(),digest=digest(d/'fitted.json'),private=digest(d/'old_detail.json'),
       cuts=digest(r/'cuts.csv'),old=digest(r/'old.csv'),checks=totals))
    print(dict(totals),fit['avg'],len(details))
if __name__=='__main__':
    assert __debug__
    main(*map(Path,sys.argv[1:]))
