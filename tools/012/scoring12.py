"""Separate process. Verify the blind seal before accessing the prior answer vault."""
from base12 import *
from stats12 import summary,aggregate,folds_cost,bootstrap
from rank12 import analyse
def attach(data,labels,defs):
    assert data.keys()==labels.keys()
    for k,u in data.items():
        role=dict(zip(original[u['t']][1:],'AB'))
        gold=labels[k]
        y={role[j]:x for j,x in gold['answer'].items()}
        assert all(isinstance(x,str) for x in y.values())
        u['y']=y
        for n in ['explicit','added']:u[n]=[role[j] for j in gold[n]]
        assert set(u['explicit'])=={j for j,x in y.items() if x.casefold()==defs[u['t']][j].casefold()}
        assert not set(u['added'])&y.keys()
        for o,path in u['paths'].items():
            if o in ['IA','IB']:continue
            for m,x in path['pred'].items():u[o+'.'+m]=x
            u[o+'.O']={j:x for j,x in path['p'].items() if j in y}
def history(groups):
    differences=[]
    for r in rows(RR/'summary.csv'):
        t,m=r['scope'],r['arm']
        ls=groups[t]
        z=summary(ls,m)
        upper=sum(u[m.split('.')[0]+'.O']==u['y'] for u in ls)
        z.update(upper=upper,filter_loss=upper-z['correct'],unreachable=len(ls)-upper)
        for k,v in z.items():
            if str(v)!=r[k]:differences.append([t,m,k,v,r[k]])
    for r in rows(RR/'fields.csv'):
        t,m,j=r['scope'],r['arm'],r['field']
        c=Counter()
        for u in groups[t]:
            p,y=u[m].get(j),u['y'].get(j)
            c.update(n=1,need=int(y!=None),absent=int(y==None),extra=int(p!=None and y==None),
                     missing=int(p==None and y!=None),supplied=int(y!=None and p!=None),
                     wrong=int(p!=None and y!=None and p!=y),correct=int(p==y),
                     explicit=int(j in u['explicit']),implicit=int(j in u['added']),
                     explicit_ok=int(j in u['explicit'] and p==y),implicit_extra=int(j in u['added'] and p!=None))
        for k,v in c.items():
            if r[k]!='NA' and str(v)!=r[k]:differences.append([t,m,j,k,v,r[k]])
    return dict(summary=len(rows(RR/'summary.csv')),fields=len(rows(RR/'fields.csv')),differences=differences)
def proof(groups,out):
    ls,main=groups[F],groups['main']
    for x in ('digit','word','zero','bags','overlap','both_forms'):
        def hit(u):
            d=u['flags']
            if x=='overlap':return d['zero'] and d['bags']
            if x=='both_forms':return d['word'] and d['digit']
            return d[x]
        out['lexical'].append(dict(feature=x,n=len(ls),tp=sum(hit(u) and 'A' in u['y'] for u in ls),
             fp=sum(hit(u) and 'A' not in u['y'] for u in ls),fn=sum(not hit(u) and 'A' in u['y'] for u in ls)))
    def ok(sub,m):return sum(u[m]==u['y'] for u in sub)
    def cnt(j,x):return sum(u['y'].get(j)==x for u in ls)
    ab=[u for u in main if 'B' in u['y'] and u['AB.G'].get('B')==u['y']['B']]
    upperA=len(ls)-sum('A' in u['y'] and 'A' not in u['V.C'] for u in ls)
    upperB=len(ls)-sum('B' not in u['y'] and 'B' in u['V.C'] for u in ls)
    upperH=ok(groups[H],'V.O')
    exceptions=[u for u in main if u['BA.C']==u['y'] and u['V.M']!=u['y']]
    assert all(u['V.O']!=u['y'] for u in exceptions)
    observed=dict(A_zero=cnt('A','0'),B_default=cnt('B','Economy'),AB_B_risk=len(ab),AB_B_loss=sum('B' not in u['AB.C'] for u in ab),
         A_bound=upperA,B_bound=upperB,hotel_O=upperH,total_A=upperA+upperH,total_B=upperB+upperH,
         M_floor=ok(main,'BA.C')-(len(main)-ok(main,'V.O')),M_loss=len(exceptions),M=ok(main,'V.M'),
         states=sum(len(u['y']) for u in main),nonempty=sum(bool(u['y']) for u in main))
    for t,x in groups.items():
        out['states'].append(dict(scope=t,n=len(x),**{'count'+str(i):sum(len(u['y'])==i for u in x) for i in range(3)}))
    return observed
def decision(out):
    def val(t,m,key='correct'):return next(r[key] for r in out['summary'] if r['scope']==t and r['arm']=='V.'+m)
    def diff(t,m,key='correct'):return val(t,'F',key)-val(t,m,key)
    lost=sum(r['lost'] for r in out['risk'] if r['scope']=='main' and r['arm']=='V.F')
    ok=all(diff('main',m)>=5 and min(diff(t,m) for t in primary)>=0 and diff('main',m,'nonempty_ok')>=0 for m in ('S','C')) and not lost
    simple=[m for m in ('Uhigh','L4','LN','LV') if diff('main',m)<=0 or diff('main',m,'nonempty_ok')<0]
    old=[m for m in ('R','M') if diff('main',m)<=0]
    ranks={r['service']+'.'+r['field']:('insufficient' if not r['supported'] else 'reversal' if r['flips'] else 'no_counterexample')
        for r in out['ranking'] if r['subset']=='same' and r['score']=='s'}
    return dict(screen=ok,lost=lost,simple=simple,old=old,ranks=ranks)
def main():
    lock=gate()
    seal=read(D/'seal.json')
    assert seal['freeze']==digest(D/'freeze.json') and seal['forecast']==digest(D/'forward.json')==digest(D/'reverse.json')
    assert seal['access']==digest(R/'access.csv') and lock['defaults']==digest(D/'defaults.json')
    assert read(P/'decision.json')['tables']==digest(P/'tables.json')
    assert read(P/'terminal.json')['sample']==digest(P/'sample.json')
    for n,h in read(P/'sample.json')['files'].items():assert digest(L/n)==h
    data=read(D/'forward.json')
    attach(data,read(L/'vault/gold.json'),read(D/'defaults.json'))
    groups=subgroups(data)
    report=history(groups)
    put(D/'history.json',report)
    assert not report['differences']
    out=defaultdict(list)
    checks=proof(groups,out)
    aggregate(groups,out)
    for t in original:
        for j in 'AB':analyse(t,groups[t],j,out)
    folds_cost(groups,out)
    bootstrap(groups,out)
    gates=decision(out)
    put(D/'tables.json',out)
    put(D/'decision.json',dict(at=now(),history=report,proof=checks,gates=gates,seal=digest(D/'seal.json'),tables=digest(D/'tables.json')))
    assert time.time()<lock['clock']['stop']
    print(checks,gates)
if __name__=='__main__':
    assert __debug__
    main()
