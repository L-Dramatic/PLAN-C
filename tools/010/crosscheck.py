"""Private second pass, after scoring. Independent threshold search, filters and effects."""
import json,os,csv,hashlib,math
from pathlib import Path
from collections import Counter,defaultdict
from fractions import Fraction
W=Path(os.environ['PC010'])
D=W/'private'
R=W/'public/reports/010'
def read(p):return json.loads(p.read_bytes())
def table(n):return list(csv.DictReader((R/(n+'.csv')).open()))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prev(n):return W.parent/('PlanC-'+n+'-1506269539')
def solve(xs):
    vals=sorted(set(v for v,_ in xs))
    tests=[-1. if vals[0]==0 else 0.,vals[-1]]
    for i,v in enumerate(vals[1:]):
        m=(v+vals[i])/2
        tests.append(m if m<v else vals[i])
    def loss(t):
        fail=[y for x,y in xs if (x>t)!=y]
        return len(fail),fail.count(False),-t
    return min(tests,key=loss)
def main():
    assert __debug__
    seal=read(D/'scored.json')
    assert seal['seal']==sha(D/'seal.json')
    for n,h in seal['outputs'].items():assert sha(R/(n+'.csv'))==h
    meta=read(D/'inventory.json')
    tau=6.586847305297852
    o5=read(D/'old_units.json')['units']
    y5=read(prev('005')/'answers/gold.json')
    cuts=read(D/'cuts.json')
    data=defaultdict(list)
    for k,x in o5.items():
        for o,u in x.items():
            for j in u['p']:
                data[o,meta['005'][k][0],j].append((u['score'][j]['s'],j in y5[k]['answer']))
    for o in ('AB','BA'):
        assert solve([v for (a,t,j),ls in data.items() if a==o for v in ls])==cuts['J'][o]
        for t,fields in cuts['keys'].items():
            for j in fields:
                xs=data[o,t,j]
                ok=lambda f:min([sum(y==v for _,y in data[f,t,j]) for v in [True,False]])>=2
                target=solve(xs) if ok(o) else tau
                assert target==cuts['F'][o][t][j]
                assert (target if ok('AB') and ok('BA') else tau)==cuts['K'][o][t][j]
    effects=defaultdict(list)
    summary=Counter()
    same=Counter()
    maxdev=0
    for n in ['009','007']:
        full=n=='009'
        raw=read(prev(n)/'private/reverse.json') if full else read(prev('008')/'private/analysis_reverse.json')['units']
        y=read(prev(n)/'private/gold.json')
        for k,u in raw.items():
            t=meta[n][k][0]
            truth=y[k]['answer']
            results={}
            for o in (['BA','AB'] if full else ['BA']):
                a,b=cuts['keys'][t][::1 if o=='AB' else -1]
                p=u[o]['p'] if full else u['p']['N']
                sc=u[o]['score'] if full else u['score']['N']
                for mode in 'JFK':
                    for f in ('AB','BA'):
                        c=cuts[mode][f]
                        results[mode+'.'+f+'.'+o]={j:x for j,x in p.items() if sc[j]['s']>(c if mode=='J' else c[t][j])}
                if not full:continue
                other=u[o+'_alt']
                T=int(a in p)
                for m,arm in [('g',o+'.g'),('F',o+'.field')]:
                    v=u['out'][arm]
                    h=tau if m=='g' else cuts['F']['BA'][t][b]
                    z=other['p'].get(b) if other['score'][b]['s']>h else None
                    cn=int(v.get(b)==truth.get(b))
                    ca=int(z==truth.get(b))
                    effects[m,o,t].append((T,(2*T-1)*(cn-ca),int(v.get(a)==truth.get(a)),cn,ca))
                ids=sorted(i for i in raw if raw[i]['service']==t)
                def delta(i):
                    z=raw[i]
                    return (1 if a in z[o]['p'] else -1)*(z[o]['score'][b]['s']-z[o+'_alt']['score'][b]['s'])
                opp=ids[1-ids.index(k)%2::2]
                assert len(opp)==10 and k not in opp
                mu=math.fsum(map(delta,opp))/10
                v=u['out'][o+'.field']
                for name,d in [('mean',mu),('center',delta(k))]:
                    val=sc[b]['s']+(.5-T)*d
                    obj={a:v[a]} if a in v else {}
                    if b in p and val>cuts['F']['BA'][t][b]:obj[b]=p[b]
                    results[name+'.'+o]=obj
            for arm,p in results.items():
                summary[n,arm]+=int(p==truth)
                same[n,arm]+=int(p==truth and bool(truth))
    for row in table('summary'):
        key=row['batch'],row['arm']
        if row['scope']=='all' and key in summary:
            assert (summary[key],same[key])==(int(row['correct']),int(row['nonempty_ok']))
    for row in table('effect'):
        if not row['scope'].startswith('s_'):continue
        vals=effects[row['rule'],row['order'],row['scope'][2:]]
        p=Fraction(sum(x[0] for x in vals),len(vals))
        for metric in ('H','Hobj'):
            h=sum((T-p)*d*(w if metric=='Hobj' else 1) for T,d,w,_,_ in vals)
            maxdev=max(maxdev,abs(float(h)-float(row[metric])))
        assert maxdev==0
    for row in table('branch'):
        if row['stratum']=='all' and row['rule']!='same':
            vals=[v for (m,o,t),ls in effects.items() if m==row['rule'] and o==row['order'] for v in ls]
            assert sum(w*max(c,a) for _,_,w,c,a in vals)==int(row['upper'])
    matched=0
    for n,prior in [('009','009'),('007','008')]:
        hist={(r['scope'],r['arm']):r for r in csv.DictReader(Path('reports',prior,'summary.csv').open())}
        for row in table('summary'):
            if row['batch']!=n:continue
            name=row['arm']
            if n=='009':name={'F.BA.BA':'BA.field','F.BA.AB':'AB.field','J.BA.BA':'BA.joint','J.BA.AB':'AB.joint'}.get(name,name)
            else:name={'BA':'N','BA.g':'N.g','L4.BA':'L4.N','J.BA.BA':'joint'}.get(name,name)
            h=hist.get((row['scope'],name))
            if h:
                for x in 'n correct keys same_wrong requested absent extra missing supplied wrong empty false_empty nonempty nonempty_ok'.split():
                    assert row[x]==h[x],(name,x)
                    matched+=1
    print(json.dumps(dict(cut_cells=30,arms=len(summary),correct_difference=0,nonempty_difference=0,
        effect_cells=2*len(effects),max_effect_difference=maxdev,history_cells=matched,history_mismatch=0)))
if __name__=='__main__':main()
