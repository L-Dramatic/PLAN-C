"""Offline public aggregate reconstruction. Python standard library only."""
import itertools,json,hashlib,csv,math
from pathlib import Path
from collections import Counter,defaultdict
root=Path(__file__).resolve().parents[2]
R=root/'reports/005'
def rows(name):
    with (R/(name+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
def verify():
    if (R/'FILES.csv').exists():
        for x in rows('FILES'):
            p=root/x['path']
            assert p.resolve().is_relative_to(root)
            b=p.read_bytes().replace(b'\r\n',b'\n')
            assert hashlib.sha256(b).hexdigest()==x['sha256'] and len(b)==int(x['bytes'])
    f=rows('funnel')
    N=sum(int(r['selected']) for r in f)
    domains=Counter()
    nonempty=Counter()
    for r in f:
        d=r['service'].split('_')[0]
        domains[d]+=int(r['selected'])
        nonempty[d]+=int(r['selected'])-int(r['sel_empty'])
        for k,t in [('sel','selected'),('pool','pool')]:
            assert sum(int(r[k+'_'+x]) for x in ['A','B','AB','empty'])==int(r[t])
        assert int(r['selected'])==min(int(r['pool']),16)
    gate=N>=80 and sum(n>=8 for n in domains.values())>=4 and sum(nonempty.values())>=24 and sum(n>0 for n in nonempty.values())>=3 and N-sum(nonempty.values())>=16
    result=dict(N=N,nonempty=sum(nonempty.values()),domains=sum(x>0 for x in domains.values()),gate=gate)
    if not gate:return result
    summary={(r['stratum'],r['arm']):r for r in rows('summary')}
    services=[r['service'] for r in f if int(r['selected'])]
    for (h,k),r in summary.items():
        assert int(r['correct'])+int(r['same_wrong'])==int(r['keys'])
        assert int(r['miss'])+int(r['supplied'])==int(r['requested'])
        assert int(r['requested'])+int(r['absent'])==2*int(r['n'])
        if h=='all':
            for col in r.keys()-{'stratum','arm'}:
                assert int(r[col])==sum(int(summary['s_'+t,k][col]) for t in services)
    for r in rows('pairs'):
        x,a,b,y=(int(r[k]) for k in ('both','left','right','neither'))
        assert x+a+b+y==N and x+a==int(summary['all',r['a']]['correct']) and x+b==int(summary['all',r['b']]['correct'])
    for r in rows('reach'):
        n,x,a,b,c=(int(r[k]) for k in ['n','lost','live','success','shared'])
        assert 0<=c<=b<=a<=x<=n
    counts=defaultdict(dict)
    for r in rows('static'):
        counts[r['scope'],r['metric'],r['group'],r['service']][int(r['mask'])]=int(r['correct'])
    common='E P-U Q-U P-RAB Q-AB V P-L0 P-L4 Q-L0 Q-L4 D Dn N-AB N-BA I P-N'.split()
    agg=defaultdict(Counter)
    contrib=defaultdict(Counter)
    for r in rows('diagnostics'):
        h,k,j,t,swap=[r[x] for x in ('scope','metric','group','service','swap')]
        stat=counts[h,k,j,t]
        m=63 if j=='P' else 3
        assert set(stat)==set(range(1,m+1))
        n=int(r['n'])
        O=int(r['mixed'])+int(r['always'])
        assert n-int(r['never'])==O
        F=max(stat.values())
        best=[a for a,y in stat.items() if y==F]
        assert int(r['mask'])==min(best) and int(r['ties'])==len(best)
        B=int(r['B'])
        if h=='all':
            C=['Q-BA' if x=='Q-AB' and swap=='1' else x for x in common]
            assert B==max(int(summary['s_'+t,x][k]) for x in C)
            arms='RAB RBA ARB ABR BRA BAR'.split() if j=='P' else ['AB','BA']
            for a,name in [*[(1<<i,j+'-'+o) for i,o in enumerate(arms)],(m,j+'-U')]:
                assert stat[a]==int(summary['s_'+t,name][k])
        W=O-int(r['both'])
        assert n==O+int(r['reverse'])+int(r['neither'])
        g=O-max(F,B)
        for label,y in dict(O=O,F=F,H=O-F,G=g,W=W).items():assert int(r[label])==y
        tag='/'.join([h,k,j,swap])
        agg[tag].update({x:int(r[x]) for x in ['n','O','F','H','B','G','W','both','reverse','neither','always','never','mixed']})
        contrib[tag][t.split('_')[0]]+=g
    for tag,s in agg.items():
        d=contrib[tag]
        s['positive_domains']=sum(x>0 for x in d.values())
        s['drop_max']=s['G']-max(d.values())
        if tag.startswith('all/correct/') and tag.endswith('/0'):
            s['passes']=s['G']>=math.ceil(N/20) and s['positive_domains']>=3 and s['drop_max']>0
        s['domain_G']=dict(d)
    result['diagnostics']=dict(agg)
    result['scores']={k:int(r['correct']) for (h,k),r in summary.items() if h=='all'}
    return result
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True,indent=2))
