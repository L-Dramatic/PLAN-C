"""Separate private recomputation, using original USER rows and frozen fold membership."""
from common15 import *
import re
from worker15 import p
def tokens(t,digit=False):
    if digit:t=re.sub(r'\b(zero|one|two|three|four|five)\b',lambda m:str('zero one two three four five'.split().index(m[0])),t.lower())
    return tuple(re.findall(r'[a-z]+|\d+',t.lower(),flags=re.ASCII))
def windows(lines,n):
    for x in lines:
        for j in range(len(x)+1-n):yield x[j:j+n]
def mark(u,v):
    lines=u['lines'] if v=='U' else u['lines'][-1:]
    z=[tokens(s) for s in lines]
    def hits(digit):
        index=defaultdict(set)
        for value in u['values']:
            for x in ([value] if digit else p.words()[value]):index[tokens(x,digit)].add(value)
        results=[]
        for i,s in enumerate(lines):
            w=tokens(s,digit)
            for j in range(len(w)):
                for l in sorted(set(map(len,index))):
                    t=w[j:j+l]
                    if len(t)==l and t in index:results.append(((i,j+l,l),t,index[t]))
        results.sort(reverse=True)
        return (set().union(*(q[2] for q in results)),results[0][1] if results else None)
    exact,_=hits(True)
    aliases,w=hits(False)
    return dict(lines=z,exact=exact,aliases=aliases,w=None if exact else w,grams=set(itertools.chain.from_iterable(windows(z,n) for n in [1,2,3])))
def bag(u):
    ls=set()
    for t in u['lines']:
        w=tokens(t,True)
        ls.update(('USER','u',x) for x in w)
        ls.update(('USER','b',x,y) for x,y in zip(w,w[1:]))
        s=' '.join(w)
        for n in (3,4):ls.update(('USER',str(n),s[j:j+n]) for j in range(len(s)-n+1))
    return ls
def nearest(bags,tr,k,data):
    df=Counter(itertools.chain.from_iterable(bags[j] for j in tr))
    weight={f:1+math.log((len(tr)+1)/(c+1)) for f,c in df.items()}
    def norm(j):
        features=bags[j].intersection(weight)
        l=math.sqrt(math.fsum(weight[f]**2 for f in sorted(features)))
        return {f:weight[f]/l for f in features}
    q=norm(k)
    ranks=[]
    for j in tr:
        d=norm(j)
        ranks.append([j,round(math.fsum(q[f]*d[f] for f in sorted(q.keys()&d.keys())),12)])
    ranks.sort(key=lambda z:(-z[1],z[0]))
    top=[r for i,r in enumerate(ranks) if r[1]>0 and (i<3 or r[1]==ranks[2][1])]
    scores=defaultdict(list)
    for j,r in top:scores[data[j]['y']].append(r*r)
    votes={y:round(math.fsum(s),12) for y,s in scores.items()}
    leaders=[y for y in votes if votes[y]==max(votes.values())]
    return dict(neighbors=top,n=len(top),zero=not q,rank=ranks,value=leaders[0] if len(leaders)==1 else None,tied=len(leaders)>1,positive=sum(v>0 for j,v in ranks))
def check_predictions(data,fore):
    bags={k:bag(u) for k,u in data.items()}
    totals=Counter()
    for v in 'TU':
        marks={k:mark(u,v) for k,u in data.items()}
        for i in range(5):
            src=rd(S/(v+str(i)+'.json'))
            saved=rd(V/(v+str(i)+'forward.json'))
            for s,result in saved['tables'].items():
                tr=[k for k,u in data.items() if u['s']==s and u['fold']!=i]
                te=[k for k,u in data.items() if u['s']==s and u['fold']==i]
                rt,gt=defaultdict(Counter),defaultdict(Counter)
                for k in tr+te:
                    q=marks[k]
                    u=data[k]
                    row=src['train' if k in tr else 'test'][k]
                    assert row['lines']==(u['lines'] if v=='U' else u['lines'][-1:])
                    if k in te:assert 'y' not in row
                    else:
                        assert row['y']==u['y']
                        if not q['exact']:
                            if q['w']:rt[q['w']][u['y']]+=1
                            for t in q['grams']:gt[t][u['y']]+=1
                for key,table in [('R',rt),('G',gt)]:
                    assert table=={tuple(w):dict(c) for w,c in result[key]}
                    totals[key+'_entries']+=len(table)
                for k in te:
                    u=data[k]
                    x=fore[k][v]
                    q=marks[k]
                    assert set(x['exact'])==q['exact'] and set(x['aliases'])==q['aliases'] and tuple(x['winner'] or [])==(q['w'] or ())
                    c=rt.get(q['w'],Counter())
                    y=next((j for j,n in c.items() if j!=None and c.total()>1 and n>c.total()-n),None)
                    a=u['pred']['A-'+v]
                    r=a if y==None else y
                    assert (a,c.total(),y,r)==(x['A'],x['support'],x['major'],x['R'])
                    g=r
                    if not q['exact'] and a==None:
                        pool=[t for t in q['grams'] if t in gt and gt[t].total()>1 and len(gt[t])==1 and None not in gt[t]]
                        if pool:
                            size=max(gt[t].total() for t in pool)
                            width=max(len(t) for t in pool if gt[t].total()==size)
                            wins={t for t in pool if (gt[t].total(),len(t))==(size,width)}
                            assert wins=={tuple(z[2]) for z in x['ties']}
                            values=set().union(*(set(gt[t]) for t in wins))
                            if len(values)==1:g=values.pop()
                    assert g==x['G']
                    assert fore[k]['pred']['R-'+v]==r and fore[k]['pred']['G-'+v]==g
                    totals['queries']+=1
                    if v=='U':
                        j=a
                        kn=u['pred']['K-U']
                        if a!=None and not u['M'] and kn!=None:j=kn
                        ex=a
                        if q['w']:
                            omit={j for j in tr if q['w'] in windows(marks[j]['lines'],len(q['w']))}
                            assert omit==set(x['excluded'])
                            left=set(tr)-omit
                            ans=nearest(bags,left,k,data)
                            assert ans==x['after']
                            totals['exclusion_queries']+=1
                            totals['exclusion_edges']+=len(left)
                            if ans['value']!=None:ex=ans['value']
                        assert [fore[k]['pred'][b] for b in ['J','J-rest','J-excl']]==[j,j if dom(u)=='Restaurants' else a,ex]
    return totals
def main():
    data,pairs,fore=assets()
    counts=check_predictions(data,fore)
    tables=rd(V/'tables.json')
    gold=rd(V/'oracle.json')
    for k,u in data.items():u['pred'].update(fore[k]['pred'])
    def match(u,g):
        return g in ['all',u['s'],dom(u),'hit' if u['M'] else 'nohit'] or g=='text' and dom(u)!='Music' or g=='noRestaurants' and dom(u)!='Restaurants' or g=='explicit' and u['y']==u['d']!=None
    def val(u,z,m):return None if m=='equiv' and z==u['d'] else z
    def good(k,a,m):
        u=data[k]
        return val(u,u['y'],m)==val(u,u['pred'][a],m)
    for r in tables['summary']:
        a,m=r['arm'],r['mode']
        conf=Counter((val(u,u['y'],m),val(u,u['pred'][a],m)) for u in data.values() if match(u,r['scope']))
        def n(f):return sum(c for (y,x),c in conf.items() if f(y,x))
        assert conf.total()==r['n'] and n(lambda y,x:y==x)==r['correct']
        assert n(lambda y,x:y==None and x!=None)==r['extra']==r['fp']
        assert n(lambda y,x:x==None and y!=None)==r['missing']==r['fn']
        assert n(lambda y,x:x!=y and None not in (x,y))==r['wrong']
        assert n(lambda y,x:None not in (x,y))==r['tp']
    for r in tables['H0']:
        ls=[tuple(good(k,r['arm'],r['mode']) for k in q) for q in pairs if match(data[q[0]],r['scope'])]
        assert [ls.count(x) for x in itertools.product([True,False],repeat=2)]==[r[n] for n in ['both','pos_only','neg_only','neither']]
    for name in ['paired','pair_contrast']:
        for r in tables[name]:
            ls=[tuple(all(good(k,a,r['mode']) for k in q) for a in [r['a'],r['b']]) for q in (pairs if name=='pair_contrast' else [[k] for k in data]) if match(data[q[0]],r['scope'])]
            assert [ls.count(x) for x in itertools.product([True,False],repeat=2)]==[r[n] for n in ['both','left','right','neither']]
    for r in gold['oracle']:
        ls=[data[k] for k,b in pairs] if r['scope']=='H0' else list(data.values())
        c=Counter()
        sets=defaultdict(list)
        for u in ls:
            q=mark(u,'U')
            for m in ['strict','equiv']:
                c[m]+=any(val(u,x,m)==val(u,u['y'],m) for x in q['exact']|q['aliases']|{None})
            c['presence']+=bool(u['pred']['A-U'])==bool(u['y'])
            c['union']+=u['y'] in (u['pred']['A-U'],u['pred']['K-U'])
            if q['w']:sets[u['s'],q['w']].append(u)
            else:c['mapping']+=u['pred']['A-U']==u['y']
        for block in sets.values():c['mapping']+=max(sum(u['y']==v for u in block) for v in block[0]['values'])
        assert all(c[k]==r['candidate' if k=='strict' else k] for k in ['strict','equiv','presence','union','mapping'])
    put(D/'independent.json',dict(at=now(),differences=0,tolerance='exact after round12',**counts,**{k:len(tables[k]) for k in ['summary','H0','paired','pair_contrast']},oracle_rows=len(gold['oracle'])))
