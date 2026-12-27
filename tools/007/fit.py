"""Old split only. No threshold search is imported by prediction or evaluation."""
import sys,csv,time
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'005')]
from rebuild import *
from boundary import *

def choose(samples):
    values=sorted(set(x for x,y in samples))
    assert values and values[0]>=0
    grid=[0.0 if values[0]>0 else -1.0]
    for a,b in zip(values,values[1:]):
        u=(a+b)/2
        grid.append(u if u<b else a)
    grid.append(values[-1])
    assert len(set(grid))==len(values)+1
    tests=[]
    for t in grid:
        fp=sum(x>t and not y for x,y in samples)
        fn=sum(x<=t and y for x,y in samples)
        tests.append((fp+fn,fp,-t))
    e,fp,neg=min(tests)
    t=-neg
    pos=sum(y for _,y in samples)
    return dict(threshold=t,hex=t.hex(),unique=len(values),candidates=len(grid),
        ties=sum(x[0]==e for x in tests),errors=e,tp=pos-e+fp,fp=fp,fn=e-fp,tn=len(samples)-pos-fp)

def main(a,b,tok,w):
    r=w/'public/reports/007'
    for n,d in read(w/'private/lock.json')['code'].items():assert sha((here/n).read_bytes())==d
    assert sha(tok.read_bytes())==read(a/'run/config.json')['files']['tokenizer.json']
    v=vocabulary(tok)
    rev=index(v)
    template=read(a/'run/template.json')
    schema=read(a/'run/schema.json')
    inputs=read(a/'run/input.json')
    pred=read(a/'predictions.json')
    ref=read(b/'private/units.json')['units']
    gold=read(a/'answers/gold.json')
    records=[]
    counts={}
    for i,q in enumerate(inputs):
        key=q['key']
        t=q['service']
        rec=read(a/'returned'/f'q{i:03}.json')
        assert rec['key']==key
        for j,k in zip(('IA','IB'),schema[t]['fields'],strict=True):
            part=rec['groups'][j]
            assert reconstruct(q,part,schema,v,rev,j,template)==pred[key]['groups'][j]
            _,keys,s=prepare(q,schema,j,template)
            lang=languages(keys,s,j)[0]
            tab={tuple(h):z for h,z,_ in part['rows']}
            path=part['paths'][0]
            raw,f=replay(lang,path,[tab[tuple(path[:n])] for n in range(len(path))],v,rev,trace=part['traces'][0])
            assert f['b']==min(x[3] for x in part['traces'][0] if x[3] is not None)
            z=ref[key]['margins'][k]
            assert (z['gap'],z['m'],z['has'])==(f['g'],f['m'],f['has'])
            y=gold[key]['answer']
            p=normalized(raw,s)
            assert p=={x:d for x,d in pred[key]['pred']['I'].items() if x==k}
            count=counts.setdefault(t,{}).setdefault(k,[0,0])
            if f['has']:
                assert f['g']==f['m']
                count[int(k in y)]+=1
                records.append((key,t,k,p[k],k in y,f))
    assert len(records)==106 and sum(x[4] for x in records)==43
    assert sum(gold[i]['answer'].get(k)==val for i,t,k,val,y,f in records)==40
    auc=Counter((a['g']>b['g'])-(a['g']<b['g']) for *_,u,a in records if u for *_,v,b in records if not v)
    assert auc=={1:2622,-1:87}
    fits={s:choose([(f[s],y) for *_,y,f in records]) for s in ('g','b')}
    rates={t:{k:x[1]>x[0] for k,x in d.items()} for t,d in counts.items()}
    old=[]
    for s in ['g','b','m','I','frequency']:
        c=Counter(tp=0,fp=0,tn=0,fn=0)
        result={k:{} for k in gold}
        for i,t,k,val,y,f in records:
            keep=True if s=='I' else rates[t][k] if s=='frequency' else f[s]>fits['g' if s=='m' else s]['threshold']
            c[('t' if keep==y else 'f')+('p' if keep else 'n')]+=1
            if keep:result[i][k]=val
        correct=sum(result[k]==z['answer'] for k,z in gold.items())
        if s=='g':assert fits[s]['errors']<=12 and 96<=correct<=108
        old.append(dict(arm=s,n=len(gold),correct=correct,**c))
    stamp=dict(fits=fits,rate=rates,at=time.time())
    atomic(w/'private/fitted.json',stamp)
    for n,rows in [('old',old),('thresholds',[dict(score=s,**z) for s,z in fits.items()]),
                   ('frequency',[dict(service=t,field=label,positive=x[1],negative=x[0],keep=int(rates[t][k]))
                    for t,d in sorted(counts.items()) for label,(k,x) in zip('AB',d.items(),strict=True)])]:
        with (r/(n+'.csv')).open('x',newline='') as h:
            writer=csv.DictWriter(h,list(rows[0]),lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    print(fits,old)

if __name__=='__main__':
    assert __debug__
    main(*map(Path,sys.argv[1:]))
