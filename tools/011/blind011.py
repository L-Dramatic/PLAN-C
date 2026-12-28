"""Local replay only. No label arguments."""
from fixed import *
from recover import walk
from rebuild import vocabulary
from boundary import options,index,EOS,winners
from controls import lex
from rules import lexical
from protocol import prepare,languages,normalized,GROUPS
from core import parse
from trace_audit import prompt

def policies(t,o,p,g,l4,orig):
    pred=dict(E={},raw=p,L4={k:v for k,v in p.items() if k in l4})
    if o=='I':return dict(raw=p,G=keep(p,g,(tau,tau)))
    if o=='AB':
        pred.update(G=keep(p,g,(tau,tau)),C=keep(p,g,(tau,b)),first=keep(p,g,(b,tau)))
    else:
        pred.update({m:keep(p,g,c) for m,c in rules(t).items()})
        if o=='V':pred['origL4']={k:v for k,v in p.items() if k in orig}
    return pred
def checkcold(r):
    assert bool(r['cold'])==(r['first'] or r['near'])
    if r['cold']:
        for y,tab,sub in zip(r['path'],r['rows'],r['cold'],strict=True):
            assert sub.keys()==tab.keys() and winners({int(k):x for k,x in sub.items()})[0]==y

def replay(q,r,v,rev,layout,template,independent):
    m=q['mode']
    group='N' if m in ['AB','BA'] else m
    order=m[1] if group!='N' else m
    msg,keys,s=prepare(q,layout,group,template)
    ids=r['ids']
    assert [sha(prompt(msg).encode()),sha(json.dumps(ids).encode()),len(ids)]==r['prompt']
    ss=languages(keys,s,group)[GROUPS[group].index(order)]
    fields=[keys[i] for i in order]
    words={z:parse(z[1:-1],s) for z in ss}
    assert all(list(x)==fields for x in words.values())
    h=r['path']
    full=[{int(k):x for k,x in row.items()} for row in r['rows']]
    assert h[-1]==EOS and EOS not in h[:-1]
    checkcold(r)
    buf=b''
    near=False
    active=set(ss)
    direct={}
    for i,(x,tab,hist) in enumerate(zip(h,full,r['history'],strict=True)):
        assert sha(json.dumps([ids,h[:i]]).encode())==hist
        assert options(ss,buf,rev,None)==tab.keys() and winners(tab)[0]==x
        gap=winners(tab)[1]
        near|=gap!=None and gap<=1e-4
        if x==EOS:continue
        buf+=v[x]
        if independent:
            active={w for w in active if w.startswith(buf)}
            for j in fields:
                if j not in direct and len({words[w][j]!=None for w in active})==1:
                    best,second,*_=sorted(tab.values(),reverse=True)
                    direct[j]=dict(i=i,g=best-second)
    assert near==r['near'] and buf in words
    obj=normalized(buf,s)
    if not independent:
        val,direct,_,removed=walk(words,fields,h,full,v,rev)
        assert removed==0 and val==obj
    assert len({direct[j]['i'] for j in fields})==len(fields)
    cost=dict(calls=1,inputs=len(ids),generated=len(h),forward=len(h),tokens=len(ids)+len(h)-1,
        cold=int(bool(r['cold'])),cold_tokens=(len(ids)+len(h)-1)*int(bool(r['cold'])),cached=len(h)-1)
    assert r['cost']==cost
    return dict(p={i:obj[keys[i]] for i in order if keys[i] in obj},g={i:direct[keys[i]]['g'] for i in order},
        pos={i:direct[keys[i]]['i'] for i in order},cost=cost,near=near,signature=r['prompt'][1])

def second(t,o,p,g,ls,lo):
    result={}
    if o!='I':result.update(E={},L4={j:p[j] for j in ls if j in p})
    if o=='V':result['origL4']={j:p[j] for j in lo if j in p}
    result['raw']=p
    result['G']={k:x for k,x in p.items() if g[k]>tau}
    if o=='I':return result
    result['C']={k:x for k,x in result['G'].items() if k=='A' or g[k]>b}
    if o=='AB':
        result['first']={k:x for k,x in result['G'].items() if k=='B' or g[k]>b}
        return result
    result['D']={k:x for k,x in result['G'].items() if k=='A'}
    result['P']={k:x for k,x in result['C'].items() if k=='B' or g[k]>a}
    result['J']={k:x for k,x in p.items() if g[k]>j}
    if t!='Restaurants_2':
        for n,c in [('Ulow',h),('Uhigh',f)]:
            result[n]={k:x for k,x in result['C'].items() if k=='A' or g[k]>c}
        result['T']=result['Uhigh' if t=='Flights_3' else 'Ulow']
        result['X']=result['Ulow' if t=='Flights_3' else 'Uhigh']
    return result

def main(way):
    lock=read(D/'terminal.json')
    independent=way=='reverse'
    allowed={str(W/k):k+' '+h for k,h in lock['inputs'].items()}
    allowed[str(M/'tokenizer.json')]='vocabulary '+lock['tokenizer']
    with (D/(way+'.json')).open('xb') as fp,(D/(way+'.log')).open('x') as log:
        seen=guarded(allowed,log)
        for path,label in allowed.items():assert digest(Path(path))==label.split()[-1]
        v=vocabulary(M/'tokenizer.json')
        rev=index(v)
        layout,template,plan=[read(Z/(n+'.json')) for n in ('schema','template','input')]
        units={}
        first={}
        for i,q in enumerate(plan):first.setdefault((q['service'],q['mode']),i)
        inverse={r[0]:k for k,r in variant.items()}
        errors={}
        for i in (reversed(range(len(plan))) if independent else range(len(plan))):
            name=f'returned/q{i:03}.json'
            if name not in lock['inputs']:continue
            r=read(W/name)
            q=plan[i]
            t=inverse.get(q['service'],q['service'])
            o='V' if q['service']!=t else q['mode']
            assert r['key']==q['key'] and r['lock']==lock['run'] and r['first']==(first[q['service'],q['mode']]==i)
            def lexical_ids(service):
                fields=layout[service]['fields']
                x=lexical(q['turns'],fields) if independent else lex(dict(q,service=service),layout,'USER',True)
                return [j for j,k in zip('AB',fields) if k in x]
            try:
                z=replay(q,r,v,rev,layout,template,independent)
                z['pred']=(second if independent else policies)(t,o,z['p'],z['g'],lexical_ids(q['service']),lexical_ids(t))
            except (AssertionError,ValueError,KeyError,IndexError) as e:
                errors[i]=type(e).__name__
                continue
            u=units.setdefault(q['key'],dict(service=t,paths={}))
            assert t==u['service'] and o not in u['paths']
            u['paths'][o]=z
        for u in units.values():
            paths=u['paths']
            if 'AB' in paths and 'BA' in paths:assert paths['AB']['signature']==paths['BA']['signature']
            if 'IA' in paths and 'IB' in paths:
                x,y=paths['IA'],paths['IB']
                p=x['p']|y['p']
                g=x['g']|y['g']
                paths['I']=dict(p=p,g=g,pred=(second if independent else policies)(u['service'],'I',p,g,[],[]),
                    cost={k:x['cost'][k]+y['cost'][k] for k in x['cost']})
        assert seen==allowed.keys()
        fp.write(json.dumps(dict(units=units,errors=errors),sort_keys=True,allow_nan=False).encode())
        print(len(units),len(errors),len(seen))
if __name__=='__main__':
    assert __debug__
    main(sys.argv[1])
