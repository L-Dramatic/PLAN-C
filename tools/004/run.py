"""Private CPU inference, no answer input. Run under watch.py."""
from backend import *
from watch import available
from weights import load_cpu
import sys,math,gc,resource
E=Path('evidence')
def solve(net,q,layout,env,first,cfg):
    import torch,xgrammar as xg
    t,v,c,V=env
    text,ids=prompt(q,t)
    arms=languages(q,layout)
    rev={b:i for i,b in v.items()}
    tries=[Trie(ss,rev,c) for ss in arms]
    mask=xg.allocate_token_bitmask(1,V)
    table={}
    paths=[]
    traces=[]
    cost=Counter()
    hist=kv=None
    audit={}
    def forward(h,cold=False):
        nonlocal hist,kv
        assert available()>640*2**20 and time.time()<cfg['stop']
        if cold or kv is None:seq=ids+list(h)
        else:
            n=0
            for a,b in zip(hist,h):
                if a!=b:break
                n+=1
            n=min(n,len(h)-1)
            assert n>=0
            kv.crop(len(ids)+n)
            assert kv.get_seq_length()==len(ids)+n
            seq=list(h[n:])
        out=net(input_ids=torch.tensor([seq]),past_key_values=None if cold else kv,use_cache=not cold,logits_to_keep=1)
        cost['cold' if cold else 'forward']+=1
        cost['cold_tokens' if cold else 'tokens']+=len(seq)
        if not cold:
            kv=out.past_key_values
            hist=h
            assert kv.get_seq_length()==len(ids)+len(h)
        z=out.logits[0,-1]
        assert z.dtype==torch.float32 and z.isfinite().all()
        return z
    def order(scores,allowed):
        return sorted(allowed,key=lambda x:(-scores[x],x))
    for j,tr in enumerate(tries):
        assert prompt(q,t)==(text,ids)
        m=matcher(tr.g)
        h=()
        b=b''
        steps=[]
        while True:
            legal=compare(m,tr,b,mask,V)
            full=tries[6].ids[b]
            assert legal<=full
            if h not in table:
                z=forward(h)
                table[h]={i:float(z[i]) for i in sorted(full)}
            else:cost['share']+=1
            scores=table[h]
            ordered=order(scores,legal)
            x=ordered[0]
            assert x==max(tr.ids[b],key=lambda a:(scores[a],-a))
            gap=None if len(ordered)==1 else scores[x]-scores[ordered[1]]
            if first or (gap is not None and gap<=1e-4):
                if h not in audit:
                    z=forward(h,True)
                    audit[h]={i:float(z[i]) for i in sorted(full)}
                assert order(audit[h],legal)[0]==x,'uncached winner conflict'
                if gap is not None and gap<=1e-4:cost['near']+=1
            steps.append([sha(json.dumps([ids,h]).encode()),sha(json.dumps(sorted(legal)).encode()),len(legal),gap])
            assert m.accept_token(x)
            h+=(x,)
            if x==151645:
                assert b in tr.ss and m.is_terminated()
                break
            b+=v[x]
        assert t.decode(ids+list(h[:-1]),clean_up_tokenization_spaces=False)==text+b.decode()
        paths.append(h)
        traces.append(steps)
    priority=rank(paths[:6],table)
    assert paths[priority[0]]==paths[6]
    # All first differences, including pairs that do not determine the full union.
    for a,b in itertools.combinations(paths,2):
        if a==b:continue
        n=next(i for i,(x,y) in enumerate(zip(a,b)) if x!=y)
        h=a[:n]
        xy={a[n],b[n]}
        if first or abs(table[h][a[n]]-table[h][b[n]])<=1e-4:
            if h not in audit:
                z=forward(h,True)
                audit[h]={i:float(z[i]) for i in table[h]}
            assert order(audit[h],xy)==order(table[h],xy)
            cost['pair_checks']+=1
    return dict(key=q['key'],paths=paths,traces=traces,priority=priority,cost=cost,first=first,
        prompt=[sha(text.encode()),sha(json.dumps(ids).encode())],
        rows=[[h,s,audit.get(h)] for h,s in table.items()])
def main():
    assert __debug__
    cfg=read('config.json')
    assert available()>=5068554240 and time.time()<cfg['stop']
    lock=read('lock.json')
    for p,d in lock.items():assert sha(Path(p).read_bytes())==d
    run=sha(Path('lock.json').read_bytes())
    rows=read('input.json')
    layout=read('layout.json')
    attempt=1+len(list(E.glob('start*.json')))
    atomic(E/f'start{attempt}.json',dict(at=time.time(),lock=run,available=available(),test=synthetic()))
    env=init(Path('model'),cfg)
    pre=preflight(env,rows,layout)
    assert sha(json.dumps(pre).encode())==cfg['preflight']
    atomic(E/f'pre{attempt}.json',pre)
    gc.collect()
    assert available()>=4397465600
    import torch
    start=time.time()
    net=load_cpu()
    print('ready',time.time()-start,available(),flush=True)
    seen=set()
    with torch.inference_mode():
        for i,q in enumerate(rows):
            name=q['tool']['function']['name']
            first=name not in seen
            seen.add(name)
            p=E/f'q{i:03}.json'
            if p.exists():
                rec=read(p)
                assert rec['lock']==run and rec['key']==q['key'] and rec['prompt']==pre['prompts'][i]
                continue
            start=time.time()
            r=solve(net,q,layout,env,first,cfg)
            assert r['prompt']==pre['prompts'][i]
            r.update(lock=run,attempt=attempt,elapsed=time.time()-start,at=time.time(),
                peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
            atomic(p,r)
            print(i+1,round(r['elapsed'],2),r['cost'],flush=True)
            if i==2:
                estimate=sum(read(E/f'q{j:03}.json')['elapsed'] for j in range(3))*109/3
                atomic(E/f'pilot{attempt}.json',dict(seconds=estimate,remaining=cfg['stop']-time.time()))
                print('pilot',estimate,flush=True)
            gc.collect()
if __name__=='__main__':main()
