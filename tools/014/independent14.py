"""Independent post-seal audits. Verify all ranked edges and decisions from training-only weights."""
from shared14 import *
from run14 import load
def checkrank(src,pred):
    train=src['train']
    tr={}
    def features(turns):
        z=set()
        for who,text in turns:
            s=text.lower()
            for i,w in enumerate('zero one two three four five'.split()):
                s=re.sub(r'(?<!\w)'+w+r'(?!\w)',str(i),s)
            words=re.findall(r'[a-z]+|[0-9]+',s)
            for i,w in enumerate(words):
                z.add((who,'u',w))
                if i:z.add((who,'b',words[i-1],w))
            line=' '.join(words)
            for j in range(len(line)):
                for length in (3,4):
                    if j+length<=len(line):z.add((who,str(length),line[j:j+length]))
        return z
    def unit(x,weights):
        ls=sorted(features(x).intersection(weights))
        den=math.sqrt(math.fsum(weights[k]**2 for k in ls))
        return {k:weights[k]/den for k in ls}
    for s,ls in pred['weights'].items():
        group={k:r for k,r in train.items() if r['route']==s}
        freq=Counter()
        for r in group.values():freq.update(features(r['x']))
        weights={tuple(k):v for k,v in ls}
        assert weights=={w:1+math.log((len(group)+1)/(n+1)) for w,n in freq.items()}
        tr[s]=weights,{k:unit(v['x'],weights) for k,v in group.items()}
    n=0
    for k,x in src['test'].items():
        weights,vec=tr[x['route']]
        u=unit(x['x'],weights)
        expected=pred['results'][k]
        scores=[]
        for key,z in vec.items():
            dot=math.fsum(w*z[f] for f,w in u.items() if f in z)
            scores.append([key,round(dot,12)])
        scores.sort()
        scores.sort(key=lambda x:x[1],reverse=True)
        n+=len(scores)
        assert scores==expected['rank'] and (not u)==expected['zero']
        near=[]
        for num,(a,v) in enumerate(scores):
            if v<=0 or (num>=3 and v!=scores[2][1]):break
            near.append([a,v])
        assert near==expected['neighbors']
        sums={c:round(math.fsum(v*v for a,v in near if train[a]['label']==c),12) for c in {train[a]['label'] for a,v in near}}
        win=sorted(sums.values(),reverse=True)
        choice=next(c for c,v in sums.items() if v==win[0]) if win and win.count(win[0])==1 else None
        assert choice==expected['value']
    return n
def main():
    data,pairs=load()
    dec=read(D/'decision.json')
    assert dec['tables']==digest(V/'tables.json')
    out=read(V/'tables.json')
    n=0
    for name,r in read(D/'forward.json').items():
        if not name.startswith('knn'):continue
        assert digest(S/(name+'.json'))==r['input']
        src=read(S/(name+'.json'))
        v=name.split('_')[1]
        for part in ['train','test']:
            for k,z in src[part].items():
                u=data[k]
                assert (part=='test')==(u['fold']==int(name[-1]))
                assert z['x']==project(u['turns'])[v] and z['route']==u['s']
                if part=='test':assert set(z)=={'x','route'}
                else:assert z['label']==u['y']
        n+=checkrank(src,read(V/(name+'_reverse.json')))
    gs=groups(data)
    ps=pairsets(data,pairs)
    for a,b in pairs:assert data[a]['fold']==data[b]['fold']
    assert all(len({u['fold'] for u in data.values() if u['template']==t})==1 for t in {u['template'] for u in data.values()})
    for mode in modes:
        correct={}
        for a in arms:
            good=set()
            for k,u in data.items():
                def same(x):return x if mode=='strict' or x!=u['d'] else None
                if same(u['y'])==same(u['pred'][a]):good.add(k)
            correct[a]=good
        for x in out['summary']:
            if x['mode']!=mode:continue
            ls=gs[x['scope']]
            assert len(correct[x['arm']].intersection(ls))==x['correct'] and len(ls)==x['n']
            f=sum((data[k]['y']==None or (mode=='equiv' and data[k]['y']==data[k]['d'])) and k not in correct[x['arm']] for k in ls)
            assert f==x['extra']
        for x in out['H0']:
            if x['mode']!=mode:continue
            seq=ps[x['scope']]
            good=correct[x['arm']]
            assert x['both']==sum({a,b}<=good for a,b in seq)
            assert x['positive']==sum(a in good for a,b in seq) and x['negative']==sum(b in good for a,b in seq)
        for tab in ['paired','pair_contrast']:
            for x in out[tab]:
                if x['mode']!=mode:continue
                def wins(a):
                    if tab=='paired':return correct[a].intersection(gs[x['scope']])
                    return {(l,r) for l,r in ps[x['scope']] if {l,r}<=correct[a]}
                l,r=wins(x['a']),wins(x['b'])
                assert [len(l&r),len(l-r),len(r-l),x['n']-len(l|r)]==[x[k] for k in ('both','left','right','neither')]
    for x in out['collisions']:
        def rec(u):
            turns=u['turns']
            v=x['view']
            if v=='T':turns=[turns[-1]]
            if v=='Uall':turns=[t for t in turns if t[0]=='USER']
            if v=='P':turns=turns[max(len(turns)-2,0):]
            if x['normal']:turns=[[a,' '.join(t.casefold().split())] for a,t in turns]
            y=u['y'] if x['mode']=='strict' or u['y']!=u['d'] else None
            return compact([u['s'],turns]),y
        ls=sorted((rec(data[k]) for k in gs[x['scope']]),key=lambda x:x[0])
        groups2=[Counter(y for _,y in z) for _,z in itertools.groupby(ls,key=lambda x:x[0])]
        assert x['lower']==len(ls)-sum(z.most_common(1)[0][1] for z in groups2)
        assert len(groups2)==x['groups'] and x['conflicts']==sum(len(z)>1 for z in groups2)
    put(D/'independent.json',dict(at=now(),edges=n,queries=len(data)*4,
        **{k:len(out[k]) for k in ('summary','H0','paired','pair_contrast','collisions')},differences=0))
if __name__=='__main__':main()
