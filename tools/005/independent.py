"""Independent integer audit from saved bytes, without primary scoring routines."""
from pathlib import Path
import sys,collections,json,csv,itertools,os
from rebuild import vocabulary
def main(w,model):
    def read(n):return json.loads((w/n).read_bytes())
    def rows(n):
        with (w/'public/reports/005'/(n+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
    V=vocabulary(model/'tokenizer.json')
    P=read('predictions.json')
    G=read('answers/gold.json')
    L=read('run/schema.json')
    sums=collections.defaultdict(collections.Counter)
    labels=collections.defaultdict(list)
    reach=collections.defaultdict(collections.Counter)
    ords=dict(P='RAB RBA ARB ABR BRA BAR U'.split(),Q=['AB','BA','U'],N=['AB','BA'],IA=['A'],IB=['B'])
    common='E P-U Q-U P-RAB Q-AB V P-L0 P-L4 Q-L0 Q-L4 D Dn N-AB N-BA I P-N'.split()
    for i,row in enumerate(read('run/input.json')):
        raw=read(f'returned/q{i:03}.json')['groups']
        key=row['key']
        gold=G[key]['answer']
        service=row['service']
        a,b=L[service]['fields']
        x=P[key]
        obj=x['pred'].copy()
        masks={}
        singles={}
        for j,orders in ords.items():
            group=raw[j]
            actual=[b''.join(V[z] for z in p[:-1]) for p in group['paths']]
            for name,path in zip(orders,actual,strict=True):
                norm={k:v for k,v in json.loads(path[:-1]).items() if k!='intent' and v is not None}
                if j.startswith('I'):singles.update(norm)
                else:assert norm==obj[j+'-'+name]
            if j in ['P','Q']:
                s={tuple(h):z for h,z,_ in group['rows']}
                paths=group['paths'][:-1]
                def winner(mask):
                    h=()
                    pool=[k for k in range(len(paths)) if (mask>>k)&1]
                    while len(pool)>1:
                        tok=min((paths[k][len(h)] for k in pool),key=lambda v:(-s[h][str(v)],v))
                        pool=[k for k in pool if paths[k][len(h)]==tok]
                        if tok==151645:break
                        h+=tok,
                    return min(pool)
                masks[j]=[obj[j+'-'+orders[winner(m)]] for m in range(1,1<<len(paths))]
                assert masks[j][-1]==obj[j+'-U']
                out=actual[0]
                expected=dict(intent=L[service]['method']) if j=='P' else {}
                expected.update({k:gold[k] for k in (a,b) if k in gold})
                options=[(' '+json.dumps({k:expected[k] for k in ks})+'}').encode() for ks in itertools.permutations(expected)]
                if out!=options[0]:
                    n=len(os.path.commonprefix([out,options[0]]))
                    lens=list(itertools.accumulate(len(V[z]) for z in paths[0][:-1]))
                    index=next(u for u,l in enumerate(lens) if l>n)
                    live=any(v.startswith(out[:lens[index]]) for v in options)
                    success=live and actual[-1] in options
                    shared=success and group['paths'][-1][:index+1]==paths[0][:index+1]
                    reach[j,service].update(lost=1,live=int(live),success=int(success),shared=int(shared))
        assert singles==obj['I']
        for k,o in obj.items():
            correct=o==gold
            keys=set(o)==set(gold)
            v=sums[service,k]
            v.update(n=1,correct=int(correct),keys=int(keys),empty=int(not gold),nonempty=int(bool(gold)),
                     false_empty=int(not gold and bool(o)),nonempty_ok=int(bool(gold) and correct),same_wrong=int(keys and not correct))
            for z in (a,b):
                v['requested' if z in gold else 'absent']+=1
                if z in gold and z in o:v.update(supplied=1,wrong=int(o[z]!=gold[z]))
                elif z in gold:v['miss']+=1
                elif z in o:v['extra']+=1
        for kind in ('correct','keys'):
            def ok(o):return int((o==gold) if kind=='correct' else (set(o)==set(gold)))
            for j in masks:
                for swap in (0,1):
                    c=[ok(obj['Q-BA' if k=='Q-AB' and swap else k]) for k in common]
                    for h in ['all']+([] if G[key]['default'] else ['no_default']):
                        labels[h,kind,j,service,swap].append(([ok(o) for o in masks[j]],c))
    for r in rows('summary'):
        if r['stratum'].startswith('s_'):
            v=sums[r['stratum'][2:],r['arm']]
            assert all(v[k]==int(y) for k,y in r.items() if k not in ['stratum','arm'])
    for r in rows('reach'):
        if r['service']!='all':
            assert all(reach[r['group'],r['service']][k]==int(r[k]) for k in ('lost','live','success','shared'))
    for r in rows('diagnostics'):
        pairs=labels[r['scope'],r['metric'],r['group'],r['service'],int(r['swap'])]
        x,y=zip(*pairs)
        f=max(sum(col) for col in zip(*x))
        b=max(sum(col) for col in zip(*y))
        o=sum(bool(sum(v)) for v in x)
        w0=sum(bool(sum(a)) and not sum(c) for a,c in pairs)
        assert [o,f,o-f,b,min(o-b,o-f),w0]==[int(r[k]) for k in ['O','F','H','B','G','W']]
    print('independent service metrics, diagnostics and reach verified',len(P))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
