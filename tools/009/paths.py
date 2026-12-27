"""Independent replay of actual histories. Only data from a single case enter a cache."""
import sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here)]+[str(here.parent/n) for n in ['008','007','006','005']]
from recover import *
from fit import choose
from boundary import winners,options
from core import atomic

def spans(o):
    b=b' {'
    spans={}
    for k,x in o.items():
        if spans:b+=b', '
        b+=json.dumps(k).encode()+b': '
        start=len(b)
        b+=json.dumps(x).encode()
        spans[k]=(start,len(b))
    assert b+b'}}'==b' '+json.dumps(o).encode()+b'}'
    return spans

def average(o,h,tabs,v):
    intervals=spans(o)
    logs={k:[] for k in o}
    p=shared=0
    for x,tab in zip(h,tabs,strict=True):
        a=p
        if x==EOS:continue
        p+=len(v[x])
        if len(tab)<2:continue
        assert tab[x]==max(tab.values())
        val=-math.log(math.fsum(math.exp(y-tab[x]) for y in tab.values()))
        ids=[k for k,(l,r) in intervals.items() if max(l,a)<min(r,p)]
        shared+=int(len(ids)>1)
        for k in ids:logs[k].append(val)
    return {k:(math.exp(math.fsum(z)/len(z)) if z else 1.,len(z)) for k,z in logs.items()},shared

def legal(words,b,rev):
    vals=set()
    for w in words:
        if not w.startswith(b):continue
        if w==b:vals.add(EOS)
        for i in range(len(b)+1,len(w)+1):
            if w[len(b):i] in rev:vals.add(rev[w[len(b):i]])
    return vals

def decode(ss,spec,z,v,rev,cache,first,base=None):
    words={w:parse(w[1:-1],spec) for w in ss}
    keys=list(next(iter(words.values())))
    assert all(list(o)==keys for o in words.values())
    front=keys[0]
    h=z['path']
    assert h[-1]==EOS and EOS not in h[:-1] and len(z['cold'])==len(h)*int(first)
    def numbers(x):return {int(k):val for k,val in x.items()}
    tabs=list(map(numbers,z['rows']))
    final=[]
    b=b''
    piv=z['start']
    if base:
        assert piv==base['start'] and base['string']!=z['string']
        assert h[:piv]==base['path'][:piv] and h[piv]!=base['path'][piv]
    target={w for w,o in words.items() if (o[front] is not None)==z['string']}
    hits={}
    near=set()
    for i,(x,row,mask) in enumerate(zip(h,tabs,z['masks'],strict=True)):
        assert row.keys()==legal(words,b,rev) and all(map(math.isfinite,row.values()))
        history=tuple(h[:i])
        prior=cache.setdefault(history,{})
        for k in row:assert prior.setdefault(k,row[k])==row[k]
        sub=legal(target,b,rev)
        allowed=sub if base and i>=piv else set(row)
        assert sorted(allowed)==mask
        if i>z['hit']:assert sub==set(row)
        if i>=piv:assert max(sub,key=lambda k:(row[k],-k))==x
        tab={k:row[k] for k in allowed}
        final.append(tab)
        y,g=winners(tab)
        assert x==y
        if g is not None and g<=1e-4:
            near.add(str(i))
            c=numbers(z['near'][str(i)])
            assert c.keys()==tab.keys() and winners(c)[0]==x
        if first:
            c=numbers(z['cold'][i])
            assert c.keys()==tab.keys() and winners(c)[0]==x
        for k in keys:
            if k in hits:continue
            V,Z=[legal([w for w,o in words.items() if (o[k] is not None)==flag],b,rev) for flag in (True,False)]
            assert V and Z and V|Z==row.keys()
            if x in V&Z:continue
            if base and k==front:
                hits[k]={'i':i}
                continue
            has=x in V
            best=lambda side:max(side,key=lambda y:(row[y],-y))
            m=row[best(V)]-row[best(Z)]
            hits[k]=dict(i=i,g=g,s=(g if has else -g) if g is not None else None,m=m,has=has,
                         tie=g==0,mtie=m==0,overlap=bool(V&Z),shared=best(Z if has else V) in V&Z)
        if x!=EOS:b+=v[x]
    assert b in target and near==z['near'].keys() and hits[front]['i']==z['hit']
    obj=words[b]
    p=normalized(b,spec)
    avg,cross=average(obj,h,final,v)
    if not base:
        assert piv==z['hit']
        pred,z2,_,extra=walk(words,keys,h,tabs,v,rev)
        assert pred==p and extra==0
        for k in keys:assert all(z2[k][m]==x for m,x in hits[k].items())
    for k in keys:
        if base and k==front:continue
        hits[k].update(avg=avg[k][0],steps=avg[k][1])
    good=len(keys)==1 or hits[keys[-1]]['i']>hits[front]['i']
    return dict(p=p,score=hits,cross=cross,valid=good,length=len(h),start=piv)

def field_fit(data,default):
    n=sum(y for x,y in data)
    if min(n,len(data)-n)<2:return default,None
    fitted=choose(data)
    return fitted['threshold'],fitted

def threshold(label,k,order,fit,t):
    if label=='pos':return fit['B' if k==order[0] else 'A']
    if label=='key':return fit['A' if k==fit['keys'][t][0] else 'B']
    if label=='field':return fit['field'][t][k]
    return fit[label]

def policy(u,fit):
    t=u['service']
    out={'E':{}}
    for name in ['I','BA','AB']:
        if name not in u:continue
        p=u[name]['p']
        s=u[name]['score']
        ab=fit['keys'][t]
        order=ab[::-1] if name=='BA' else ab
        out[name]=p
        out['L4.'+name]={k:x for k,x in p.items() if k in u['lex']}
        for label in (['g'] if name=='I' else ['g','joint','pos','field','avg']+(['key'] if name=='AB' else ['freq'])):
            def keep(k):
                if label=='freq':return fit['freq'][t][k]
                return s[k]['avg' if label=='avg' else 'g']>threshold(label,k,order,fit,t)
            out[name+'.'+label]={k:x for k,x in p.items() if keep(k)}
    return out

def repair(u,name,tau):
    a,b=u['fields'] if name=='AB' else u['fields'][::-1]
    p=u['out'][name+'.g'].copy()
    trigger=a in u[name]['p'] and a not in p
    if trigger:
        alt=u[name+'_alt']
        assert a not in alt['p']
        p.pop(b,None)
        if b in alt['p'] and alt['score'][b]['g']>tau:p[b]=alt['p'][b]
    return p,trigger
