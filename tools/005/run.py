"""Private CPU inference, no answer input. Run under watch.py."""
from backend import *
from watch import available
from weights import load_cpu
import sys,math,gc,resource
E=Path('evidence')
def solve(net,q,layout,env,first,cfg,group,template):
    import torch,xgrammar as xg
    t,v,c,V=env
    q,keys,s=prepare(q,layout,group,template)
    text,ids=prompt(q,t)
    arms=languages(keys,s,group)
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
            full=set().union(*(u.ids.get(b,set()) for u in tries))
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
            if (gap is not None and gap<=1e-4):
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
# Teacher-force every complete path in one full causal pass, past cache disabled.
    if first:
        for j,p in enumerate(paths):
            assert available()>640*2**20 and time.time()<cfg['stop']
            seq=ids+list(p[:-1])
            z=net(input_ids=torch.tensor([seq]),use_cache=False,logits_to_keep=len(p)).logits[0]
            assert z.shape[0]==len(p) and z.isfinite().all()
            cost['cold_paths']+=1
            cost['cold_tokens']+=len(seq)
            b=b''
            for idx,x in enumerate(p):
                h=p[:idx]
                legal=tries[j].ids[b]
                assert max(legal,key=lambda a:(float(z[idx,a]),-a))==x,'full winner conflict'
                cost['cold_positions']+=1
                audit[h]={a:float(z[idx,a]) for a in table[h]}
                if x!=151645:b+=v[x]
            del z
    priority=rank(paths[:len(GROUPS[group])],table)
    if group in ('P','Q'):assert paths[priority[0]]==paths[-1]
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
    return dict(paths=paths,traces=traces,priority=priority,cost=cost,first=first,
        prompt=[sha(text.encode()),sha(json.dumps(ids).encode()),len(ids)],
        rows=[[h,s,audit.get(h)] for h,s in table.items()])
def main():
    assert __debug__
    cfg=read('config.json')
    assert available()>=5068554240 and time.time()<cfg['stop']
    lock=read('lock.json')
    for p,d in lock.items():assert sha(Path(p).read_bytes())==d
    run=sha(Path('lock.json').read_bytes())
    rows=read('input.json')
    layout=read('schema.json')
    template=read('template.json')
    attempt=1+len(list(E.glob('start*.json')))
    atomic(E/f'start{attempt}.json',dict(at=time.time(),lock=run,available=available(),test=synthetic()))
    env=init(Path('model'),cfg)
    pre=preflight(env,rows,layout,template)
    assert sha(json.dumps(pre).encode())==cfg['preflight']
    atomic(E/f'pre{attempt}.json',pre)
    gc.collect()
    atomic(E/f'memory{attempt}.json',dict(after=available()))
    assert available()>=4397465600
    import torch
    start=time.time()
    net=load_cpu()
    print('ready',time.time()-start,available(),flush=True)
    # Preserve the first three direct results. Linear estimate includes first-service checks.
    seen=set()
    with torch.inference_mode():
        for i,q in enumerate(rows):
            name=q['service']
            first=name not in seen
            seen.add(name)
            p=E/f'q{i:03}.json'
            if p.exists():
                rec=read(p)
                assert rec['lock']==run and rec['key']==q['key'] and rec['prompt']==pre['prompts'][i]
                continue
            start=time.time()
            groups={group:solve(net,q,layout,env,first,cfg,group,template) for group in GROUPS}
            r=dict(key=q['key'],groups=groups,first=first,prompt={j:x['prompt'] for j,x in groups.items()},
                   cost=sum((x['cost'] for x in groups.values()),Counter()))
            assert r['prompt']==pre['prompts'][i]
            r.update(lock=run,attempt=attempt,elapsed=time.time()-start,at=time.time(),
                peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
            atomic(p,r)
            print(i+1,round(r['elapsed'],2),r['cost'],flush=True)
            if i==2:
                estimate=sum(read(E/f'q{j:03}.json')['elapsed'] for j in range(3))*(len(rows)-3)/3
                atomic(E/f'pilot{attempt}.json',dict(seconds=estimate,remaining=cfg['stop']-time.time()))
                print('pilot',estimate,flush=True)
            gc.collect()
if __name__=='__main__':main()
