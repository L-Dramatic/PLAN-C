"""Post-seal audit only. Reconstruct checks without the scoring or forecasting modules."""
import json,os,math,re,hashlib,sys
from pathlib import Path
from collections import Counter
from bisect import bisect_left,bisect_right
root=Path(os.environ['PC012'])
folder=root/'private'
previous=root.parent/'PlanC-011-1506269539'
def read(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check():
    assert __debug__
    lock=read(folder/'freeze.json')
    seal=read(folder/'seal.json')
    decision=read(folder/'decision.json')
    assert lock['at']<seal['at']<decision['at']
    assert digest(folder/'tables.json')==decision['tables']
    assert digest(folder/'forward.json')==seal['forecast']==digest(folder/'reverse.json')
    table=read(folder/'tables.json')
    data=read(folder/'forward.json')
    mapping=read(previous/'vault/mapping.json')
    labels=read(previous/'vault/gold.json')
    old=read(previous/'private/forward.json')['units']
    setup=read(previous/'private/freeze.json')
    schema=read(previous/'run/schema.json')
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'006'))
    from rules import lexical
    cut={k:float.fromhex(v) for k,v in lock['cut_hex'].items()}
    ts={'A':cut['tau'],'B':cut['b']}
    ys={}
    pp={}
    ds={}
    names=['Flights_3','Hotels_4','Hotels_1','Restaurants_2']
    groups={t:sorted(k for k,u in mapping.items() if u['service']==t) for t in names}
    groups['main']=groups[names[0]]+groups[names[1]]
    def normalize(line):
        for i,s in enumerate('zero one two three four five'.split()):line=re.sub(r'\b'+s+r'\b',str(i),line.lower())
        return line
    def words(line):return ' '+' '.join(re.findall(r'\d+|[a-z]+',normalize(line),re.ASCII))+' '
    checked=0
    for k,row in mapping.items():
        t=row['service']
        x=old[row['key']]['paths']
        gold=labels[k]['answer']
        ys[k]={j:gold[v] for j,v in zip('AB',setup['original'][t][1:]) if v in gold}
        ds[k]={}
        pp[k]={}
        for o in ['AB','I','BA','V']:
            if o not in x:continue
            p=x[o]['p']
            pr=data[k]['paths'][o]['pred']
            pp[k].update({o+'.'+m:y for m,y in pr.items()})
            pp[k][o+'.O']={j:p[j] for j in ys[k] if j in p}
            if o not in ['BA','V']:continue
            ds[k][o]={j:g if j in p else -g for j,g in x[o]['g'].items()}
            assert pr['C']=={j:p[j] for j in 'AB' if ds[k][o][j]>ts[j]}
            if t==names[-1]:continue
            s=t if o=='BA' else setup['variant'][t][0]
            turns=[('USER',normalize(v)) for a,v in row['turns'] if a=='USER']
            keys=schema[s]['fields']
            hit=lexical(turns,keys)
            assert pr['LN']=={j:p[j] for j,n in zip('AB',keys) if j in p and n in hit}
            assert pr['LV']=={j:v for j,v in p.items() if any(words(v) in words(line) for _,line in turns)}
            if t==names[0]:
                lines=[v.lower() for a,v in row['turns'] if a=='USER']
                tokens=set(re.findall(r'\w+',' '.join(lines)))
                keep=bool(tokens&{'0','zero'})
                assert keep==data[k]['flags']['zero']
                assert bool(tokens&{'bag','bags','baggage','luggage','suitcase','suitcases'})==data[k]['flags']['bags']
                test={j:v for j,v in p.items() if (keep if j=='A' else 'B' in pr['L4'])}
                assert test==pr['ZL']
            checked+=1
    offsets=0
    for t in names[:3]:
        for i,k in enumerate(groups[t]):
            assert data[k]['fold']==i%2
            refs=groups[t][1-i%2::2]
            assert k not in refs
            pred=pp[k]
            assert pred['V.R']==pred['BA.C']
            assert pred['V.M']=={j:pred['V.raw'][j] for j in pred['V.raw'].keys()&pred['BA.C'].keys()}
            for m in 'SF':
                expected={}
                for j in 'AB':
                    js='AB' if m=='S' else j
                    d=math.fsum(ds[w][o][h]*sign for w in refs for h in js for o,sign in [('V',1),('BA',-1)])/(len(refs)*len(js))
                    assert d==data[k]['shift'][m][j]['d']
                    if j in pred['V.raw'] and ds[k]['V'][j]>ts[j]+d:expected[j]=pred['V.raw'][j]
                    offsets+=1
                assert expected==pred['V.'+m]
    for r in table['summary']:
        keys=groups[r['scope']]
        pairs=[(pp[k][r['arm']],ys[k]) for k in keys]
        assert r['correct']==sum(x==y for x,y in pairs)
        assert r['nonempty_ok']==sum(x==y!={} for x,y in pairs)
        assert r['extra']==sum(j not in y for x,y in pairs for j in x)
        assert r['missing']==sum(j not in x for x,y in pairs for j in y)
        assert r['wrong']==sum(j in x and y[j]!=x[j] for x,y in pairs for j in y)
    n=0
    for r in table['ranking']+table['single']:
        oset=[r['subset']] if r['subset'] in ('V','BA') else ['BA','V']
        j=r['field']
        for o in oset:
            left,right=[],[]
            for k in groups[r['service']]:
                y=ys[k].get(j)
                vs=[pp[k][v+'.raw'].get(j) for v in oset]
                if r['subset']!='all' and (None in vs or y!=None and set(vs)!={y}):continue
                if r['subset']=='same' and len(set(vs))>1:continue
                x=data[k]['paths'][o]['sc'][j][r['score']]
                (right if y is None else left).append(x)
            right.sort()
            assert (len(left),len(right))==(r['pos'],r['neg'])
            num=sum(bisect_left(right,x)+bisect_right(right,x) for x in left)
            assert r[o+'_auc']==(num/(2*r['pairs']) if r['pairs'] else 'NA')
            n+=1
    rng=__import__('random').Random(12)
    hist=[Counter() for r in table['intervals']]
    effects=[[int(pp[k][r['a']]==ys[k])-int(pp[k][r['b']]==ys[k]) for k in groups['main']] for r in table['intervals']]
    for _ in range(10000):
        counts=Counter([rng.choice(range(91)) for _ in range(91)]+[rng.choice(range(91,120)) for _ in range(29)])
        for z,d in zip(hist,effects):z[sum(mult*d[i] for i,mult in counts.items())]+=1
    for z,r in zip(hist,table['intervals']):
        assert z=={x['delta']:x['count'] for x in table['histogram'] if (x['a'],x['b'])==(r['a'],r['b'])}
    return dict(lexical_paths=checked,cut_checks=offsets,summary=len(table['summary']),auc=n,histograms=len(hist),differences=0)
if __name__=='__main__':print(json.dumps(check()))
