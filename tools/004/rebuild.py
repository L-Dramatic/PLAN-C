"""Offline replay and predictions. Run before scoring, without references."""
from core import *
import sys,time,math
def vocabulary(path):
    table=list(range(33,127))+list(range(161,173))+list(range(174,256))
    inv={chr(x):x for x in table}
    inv.update({chr(256+i):x for i,x in enumerate(z for z in range(256) if z not in table)})
    v={i:bytes(inv[x] for x in s) for s,i in read(path)['model']['vocab'].items()}
    assert sum(len(b)==1 for b in v.values())==256
    return v
def reconstruct(q,r,layout,v,rev):
    s,keys,d=spec(q,layout)
    paths=list(map(tuple,r['paths']))
    assert len(paths)==len(r['traces'])==7
    ss=languages(q,layout)
    scores={tuple(h):{int(k):x for k,x in tab.items()} for h,tab,check in r['rows']}
    assert len(scores)==len(r['rows'])==r['cost']['forward']
    seen=set()
    objs=[]
    def allowed(lang,b):
        return {rev[w[len(b):i]] for w in lang if w.startswith(b) for i in range(len(b)+1,len(w)+1) if w[len(b):i] in rev} or ({151645} if b in lang else set())
    for j,p in enumerate(paths):
        b=b''
        assert len(p)==len(r['traces'][j]) and p[-1]==151645
        for i,x in enumerate(p):
            h=p[:i]
            seen.add(h)
            tab=scores[h]
            assert set(tab)==allowed(ss[-1],b) and all(math.isfinite(x) for x in tab.values())
            legal=allowed(ss[j],b)
            assert min(legal,key=lambda t:(-tab[t],t))==x
            assert sha(json.dumps(sorted(legal)).encode())==r['traces'][j][i][1]
            if x!=151645:b+=v[x]
        assert b in ss[j]
        objs.append(parse(b[1:-1],s))
    assert seen==scores.keys()
    order=rank(paths[:6],scores)
    assert order==r['priority']
    selected=[]
    for m in range(1,64):
        j=winner(order,m)
        # Independent elimination of candidates at common histories.
        pool=[i for i in range(6) if m>>i&1]
        prefix=()
        while len(pool)>1:
            choices={paths[i][len(prefix)] for i in pool}
            t=max(choices,key=lambda x:(scores[prefix][x],-x))
            pool=[i for i in pool if paths[i][len(prefix)]==t]
            prefix+=t,
            if t==151645:break
        assert paths[min(pool)]==paths[j]
        selected.append(j)
    assert paths[selected[-1]]==paths[6]
    same=[paths.index(p) for p in paths]
    assert all(objs[j]==objs[i] for i,j in enumerate(same))
    return dict(objects=objs,order=order,same=same,selected=selected,vote=vote(objs),
                literal=literal(q,layout),display=ORD.index(d))
def main(w,model):
    start=time.monotonic()
    cfg=read(w/'run/config.json')
    assert sha((model/'tokenizer.json').read_bytes())==cfg['files']['tokenizer.json']
    v=vocabulary(model/'tokenizer.json')
    rev={b:i for i,b in v.items()}
    rows=read(w/'run/input.json')
    layout=read(w/'run/layout.json')
    lock=read(w/'run/lock.json')
    for n,h in lock.items():
        p=w/'public/tools/004'/n[4:] if n.startswith('src/') else w/'run'/n
        assert sha(p.read_bytes())==h
    pre=read(w/'evidence/preflight.json')
    ans={}
    blocks=set()
    checks=Counter()
    for i,q in enumerate(rows):
        p=w/'returned'/f'q{i:03}.json'
        if not p.exists():break
        r=read(p)
        assert r['key']==q['key'] and r['lock']==sha((w/'run/lock.json').read_bytes())
        assert r['prompt']==pre['prompts'][i]
        name=q['tool']['function']['name']
        assert r['first']==(name not in blocks)
        blocks.add(name)
        assert not r['first'] or r['cost']['forward']==r['cost']['cold']
        checks.update(r['cost'])
        ans[q['key']]=reconstruct(q,r,layout,v,rev)
    assert len(ans)==len(list((w/'returned').glob('q*.json')))
    assert len(ans)==112 and len(blocks)==8
    atomic(w/'predictions.json',ans)
    atomic(w/'sealed.json',dict(digest=sha((w/'predictions.json').read_bytes()),cost=checks,n=len(ans),
        seconds=time.monotonic()-start,at=time.time()))
    print(read(w/'sealed.json'))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
