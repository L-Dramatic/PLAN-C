"""011 Linux CPU only. One requested natural path at a time, no answer or cut inputs."""
from backend import *
from boundary import *
from weights import load_cpu
from watch import available
import gc,resource,sys
E=Path('evidence')
def guard(cfg):
    if available()<=640*2**20:raise MemoryError('forward reserve')
    if time.time()>=cfg['stop']:raise TimeoutError('deadline')
def build(q,layout,template):
    mode=q['mode']
    group='N' if mode in ('BA','AB') else mode
    text,keys,s=prepare(q,layout,group,template)
    ss=languages(keys,s,group)[GROUPS[group].index(mode if group=='N' else mode[1])]
    return text,s,ss
def go():
    assert __debug__
    import xgrammar as xg,torch
    cfg=read('config.json')
    assert available()>=5068554240 and time.time()<cfg['stop']
    for p,d in read('lock.json').items():assert sha(Path(p).read_bytes())==d
    lock=sha(Path('lock.json').read_bytes())
    rows,layout,template=[read(k+'.json') for k in ['input','schema','template']]
    assert 0<len(rows)<=713
    attempt=1+len(list(E.glob('start*.json')))
    atomic(E/f'start{attempt}.json',dict(at=time.time(),lock=lock,available=available()))
    t,v,c,V=init(Path('model'),cfg)
    rev=index(v)
    mask=xg.allocate_token_bitmask(1,V)
    sig=[]
    inputs={}
    tries={}
    cnt=Counter()
    for i,q in enumerate(rows):
        assert set(q)=={'mode','key','service','turns'} and len(q['key'])==32
        msg,s,ss=build(q,layout,template)
        key=q['service'],q['mode']
        text,ids=prompt(msg,t)
        if key[1] in ['AB','BA']:assert inputs.setdefault((key[0],q['key']),ids)==ids
        sig.append([sha(text.encode()),sha(json.dumps(ids).encode()),len(ids)])
        if key in tries:continue
        tr=tries[key]=Trie(ss,rev,c)
        cnt['strings']+=proof(ss,rev,None)
        for prefix in tr.ids:
            m=matcher(tr.g)
            assert all(m.accept_token(rev[bytes([z])]) for z in prefix)
            assert compare(m,tr,prefix,mask,V)==options(ss,prefix,rev,None)
            cnt['prefixes']+=1
            if prefix in ss:assert m.accept_token(EOS) and m.is_terminated()
    atomic(E/f'pre{attempt}.json',dict(prompts=sig,counts=cnt))
    gc.collect()
    atomic(E/f'memory{attempt}.json',dict(after=available()))
    assert available()>=4397465600
    net=load_cpu()
    atomic(E/f'loaded{attempt}.json',dict(available=available(),at=time.time()))
    print('ready',len(rows),flush=True)
    def one(i,q,first):
        start=time.time()
        msg,s,ss=build(q,layout,template)
        tr=tries[q['service'],q['mode']]
        text,ids=prompt(msg,t)
        assert [sha(text.encode()),sha(json.dumps(ids).encode()),len(ids)]==sig[i]
        m=matcher(tr.g)
        kv=None
        buf=b''
        h=[]
        tabs=[]
        histories=[]
        near=False
        while True:
            legal=compare(m,tr,buf,mask,V)
            assert legal==options(ss,buf,rev,None)
            histories.append(sha(json.dumps([ids,h]).encode()))
            guard(cfg)
            out=net(input_ids=torch.tensor([h[-1:] if h else ids]),past_key_values=kv,use_cache=True,logits_to_keep=1)
            kv=out.past_key_values
            assert kv.get_seq_length()==len(ids)+len(h)
            raw=out.logits[0,-1]
            assert raw.dtype==torch.float32 and raw.isfinite().all()
            tab={j:float(raw[j]) for j in sorted(legal)}
            x,g=winners(tab)
            near|=g is not None and g<=1e-4
            tabs.append(tab)
            assert m.accept_token(x)
            h.append(x)
            if x==EOS:
                assert buf in ss and m.is_terminated()
                break
            buf+=v[x]
        assert t.decode(ids+h[:-1],clean_up_tokenization_spaces=False)==text+buf.decode()
        normalized(buf,s)
        del out,kv,raw
        cold=[]
        if first or near:
            used=len(list(E.glob('cold*.json')))
            assert used<60
            atomic(E/f'cold{used:02}.json',dict(i=i,attempt=attempt,first=first,near=near))
            guard(cfg)
            logits=net(input_ids=torch.tensor([ids+h[:-1]]),use_cache=False,logits_to_keep=len(h)).logits[0]
            assert len(logits)==len(h) and logits.isfinite().all()
            for j,tab in enumerate(tabs):
                row={k:float(logits[j,k]) for k in tab}
                assert winners(row)[0]==h[j],'cold conflict'
                cold.append(row)
        cost=dict(calls=1,inputs=len(ids),generated=len(h),forward=len(h),tokens=len(ids)+len(h)-1,
            cold=int(bool(cold)),cold_tokens=(len(ids)+len(h)-1)*int(bool(cold)),cached=len(h)-1)
        return dict(key=q['key'],path=h,rows=tabs,cold=cold,history=histories,ids=ids,prompt=sig[i],
            near=near,first=first,lock=lock,cost=cost,attempt=attempt,seconds=time.time()-start,at=time.time())
    seen=set()
    with torch.inference_mode():
        for i,q in enumerate(rows):
            key=q['service'],q['mode']
            first=key not in seen
            seen.add(key)
            p=E/f'q{i:03}.json'
            if p.exists():
                r=read(p)
                assert r['key']==q['key'] and r['lock']==lock and r['prompt']==sig[i] and r['first']==first
                continue
            r=one(i,q,first)
            atomic(p,r)
            print(i+1,round(r['seconds'],2),r['cost']['forward'],flush=True)
            if i==2:
                est=sum(read(E/f'q{j:03}.json')['seconds'] for j in range(3))*(len(rows)-3)/3
                atomic(E/f'pilot{attempt}.json',dict(seconds=est,remaining=cfg['stop']-time.time()))
                print('pilot',est,cfg['stop']-time.time(),flush=True)
            gc.collect()
if __name__=='__main__':
    assert available()>=5068554240
    with (E/('access'+str(time.time_ns())+'.log')).open('x') as log:
        def audit(event,args):
            if event!='open' or not isinstance(args[0],str) or args[1]!='r':return
            p=Path(args[0])
            if not p.is_absolute():p=Path.cwd()/p
            if p.is_relative_to(Path.cwd()):
                root=p.relative_to(Path.cwd())
                if root.parts[0] not in ('src','env','model','cache','tmp','evidence'):
                    assert str(root) in ('config.json','clock.json','input.json','schema.json','template.json','lock.json')
                    print(root,file=log,flush=True)
        sys.addaudithook(audit)
        go()
