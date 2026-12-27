from core import *
import time,importlib.metadata
from collections import defaultdict
import os
def init(model,cfg):
    for n,d in cfg['files'].items():
        with open(model/n,'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==d
    import torch,xgrammar as xg
    assert torch.version.cuda is None and importlib.metadata.version('xgrammar')=='0.2.3'
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.manual_seed(cfg['seed'])
    torch.use_deterministic_algorithms(True)
    from transformers import AutoTokenizer
    t=AutoTokenizer.from_pretrained(str(model.resolve()),local_files_only=True,trust_remote_code=False)
    assert sha(t.chat_template.encode())==cfg['template'] and t.is_fast
    base=list(range(33,127))+list(range(161,173))+list(range(174,256))
    inv={chr(x):x for x in base}
    inv.update({chr(256+i):x for i,x in enumerate(x for x in range(256) if x not in base)})
    raw=read(model/'tokenizer.json')
    vocab={i:bytes(inv[x] for x in s) for s,i in raw['model']['vocab'].items()}
    assert raw['decoder']['type']=='ByteLevel' and len(set(vocab.values()))==len(vocab)==151643
    assert not set(vocab)&set(t.get_added_vocab().values())
    assert b'' not in vocab.values() and sum(len(x)==1 for x in vocab.values())==256
    assert t.eos_token_id==151645
    V=read(model/'config.json')['vocab_size']
    info=xg.TokenizerInfo.from_huggingface(t,vocab_size=V,stop_token_ids=[151645])
    return t,vocab,xg.GrammarCompiler(info,max_threads=1,cache_enabled=False),V
def prompt(q,t):
    text=t.apply_chat_template([dict(role='user',content=q['user'])],tools=[q['tool']],tokenize=False,add_generation_prompt=True,enable_thinking=False)
    text+='<tool_call>\n{"name": '+json.dumps(q['tool']['function']['name'])+', "arguments":'
    ids=t.encode(text,add_special_tokens=False)
    assert t.decode(ids,clean_up_tokenization_spaces=False)==text
    return text,ids
class Trie:
    def __init__(self,ss,rev,c):
        self.ss=ss
        self.kids=defaultdict(set)
        for s in ss:
            for i in range(len(s)):self.kids[s[:i]].add(s[i:i+1])
        assert not ss & self.kids.keys()
        self.ids={}
        for b in [*self.kids,*ss]:
            stack=[b]
            ids=set()
            while stack:
                a=stack.pop()
                for x in self.kids.get(a,()):
                    z=a+x
                    stack.append(z)
                    if z[len(b):] in rev:ids.add(rev[z[len(b):]])
            assert bool(ids)==(b not in ss)
            self.ids[b]=ids or {151645}
        self.g=c.compile_grammar('root ::= '+' | '.join(json.dumps(s.decode()) for s in sorted(ss)))
def matcher(g):
    import xgrammar as xg
    return xg.GrammarMatcher(g,terminate_without_stop_token=False)
def compare(mat,trie,b,mask,V):
    import numpy as np
    assert mat.fill_next_token_bitmask(mask)
    actual=set(map(int,np.flatnonzero(np.unpackbits(mask.numpy().view(np.uint8),bitorder='little')[:V])))
    assert actual==trie.ids[b] and mat.is_completed()==(b in trie.ss) and not mat.is_terminated(), 'mask conflict'
    return actual
def accepts(g,b):
    m=matcher(g)
    return m.accept_string(b.decode()) and m.is_completed() and m.accept_token(151645) and m.is_terminated()
def preflight(env,rows,layout):
    import xgrammar as xg
    t,v,c,V=env
    rev={s:i for i,s in v.items()}
    mask=xg.allocate_token_bitmask(1,V)
    counts=Counter()
    prompts=[]
    for q in rows:
        assert set(q)=={'key','user','tool'} and sha(q['user'].encode())==q['key']
        a=prompt(q,t)
        assert all(a==prompt(q,t) for _ in range(6))
        prompts.append([sha(a[0].encode()),sha(json.dumps(a[1]).encode())])
    assert len(set(x[0] for x in prompts))==len(rows)==112
    assert [x['key'] for x in rows]==sorted(x['key'] for x in rows)
    for name in layout:
        q=next(r for r in rows if r['tool']['function']['name']==name)
        s,keys,d=spec(q,layout)
        arms=languages(q,layout)
        for ss in arms:
            tr=Trie(ss,rev,c)
            # Every byte prefix, reached through single-byte ordinary tokens.
            for b in tr.ids:
                m=matcher(tr.g)
                assert all(m.accept_token(rev[bytes([z])]) for z in b)
                compare(m,tr,b,mask,V)
                if b in ss:assert m.accept_token(151645) and m.is_terminated()
                counts['masks']+=1
        g=c.compile_json_schema(s,any_whitespace=False,separators=(', ',': '),strict_mode=True,any_order=False)
        for b in sorted(arms[-1]):
            ok=accepts(g,b[1:-1])
            counts['schema_candidates']+=1
            counts['schema_accepted']+=int(ok)
            counts['schema_diff']+=int(ok!=(b in arms[ORD.index(d)]))
        r=keys['R']
        obj={r:s['properties'][r]['enum'][0]}
        single=json.dumps(obj)
        for bad in [single[:-1]+', '+single[1:],'{}',json.dumps(dict(obj,unknown='x')),json.dumps({r:'?'})]:
            counts['invalid']+=1
            counts['invalid_accepted']+=int(accepts(g,bad.encode()))
    return dict(counts=counts,prompts=prompts,coverage=256)
if __name__=='__main__':
    import sys
    start=time.monotonic()
    root=Path(sys.argv[1])
    print(synthetic(),flush=True)
    env=init(Path(sys.argv[2]),read(root/'config.json'))
    result=preflight(env,read(root/'input.json'),read(root/'layout.json'))
    atomic(sys.argv[3],result)
    print(result['counts'],time.monotonic()-start)
