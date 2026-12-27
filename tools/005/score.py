"""Local, sealed prediction snapshot only. Never deployed."""
import csv,sys,time,math
from collections import defaultdict
from rebuild import *
PAIRS=[('P-RAB','P-U'),('Q-AB','Q-U'),('D','P-U'),('Dn','N-AB'),
       ('N-AB','P-U'),('N-AB','Q-U'),('I','N-AB')]
def counts(a,g):
    return dict(n=1,correct=int(a==g),keys=int(a.keys()==g.keys()),requested=len(g),
        absent=2-len(g),miss=len(g.keys()-a.keys()),extra=len(a.keys()-g.keys()),
        supplied=len(a.keys()&g.keys()),wrong=sum(a[k]!=g[k] for k in a.keys()&g.keys()),
        same_wrong=int(a.keys()==g.keys() and a!=g),empty=int(not g),false_empty=int(not g and bool(a)),
        nonempty=int(bool(g)),nonempty_ok=int(bool(g) and a==g))
def division(a,b):return a/b if b else 'NA'
rates=dict(correct='n',keys='n',miss='requested',extra='absent',wrong='supplied',
           same_wrong='n',false_empty='empty',nonempty_ok='nonempty')
def table(r,n,rows):
    assert rows
    with (r/(n+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def diagnostic(matrix,baseline):
    n=len(matrix)
    if not n:return None
    cols=list(map(sum,zip(*matrix)))
    F=max(cols)
    O=sum(map(max,matrix))
    B=max(map(sum,zip(*baseline)))
    W=sum(any(x) and not any(y) for x,y in zip(matrix,baseline))
    both=sum(any(x) and any(y) for x,y in zip(matrix,baseline))
    rev=sum(not any(x) and any(y) for x,y in zip(matrix,baseline))
    return dict(n=n,O=O,F=F,H=O-F,B=B,G=O-max(F,B),W=W,reverse=rev,both=both,
        neither=n-W-rev-both,always=sum(map(min,matrix)),never=n-O,mixed=O-sum(map(min,matrix)),
        mask=cols.index(F)+1,ties=cols.count(F))
def trace(row,layout,template,j,g,rec,vocab):
    _,keys,s=prepare(row,layout,j,template)
    paths=rec['groups'][j]['paths']
    gold=dict(g)
    if j=='P':gold['intent']=layout[row['service']]['method']
    refs=[serial(gold,keys,o) for o in GROUPS[j]]
    b=b''
    for i,t in enumerate(paths[0][:-1]):
        b+=vocab[t]
        if not refs[0].startswith(b):
            live=any(x.startswith(b) for x in refs)
            success=live and b''.join(vocab[a] for a in paths[-1][:-1]) in refs
            return [1,int(live),int(success),int(success and paths[0][:i+1]==paths[-1][:i+1]),i+1]
    assert b==refs[0]
    return [0]*5
def main(w,model):
    start=time.time()
    seal=read(w/'sealed.json')
    assert seal['digest']==sha((w/'predictions.json').read_bytes())
    pred=read(w/'predictions.json')
    rows=read(w/'run/input.json')
    layout=read(w/'run/schema.json')
    template=read(w/'run/template.json')
    for n,d in read(w/'freeze.json')['hashes'].items():assert sha((w/n).read_bytes())==d
    gold=read(w/'answers/gold.json')
    assert pred.keys()==gold.keys() and len(pred)==len(rows)
    v=vocabulary(model/'tokenizer.json')
    r=w/'public/reports/005'
    names_all=list(next(iter(pred.values()))['pred'])
    units=defaultdict(list)
    human=defaultdict(Counter)
    comparisons=defaultdict(Counter)
    lexical=defaultdict(Counter)
    steps=[]
    domains=sorted({q['service'].split('_')[0] for q in rows})
    services=sorted(layout)
    cost=defaultdict(Counter)
    detail=[]
    for i,row in enumerate(rows):
        t=row['service']
        dom=t.split('_')[0]
        key=row['key']
        g=gold[key]['answer']
        fill=gold[key]['default']
        a=pred[key]
        flags=a['flags']
        fields=layout[t]['fields']
        shape=''.join(x for x,k in zip('AB',fields) if k in g) or 'empty'
        hit=set(flags['USER4'])==g.keys()
        strata=['all','s_'+t,'d_'+dom,'shape_'+shape,'L4_'+str(int(hit))]
        if not fill:strata.append('no_default')
        strata.extend('drop_'+d for d in domains if dom!=d)
        measures={k:counts(y,g) for k,y in a['pred'].items()}
        traces={}
        rec=read(w/'returned'/f'q{i:03}.json')
        for j in ('P','Q'):
            tr=trace(row,layout,template,j,g,rec,v)
            assert tr[0]==1-measures[names(j)[0]]['correct']
            traces[j]=tr
            steps.append((t,j,tr))
        for k,(calls,pre,gen) in a['cost'].items():
            cost[k].update(n=1,calls=calls,input_tokens=pre,generated=gen)
        for f in ['0','4']:
            u=set(flags['USER'+f])
            sy=set(flags['SYSTEM'+f])
            for k in fields:
                lexical[f,int(k in u),int(k in sy)].update(n=1,given=int(k in g))
            for h in strata:human[h,'L'+f].update(n=1,keys=int(u==g.keys()))
        for h in strata:
            for k,m in measures.items():human[h,k].update(m)
            for l,b in PAIRS:
                x,y=measures[l]['correct'],measures[b]['correct']
                comparisons[h,l,b].update(n=1,both=x*y,left=x*(1-y),right=y*(1-x),neither=(1-x)*(1-y))
        for mode in ['correct','keys']:
            for j in ['P','Q']:
                z=a['groups'][j]
                fixed=[measures[k][mode] for k in names(j)[:-1]]
                static=[fixed[x] for x in z['selected']]
                assert static[-1]==measures[j+'-U'][mode]
                assert max(fixed)==max(static)
                for swap in [0,1]:
                    base=[measures['Q-BA' if swap and k=='Q-AB' else k][mode] for k in C]
                    for h in ['all']+(['no_default'] if not fill else []):
                        units[h,mode,j,t,swap].append((static,base))
        detail.append([traces,measures])
    singles=[dict(stratum=h,arm=k,**m) for (h,k),m in sorted(human.items()) if k in names_all]
    table(r,'summary',singles)
    table(r,'lexical',[dict(stratum=h,arm=k,**m) for (h,k),m in sorted(human.items()) if k not in names_all])
    table(r,'mentions',[dict(rule='L'+f,user=u,system=s,n=lexical[f,u,s]['n'],given=lexical[f,u,s]['given'])
        for f in '04' for u,s in itertools.product([0,1],repeat=2)])
    table(r,'cost',[dict(arm=k,**m) for k,m in cost.items()])
    table(r,'pairs',[dict(stratum=h,a=l,b=b,**m) for (h,l,b),m in comparisons.items() if h=='all'])
    macro=[]
    for prefix in ['s_','d_','all']:
        for arm in [*names_all,'L0','L4']:
            ms=[m for (h,k),m in human.items() if h.startswith(prefix) and k==arm]
            for x,y in rates.items():
                if x not in ms[0]:continue
                z=[m[x]/m[y] for m in ms if m[y]]
                macro.append(dict(level=prefix,arm=arm,metric=x,units=len(z),mean=division(sum(z),len(z))))
    table(r,'averages',macro)
    diagnostics=[]
    masks=[]
    for (h,mode,j,t,swap),pairs in sorted(units.items()):
        xs,ys=zip(*pairs)
        d=diagnostic(xs,ys)
        diagnostics.append(dict(scope=h,metric=mode,group=j,service=t,swap=swap,**d))
        if not swap:
            for i,n in enumerate(map(sum,zip(*xs))):
                masks.append(dict(scope=h,metric=mode,group=j,service=t,mask=i+1,correct=n))
    table(r,'diagnostics',diagnostics)
    table(r,'static',masks)
    reach=[]
    for j in ['P','Q']:
        for t in ['all',*services]:
            a=[x for s,k,x in steps if k==j and t in ['all',s]]
            if a:reach.append(dict(group=j,service=t,n=len(a),**dict(zip(['lost','live','success','shared'],map(sum,zip(*a))))))
    table(r,'reach',reach)
    atomic(w/'private_score.json',dict(detail=detail,elapsed=time.time()-start))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
