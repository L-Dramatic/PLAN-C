"""One view, one held fold. No earlier predictions enter training."""
import sys,json,os,heapq
from collections import defaultdict,Counter
from pathlib import Path
sys.path.insert(0,str(Path('tools/014').resolve()))
import predict14 as p
def trace(r):
    vs=r['vs']
    lines=r['lines']
    a=p.rule(lines,vs)
    win=None
    if not a['M'] and a['A']!=None:
        matches=[]
        for phrase in p.aliases[a['A']]:
            t=tuple(p.split(phrase,False))
            for i,line in enumerate(lines):
                xs=p.split(line,False)
                for j in range(len(t),len(xs)+1):
                    if tuple(xs[j-len(t):j])==t:matches.append((i,j,len(t),t))
        win=max(matches)[3]
    return a,win
def grams(lines):
    g=defaultdict(set)
    for i,s in enumerate(lines):
        x=p.split(s,False)
        for n in range(1,4):
            for j in range(len(x)-n+1):g[tuple(x[j:j+n])].add(i)
    return g
def includes(r,w):
    for t in r['lines']:
        x=p.split(t,False)
        if any(tuple(x[i:i+len(w)])==w for i in range(len(x)-len(w)+1)):return True
    return False
def learn(train):
    remap=defaultdict(Counter)
    generate=defaultdict(Counter)
    for r in train.values():
        a,w=trace(r)
        if a['M']:continue
        if w:remap[w][r['y']]+=1
        for t in grams(r['lines']):generate[t][r['y']]+=1
    return remap,generate
def majority(c):
    if c.total()>=2:
        v,n=c.most_common(1)[0]
        if 2*n>c.total():return v
    return None
def generate(g,lines):
    pool=[]
    for w,hits in grams(lines).items():
        c=g.get(w,Counter())
        if len(c)==1 and c.total()>=2 and None not in c:pool.append((c.total(),len(w),w,next(iter(c)),sorted(hits)))
    if not pool:return None,[]
    top=max(v[:2] for v in pool)
    wins=sorted(x for x in pool if x[:2]==top)
    return (wins[0][3] if len({x[3] for x in wins})==1 else None),wins
def encode(table):return [[w,sorted(c.items(),key=lambda x:str(x[0]))] for w,c in sorted(table.items())]
def predict(q,rt,gt):
    a,w=trace(q)
    value=a['A']
    c=rt.get(w,Counter())
    r=majority(c)
    rem=value if r==None else r
    assert (rem==None)==(value==None)
    active=not a['M'] and value==None
    g,ties=generate(gt,q['lines']) if active else (rem,[])
    return dict(A=value,exact=a['M'],aliases=a['aliases'],winner=w,support=c.total(),major=r,R=rem,G=g,active=active,ties=ties)
def join(a,k,missing):return k if missing and a!=None and k!=None else a
def knndata(r):return dict(x=[['USER',t] for t in r['lines']])
def solve(x,v,rev):
    assert set(x)=={'train','test'} and v in ['U','T']
    assert not x['train'].keys()&x['test'].keys()
    for s,ls in x.items():
        for r in ls.values():
            assert set(r)==({'s','vs','lines'}|({'y'} if s=='train' else set()))
            assert v=='U' or len(r['lines'])==1
    def subset(s,route):return {k:x[s][k] for k in sorted(x[s],reverse=rev) if x[s][k]['s']==route}
    res,tables={},{}
    for route in sorted({r['s'] for r in x['test'].values()},reverse=rev):
        tr,te=subset('train',route),subset('test',route)
        rt,gt=learn(tr)
        tables[route]=dict(R=encode(rt),G=encode(gt))
        for k,q in te.items():res[k]=predict(q,rt,gt)
        if v!='U':continue
        ref={k:dict(**knndata(r),label=r['y']) for k,r in tr.items()}
        queries={k:knndata(r) for k,r in te.items()}
        results,weights=p.classify(ref,queries,rev)
        tables[route]['full']=weights
        tables[route]['subsets']=[]
        for k in te:res[k]['replay']=results[k]
        wins=sorted(set(res[k]['winner'] for k in te if res[k]['winner']))
        for w in wins:
            remove=sorted(k for k,r in tr.items() if includes(r,w))
            remaining={k:r for k,r in ref.items() if k not in remove}
            relevant={k:r for k,r in queries.items() if res[k]['winner']==w}
            kn,wt=p.classify(remaining,relevant,rev)
            tables[route]['subsets'].append([w,remove,wt])
            for k,r in kn.items():res[k].update(excluded=remove,after=r,train=len(tr))
    return dict(results=res,tables=tables)
def worker(v,way,source,dst,log,probe):
    assert __debug__ and way in ['forward','reverse']
    with open(dst,'xb') as out,open(log,'x') as journal:
        def guard(event,args):
            if event!='open':return
            path,mode,flags=args
            if path!=source or mode!='r' or flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC):
                journal.write('DENY\n')
                raise PermissionError
            journal.write('input\n')
        sys.addaudithook(guard)
        try:open(probe,'rb')
        except PermissionError:pass
        else:raise AssertionError
        with open(source,'rb') as f:r=solve(json.load(f),v,way=='reverse')
        out.write(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n')
if __name__=='__main__':worker(*sys.argv[1:])
