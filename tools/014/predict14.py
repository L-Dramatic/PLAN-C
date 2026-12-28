"""One input file per process. No project data imported by this module."""
import sys,re,json,math,os
from collections import Counter,defaultdict
from pathlib import Path
digits=dict(zip('zero one two three four five'.split(),'012345'))
def split(t,normal=True):
    t=t.lower()
    if normal:t=re.sub(r'\b(?:zero|one|two|three|four|five)\b',lambda m:digits[m[0]],t)
    return re.findall('[a-z]+|[0-9]+',t)
def words():
    food={
        'inexpensive':'cheap, cheaper, cheapest, affordable, budget, low cost, low priced, low price, economical, reasonably priced, not expensive',
        'moderate':'moderately priced, mid range, mid priced, medium priced, medium price, average price, average priced, reasonable price, moderately, middle range',
        'expensive':'pricey, costly, upscale, high end, high priced, fine dining',
        'very expensive':'very pricey, very costly, luxury, luxurious, top end'}
    cars={
        'Compact':'small car, smaller car, small vehicle, small sized, economy car, economy size, economy sized, compactcar',
        'Standard':'regular car, normal car, regular size, regular sized, mid size, mid sized, midsize, medium size, medium sized',
        'Full-size':'fullsize, fullsized, full sized, large car, larger car, large vehicle, large size, large sized, big car'}
    years={str(2010+i):[prefix+' '+w for prefix in ['twenty','two thousand','two thousand and']]+['20 '+str(i+10)]
           for i,w in enumerate('ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split())}
    return {**{v:z.split(', ') for v,z in {**food,**cars}.items()},**years}
aliases=words()
def find(users,phrases,normal):
    lines=[split(u,normal) for u in users]
    matches=defaultdict(list)
    for v,xs in phrases.items():
        for x in xs:
            w=split(x,normal)
            if not w:continue
            for i,line in enumerate(lines):
                for end in range(len(w),len(line)+1):
                    if line[end-len(w):end]==w:matches[v].append((i,end,len(w)))
    scores={v:max(hits) for v,hits in matches.items()}
    best=[v for v in scores if scores[v]==max(scores.values())]
    return sorted(scores),best[0] if len(best)==1 else None
def rule(users,vs):
    M,l=find(users,{v:[v] for v in vs},True)
    hits,a=find(users,{v:aliases[v] for v in vs},False)
    return dict(M=M,U=M[0] if len(M)==1 else None,L=l,A=l if M else a,aliases=hits,choice=a)
def features(turns):
    result=set()
    for s,t in turns:
        w=split(t)
        result.update((s,'u',a) for a in w)
        result.update((s,'b',a,b) for a,b in zip(w,w[1:]))
        z=' '.join(w)
        for n in [3,4]:result.update((s,str(n),z[i:i+n]) for i in range(len(z)-n+1))
    return result
def unique_max(scores):
    top=[v for v in scores if scores[v]==max(scores.values())]
    return top[0] if len(top)==1 else None
def vote(order,train):
    pos=[(k,v) for k,v in order if v>0]
    threshold=pos[min(2,len(pos)-1)][1] if pos else 0
    nearest=[(k,v) for k,v in pos if v>=threshold]
    scores=defaultdict(list)
    for k,v in nearest:scores[train[k]['label']].append(v*v)
    final={k:round(math.fsum(vals),12) for k,vals in scores.items()}
    return dict(value=unique_max(final),n=len(nearest),positive=len(pos),neighbors=nearest,
        tied=sum(x==max(final.values()) for x in final.values())>1)
def classify(train,test,reverse):
    # Use an inverted index on the second traversal. No corpus-wide IDF.
    keys=sorted(train,reverse=reverse)
    feats={k:features(train[k]['x']) for k in keys}
    df=Counter(x for vs in feats.values() for x in vs)
    weights={f:1+math.log((1+len(train))/(1+df[f])) for f in sorted(df)}
    def norm(z):
        fs=sorted(z&weights.keys())
        den=math.sqrt(math.fsum(weights[f]**2 for f in fs))
        return {f:weights[f]/den for f in fs}
    vec={k:norm(v) for k,v in feats.items()}
    post=defaultdict(list)
    if reverse:
        for k,w in vec.items():
            for f in w:post[f].append((k,w[f]))
    out={}
    for q in sorted(test,reverse=reverse):
        v=norm(features(test[q]['x']))
        if not reverse:
            similarities={k:round(math.fsum(v[f]*b[f] for f in sorted(v.keys()&b.keys())),12) for k,b in vec.items()}
        else:
            sums=defaultdict(list)
            for f in sorted(v):
                for k,w in post[f]:sums[k].append(v[f]*w)
            similarities={k:round(math.fsum(sums[k]),12) for k in keys}
        order=sorted(similarities.items(),key=lambda z:(-z[1],z[0]))
        row=vote(order,train)
        out[q]=dict(row,zero=not v,rank=order)
    return out,[[f,weights[f]] for f in sorted(weights)]
def solve(data,kind,reverse):
    labels={}
    weights={}
    if kind=='rule':
        for k in sorted(data,reverse=reverse):
            assert set(data[k])=={'users','values'}
            labels[k]=rule(**data[k])
    else:
        train,test=data['train'],data['test']
        assert not train.keys()&test.keys()
        assert all(set(r)=={'route','x','label'} for r in train.values()) and all(set(r)=={'route','x'} for r in test.values())
        for s in sorted({r['route'] for r in test.values()},reverse=reverse):
            a={k:train[k] for k in sorted(train,reverse=reverse) if train[k]['route']==s}
            b={k:r for k,r in test.items() if r['route']==s}
            if kind=='mode':
                for k in sorted(b,reverse=reverse):
                    c=[r for r in a.values() if r['x']==b[k]['x']]
                    def mode(ls):return unique_max(Counter(x['label'] for x in ls))
                    labels[k]=dict(Mode=mode(a.values()),ModeH=mode(c or a.values()),fallback=not c)
            else:
                z,weights[s]=classify(a,b,reverse)
                labels.update(z)
    return dict(results=labels,weights=weights)
def worker(kind,way,p,dest,log,probe=None):
    assert __debug__ and kind in ['rule','mode','knn'] and way in ['forward','reverse']
    with open(dest,'xb') as h,open(log,'x') as audit:
        def guard(event,args):
            if event!='open':return
            name,mode,flags=args
            if name!=p or mode!='r' or flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC):
                audit.write('DENY\n')
                raise PermissionError('denied')
            audit.write('input\n')
        sys.addaudithook(guard)
        if probe:
            try:open(probe,'rb')
            except PermissionError:pass
            else:raise AssertionError('guard')
        with open(p,'rb') as file:result=solve(json.load(file),kind,way=='reverse')
        h.write(json.dumps(result,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()+b'\n')
if __name__=='__main__':worker(*sys.argv[1:])
