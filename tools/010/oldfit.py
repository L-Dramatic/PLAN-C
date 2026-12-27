from evidence import *

def main():
    z=sealcheck()
    assert digest(A/'run/lock.json')==z['source']['005']['run']
    cfg=read(A/'run/lock.json')
    assert GROUPS['N']==ORD and digest(A/'public/tools/005/protocol.py')==cfg['src/protocol.py']
    check(A,read(H/'private/inputs.json')['old'])
    assert digest(A/'answers/gold.json')==z['source']['005']['labels']
    y0=read(A/'answers/gold.json')
    old=read(J/'private/old_detail.json')
    fit=read(J/'private/fitted.json')
    assert TAU==fit['g']
    v=vocabulary(tok)
    rev=index(v)
    rows,layout,template=[read(A/'run'/(n+'.json')) for n in ['input','schema','template']]
    totals={o:Counter() for o in ORD}
    samples=defaultdict(list)
    strings=Counter()
    units={}
    for i,q in enumerate(rows):
        k,t=q['key'],q['service']
        gold=y0[k]['answer']
        row=read(A/'returned'/f'q{i:03}.json')
        assert row['key']==k
        n=row['groups']['N']
        _,keys,s=prepare(q,layout,'N',template)
        langs=languages(keys,s,'N')
        lookup={tuple(h):{int(j):a for j,a in tab.items()} for h,tab,_ in n['rows']}
        assert len(lookup)==len(n['rows'])
        units[k]={}
        for o,lang,path,trace in zip(ORD,langs,n['paths'],n['traces'],strict=True):
            words={w:parse(w[1:-1],s) for w in lang}
            names=[keys[x] for x in o]
            assert all(list(obj)==names and w==b' '+json.dumps(obj).encode()+b'}' for w,obj in words.items())
            full=[lookup[tuple(path[:j])] for j in range(len(path))]
            p,sc,_,removed=walk(words,names,path,full,v,rev,trace=trace,union=set.union(*langs))
            assert len(trace)==len(full)
            need=sum(a[2] for a in trace)
            assert sum(map(len,full))==need+removed
            totals[o].update(errors(p,gold))
            totals[o].update(steps=len(full),required=need,covered=need,removed=removed,missing_logits=0,
                shared=sum(x['shared'] for x in sc.values()),simultaneous=int(sc[names[0]]['i']==sc[names[1]]['i']))
            if o=='BA':
                prev=old['units'][k]['BA']
                assert p==prev['p'] and all(all(prev['score'][j][x]==a for x,a in vals.items()) for j,vals in sc.items())
            strings[o,t]+=int(names[0] in p)
            for j in names:
                xs=samples[o,t,j]
                if j in p:xs.append((sc[j]['g'],j in gold))
            units[k][o]=dict(p=p,score=sc)
    for o,anchor in zip(ORD,[(57,42,7,69,2),(40,43,2,105,1)]):
        assert tuple(totals[o][x] for x in ['correct','supplied','wrong','extra','missing'])==anchor
    assert totals['BA']['removed']==400
    cuts=dict(keys=fit['keys'],J={},F={},K={},pref={})
    support=[]
    private={}
    for o in ORD:
        data=[x for (a,t,j),xs in samples.items() if a==o for x in xs]
        f=choose(data)
        cuts['J'][o]=f['threshold']
        cuts['F'][o]={}
        cuts['K'][o]={}
        cuts['pref'][o]={}
        private[o]=[]
        support.append(dict(order=o,service='all',field='all',n=len(data),positive=sum(y for _,y in data),
            negative=sum(not y for _,y in data),fit=1,common='NA',cut=f['hex'],front_strings='NA',prefer='NA'))
        def enough(xs):return min(sum(y for _,y in xs),sum(not y for _,y in xs))>=2
        for t,keys in sorted(fit['keys'].items()):
            cuts['F'][o][t]={}
            cuts['K'][o][t]={}
            cuts['pref'][o][t]=strings[o,t]>8
            for label,j in zip('AB',keys):
                xs=samples[o,t,j]
                threshold,detail=field_fit(xs,TAU)
                common=all(enough(samples[b,t,j]) for b in ORD)
                cuts['F'][o][t][j]=threshold
                cuts['K'][o][t][j]=threshold if common else TAU
                pos=sum(y for _,y in xs)
                private[o].append(dict(service=t,key=j,n=len(xs),f=detail,threshold=threshold,hex=threshold.hex(),pos=pos))
                support.append(dict(order=o,service=t,field=label,n=len(xs),positive=pos,negative=len(xs)-pos,
                    fit=int(detail is not None),common=int(common),cut=threshold.hex() if len(xs)>=5 or not detail else 'masked',
                    front_strings=strings[o,t],prefer='S' if strings[o,t]>8 else 'Z'))
    assert sorted(private['BA'],key=lambda r:(r['service'],r['key']))==old['details']
    assert cuts['J']['BA']==fit['joint']==7.877897262573242 and cuts['F']['BA']==fit['field']
    assert sum(x['f'] is not None for x in private['BA'])==7
    table(R,'old',[dict(order=o,**totals[o]) for o in ORD])
    table(R,'support',support)
    put(D/'old_units.json',dict(units=units,details=private))
    put(D/'cuts.json',cuts)
    put(D/'old_seal.json',dict(at=now(),freeze=digest(D/'freeze.json'),cuts=digest(D/'cuts.json'),old=digest(D/'old_units.json'),
        support=digest(R/'support.csv'),counts=digest(R/'old.csv')))
if __name__=='__main__':
    assert __debug__
    main()
