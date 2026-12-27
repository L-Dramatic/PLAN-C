"""009 CPU worker. Six paths, three distinct prompt histories."""
from branch import *
from backend import *
from boundary import *
from watch import available
from weights import load_cpu
import gc,resource
E=Path('evidence')
MODES={'IA':['IA'],'IB':['IB'],'N':['BA','AB','BA_alt','AB_alt']}

def build(env,layout,template,q,group,rev):
    msg,k,s=prepare(q,layout,group,template)
    choices=languages(k,s,group)
    return msg,k,s,{n:(ss,Trie(ss,rev,env[2])) for n,ss in zip(GROUPS[group],choices,strict=True)}

def pre(env,rows,layout,template,rev):
    import xgrammar as xg
    t,v,c,V=env
    mask=xg.allocate_token_bitmask(1,V)
    counts=Counter()
    checks=[]
    seen=set()
    assert len({r['key'] for r in rows})==len(rows)==140
    for r in rows:
        name=r['service']
        assert set(r)=={'service','turns','key'}
        assert len(r['key'])==32
        line={}
        for mode in MODES:
            msg,_,_=prepare(r,layout,mode,template)
            text,ids=prompt(msg,t)
            line[mode]=[sha(text.encode()),sha(json.dumps(ids).encode()),len(ids)]
            if name in seen:continue
            _,_,_,tries=build(env,layout,template,r,mode,rev)
            for ss,tr in tries.values():
                d=None
                counts['strings']+=proof(ss,rev,d)
                for b in tr.ids:
                    mat=matcher(tr.g)
                    assert all(mat.accept_token(rev[bytes([z])]) for z in b)
                    raw=compare(mat,tr,b,mask,V)
                    legal=filter_ids(raw,v,len(b),d)
                    assert legal==options(ss,b,rev,d) and legal
                    counts['prefixes']+=1
                    if b in ss:assert mat.accept_token(EOS) and mat.is_terminated()
        assert len({x[1] for x in line.values()})==3
        seen.add(name)
        checks.append(line)
    return dict(prompts=checks,counts=counts)

def guard(cfg):
    if available()<=640*2**20:raise MemoryError('forward reserve')
    if time.time()>=cfg['stop']:raise TimeoutError('deadline')

def solve(net,env,layout,template,q,mode,rev,first,cfg,signature):
    import torch,xgrammar as xg
    start=time.time()
    t,v,c,V=env
    msg,keys,s,tries=build(env,layout,template,q,mode,rev)
    text,ids=prompt(msg,t)
    assert [sha(text.encode()),sha(json.dumps(ids).encode()),len(ids)]==signature
    cost=Counter(near_calls=0,near_tokens=0,prompts=1,prompt_tokens=len(ids))
    mask=xg.allocate_token_bitmask(1,V)
    table={}
    paths={}
    hist=kv=None
    def forward(h,cold):
        nonlocal kv,hist
        guard(cfg)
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
        z=net(input_ids=torch.tensor([seq]),past_key_values=None if cold else kv,use_cache=not cold,logits_to_keep=1)
        if not cold:
            hist=h
            kv=z.past_key_values
            assert kv.get_seq_length()==len(ids)+len(h)
        cost['near_calls' if cold else 'forward']+=1
        cost['near_tokens' if cold else 'tokens']+=len(seq)
        raw=z.logits[0,-1]
        assert raw.dtype==torch.float32 and raw.isfinite().all()
        return raw
    for name in MODES[mode]:
        assert prompt(msg,t)==(text,ids)
        alt=name.endswith('_alt')
        order=name[1] if name in ('IA','IB') else name.split('_')[0]
        ss,tr=tries[order]
        key=keys[order[0]]
        sides=split(ss,key)
        pivot=paths[order]['start'] if alt else None
        wanted=not paths[order]['string'] if alt else None
        sub=Trie(sides[wanted],rev,c) if alt else None
        restricted=matcher(sub.g) if alt else None
        m=matcher(tr.g)
        h=()
        b=b''
        rows=[]
        masks=[]
        near={}
        hit=None
        while True:
            raw=compare(m,tr,b,mask,V)
            assert raw==options(ss,b,rev,None)
            legal=raw
            if alt:
                allowed=compare(restricted,sub,b,mask,V)
                assert allowed==options(sides[wanted],b,rev,None) and allowed<=raw
                if len(h)>=pivot:legal=allowed
                if len(decisive(sides,b))==1:assert raw==allowed
            if h not in table:
                scores=forward(h,False)
                table[h]=scores.clone()
                del scores
            else:cost['shared_steps']+=1
            tab={k:float(table[h][k]) for k in sorted(raw)}
            x,gap=choose(tab,legal)
            if alt and len(h)<pivot:assert x==paths[order]['path'][len(h)]
            if gap is not None and gap<=1e-4:
                z=forward(h,True)
                near[len(h)]={k:float(z[k]) for k in legal}
                assert winners(near[len(h)])[0]==x
                del z
            rows.append(tab)
            masks.append(sorted(legal))
            assert m.accept_token(x)
            if alt:assert restricted.accept_token(x)
            h+=x,
            if x==EOS:
                assert b in ss and m.is_terminated() and (not alt or restricted.is_terminated())
                break
            b+=v[x]
            if hit is None and len(decisive(sides,b))==1:hit=len(h)-1
        assert hit is not None and (not alt or hit>=pivot)
        assert t.decode(ids+list(h[:-1]),clean_up_tokenization_spaces=False)==text+b.decode()
        obj=normalized(b,s)
        if alt:assert (key in obj)==wanted
        cold=[]
        if first:
            guard(cfg)
            seq=ids+list(h[:-1])
            z=net(input_ids=torch.tensor([seq]),use_cache=False,logits_to_keep=len(h)).logits[0]
            assert len(z)==len(h) and z.isfinite().all()
            for i,row in enumerate(rows):
                tab={a:float(z[i,a]) for a in masks[i]}
                assert winners(tab)[0]==h[i],'full winner conflict'
                cold.append(tab)
            cost.update(cold_paths=1,cold_tokens=len(seq),cold_positions=len(h))
            del z
        paths[name]=dict(path=h,rows=rows,near=near,cold=cold,masks=masks,start=pivot if alt else hit,
                         hit=hit,string=key in obj)
        if alt:replay_branch(ss,key,paths[order],paths[name],v,rev)
        cost.update(paths=1,generated=len(h),nominal_input=len(ids))
    return dict(paths=paths,cost=cost,seconds=time.time()-start)

def main():
    assert __debug__
    cfg=read('config.json')
    assert available()>=5068554240 and time.time()<cfg['stop']
    for p,d in read('lock.json').items():assert sha(Path(p).read_bytes())==d
    lock=sha(Path('lock.json').read_bytes())
    rows,layout,template=[read(k+'.json') for k in ['input','schema','template']]
    attempt=1+len(list(E.glob('start*.json')))
    atomic(E/f'start{attempt}.json',dict(at=time.time(),lock=lock,available=available()))
    env=init(Path('model'),cfg)
    rev=index(env[1])
    info=pre(env,rows,layout,template,rev)
    atomic(E/f'pre{attempt}.json',info)
    gc.collect()
    atomic(E/f'memory{attempt}.json',dict(after=available()))
    assert available()>=4397465600
    import torch
    start=time.time()
    net=load_cpu()
    atomic(E/f'loaded{attempt}.json',dict(seconds=time.time()-start,available=available()))
    print('ready',time.time()-start,available(),flush=True)
    seen=set()
    with torch.inference_mode():
        for i,q in enumerate(rows):
            name=q['service']
            first=name not in seen
            seen.add(name)
            p=E/f'q{i:03}.json'
            prompt_hash=info['prompts'][i]
            if p.exists():
                r=read(p)
                assert r['key']==q['key'] and r['lock']==lock and r['prompt']==prompt_hash and r['first']==first
                continue
            start=time.time()
            groups={j:solve(net,env,layout,template,q,j,rev,first,cfg,prompt_hash[j]) for j in MODES}
            cost=sum((v['cost'] for v in groups.values()),Counter())
            r=dict(key=q['key'],groups=groups,first=first,cost=cost,lock=lock,prompt=prompt_hash,
                attempt=attempt,at=time.time(),elapsed=time.time()-start,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
            atomic(p,r)
            print(i+1,round(r['elapsed'],2),cost['forward'],flush=True)
            if i==2:
                estimate=sum(read(E/f'q{j:03}.json')['elapsed'] for j in range(3))*(len(rows)-3)/3
                remaining=cfg['stop']-time.time()
                atomic(E/f'pilot{attempt}.json',dict(seconds=estimate,remaining=remaining))
                print('pilot',estimate,remaining,flush=True)
                assert estimate<remaining,'insufficient projected time'
            gc.collect()
if __name__=='__main__':main()
