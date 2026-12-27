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
from protocol import *
def preflight(env,rows,layout,template):
    import xgrammar as xg
    t,v,c,V=env
    rev={s:i for i,s in v.items()}
    mask=xg.allocate_token_bitmask(1,V)
    counts=Counter()
    prompts=[]
    assert [r['key'] for r in rows]==sorted(set(r['key'] for r in rows))
    for r in rows:
        assert set(r)=={'service','key','turns'}
        assert sha(json.dumps([r['service'],layout[r['service']]['method'],r['turns']],ensure_ascii=False,separators=(',',':')).encode())==r['key']
        line={}
        for j in GROUPS:
            q,k,s=prepare(r,layout,j,template)
            text,ids=prompt(q,t)
            assert all(prompt(q,t)==(text,ids) for _ in range(len(GROUPS[j])-1+int(j in ('P','Q'))))
            line[j]=[sha(text.encode()),sha(json.dumps(ids).encode()),len(ids)]
        assert len({a[0] for a in line.values()})==5
        prompts.append(line)
    for name in sorted(layout):
        r=dict(service=name,turns=[['USER','']])  # schema-only, no prompt or model
        for j in GROUPS:
            _,keys,s=prepare(r,layout,j,template)
            for ss in languages(keys,s,j):
                tr=Trie(ss,rev,c)
                for b in tr.ids:
                    m=matcher(tr.g)
                    assert all(m.accept_token(rev[bytes([z])]) for z in b)
                    actual=compare(m,tr,b,mask,V)
                    if b in ss:assert m.accept_token(151645) and m.is_terminated()
                    counts[j]+=1
                    counts['cross']+=int(any(b',' in v.get(i,b'') and len(v[i])>1 for i in actual))
    assert counts['cross']>0
    return dict(counts=counts,prompts=prompts,coverage=256)
if __name__=='__main__':
    import sys
    start=time.monotonic()
    root=Path(sys.argv[1])
    print(synthetic(),flush=True)
    env=init(Path(sys.argv[2]),read(root/'config.json'))
    result=preflight(env,read(root/'input.json'),read(root/'schema.json'),read(root/'template.json'))
    atomic(sys.argv[3],result)
    print(result['counts'],time.monotonic()-start)
