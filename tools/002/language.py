from freeze import *
from calculus import Trie
import time
from collections import defaultdict,Counter
def startup():
    import torch
    assert torch.version.cuda is None
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.manual_seed(20261222)
    torch.use_deterministic_algorithms(True)
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained(str(M.resolve()),local_files_only=True,trust_remote_code=False,use_fast=True)
    obj=load(M/"tokenizer.json")
    assert tok.is_fast and obj["decoder"]["type"]=="ByteLevel"
    keep=list(range(33,127))+list(range(161,173))+list(range(174,256))
    inv={chr(i):i for i in keep}
    inv.update({chr(256+j):b for j,b in enumerate(i for i in range(256) if i not in keep)})
    vocab={v:bytes(inv[x] for x in s) for s,v in obj["model"]["vocab"].items()}
    assert len(vocab)==len(set(vocab.values()))==151643 and b"" not in vocab.values()
    assert len([s for s in vocab.values() if len(s)==1])==256
    assert all(tok.convert_tokens_to_ids(s)==v for s,v in obj["model"]["vocab"].items())
    added={x["id"]:x["content"] for x in obj["added_tokens"]}
    assert tok.get_added_vocab()=={v:k for k,v in added.items()}
    assert not set(added)&vocab.keys()
    V=load(M/"config.json")["vocab_size"]
    assert tok.eos_token_id==load(M/"config.json")["eos_token_id"]==151645 and tok.eos_token in tok.chat_template
    return tok,vocab,V

def strings(q,fmt):
    return [('{"name":'+(" " if fmt=="space" else "")+json.dumps(t["name"],ensure_ascii=False)+',').encode() for t in q["function"]]
def prompt(q,tok):
    ms=q["question"]
    if len(ms)==1 and isinstance(ms[0],list):ms=ms[0]
    assert len(ms)==1 and ms[0]["role"]=="user" and isinstance(ms[0]["content"],str)
    tools=[f if f.get("type")=="function" and "function" in f else {"type":"function","function":f} for f in q["function"]]
    assert len(set(f["function"]["name"] for f in tools))==len(tools)
    txt=tok.apply_chat_template(ms,tools=tools,tokenize=False,add_generation_prompt=True,enable_thinking=False)
    assert not txt.endswith("<tool_call>\n")
    txt+="<tool_call>\n"
    ids=tok.encode(txt,add_special_tokens=False)
    assert tok.decode(ids,clean_up_tokenization_spaces=False)==txt
    return txt,ids

class Byte:
    def __init__(self,ss,vocab,reverse):
        self.ss=ss
        self.vocab=vocab
        self.rev=reverse
        self.R=defaultdict(set)
        self.kids=defaultdict(set)
        assert len(set(ss))==len(ss)
        for a,s in enumerate(ss):
            for j in range(len(s)+1):
                self.R[s[:j]].add(a)
                if j:self.kids[s[:j-1]].add(s[j-1:j])
        assert all(s not in self.kids for s in ss)
        self.allowed={}
        self.rep={b"": [()]}
        for b in sorted(self.R,key=lambda x:(len(x),x)):
            todo=[b]
            ids=set()
            while todo:
                t=todo.pop()
                for u in self.kids.get(t,()):
                    nxt=t+u
                    token=reverse.get(nxt[len(b):])
                    if token is not None:
                        ids.add(token)
                        dest=self.rep.setdefault(nxt,[])
                        for h in self.rep[b]:
                            if len(dest)<2:dest.append(h+(token,))
                    todo.append(nxt)
            independent={reverse[s[len(b):j]] for s in ss if s.startswith(b) for j in range(len(b)+1,len(s)+1) if s[len(b):j] in reverse}
            assert ids==independent and self.R[b]=={i for i,x in enumerate(ss) if x.startswith(b)}
            assert bool(ids)==(b not in ss)
            self.allowed[b]=ids
    def raw(self,h):return b"".join(self.vocab[v] for v in h)
    def state(self,h):
        b=self.raw(h)
        return self.R[b],self.allowed[b]
    def spans(self):return [(len(b'{"name": "') if s.startswith(b'{"name": ') else len(b'{"name":"'),len(s)-2) for s in self.ss]

class Backend:
    def __init__(self,tok,V,vocab):
        import xgrammar as xg
        self.xg=xg
        self.V=V
        self.eos=tok.eos_token_id
        self.info=xg.TokenizerInfo.from_huggingface(tok,vocab_size=V,stop_token_ids=[self.eos])
        self.compiler=xg.GrammarCompiler(self.info,max_threads=1,cache_enabled=False)
        self.mask=xg.allocate_token_bitmask(1,V)
        assert self.mask.device.type=="cpu" and str(self.mask.dtype)=="torch.int32"
        self.added=set(tok.get_added_vocab().values())
        self.special=set(tok.all_special_ids)
        self.size=len(tok)
        self.base=set(vocab)
    def typ(self,i):
        return "eos" if i==self.eos else "ordinary" if i in self.base else "special" if i in self.special else "added" if i in self.added else "padding" if i>=self.size else "hole"
    def compile(self,ss):
        ebnf="root ::= "+" | ".join(json.dumps(s.decode(),ensure_ascii=False) for s in ss)
        return self.compiler.compile_grammar(ebnf)
    def compare(self,grammar,language,histories):
        import numpy as np
        xg=self.xg
        counts=Counter()
        fails=[]
        for h in sorted(histories):
            mat=xg.GrammarMatcher(grammar,terminate_without_stop_token=False)
            counts["checked"]+=1
            ok=all(mat.accept_token(v) for v in h)
            if not ok:
                counts["reject"]+=1
                fails.append([h,"reject"])
                continue
            _,ids=language.state(h)
            terminal=not ids
            must=mat.fill_next_token_bitmask(self.mask)
            actual=set(map(int,np.flatnonzero(np.unpackbits(self.mask.numpy().view(np.uint8),bitorder="little")[:self.V]))) if must else set(range(self.V))
            expected=ids or {self.eos}
            for side,delta in (("extra",actual-expected),("missing",expected-actual)):
                if delta:
                    counts["different_masks"]+=int(side=="extra" or not actual-expected)
                    counts.update(side+"_"+self.typ(v) for v in delta)
                    fails.append([h,side,sorted(delta)[:12]])
            if mat.is_completed()!=terminal or mat.is_terminated() or terminal and not (mat.accept_token(self.eos) and mat.is_terminated()):
                counts["stop_error"]+=1
                fails.append([h,"stop"])
            counts["terminal"]+=int(terminal)
        return dict(counts=counts,errors=fails)

def trees(pair):
    base=[(tuple(p),i) for i,(p,_) in enumerate(pair)]
    alt=[(tuple(q),i) for i,(_,alts) in enumerate(pair) for q,j in alts]
    c,s=Trie(base),Trie(base+alt)
    assert len(c.paths)==len(base) and len(s.paths)==len(base)+len(alt)
    return c,s
def boundary(short,long,byte=False):
    diffs=[]
    states=short.R.keys()&long.R.keys()
    checked=0
    for h in states:
        if len(short.R[h])==len(long.R[h])==1:continue
        checked+=1
        a,b=(short.allowed[h],long.allowed[h]) if byte else (short.A[h],long.A[h])
        if a!=b or short.R[h]!=long.R[h]:diffs.append([list(h),sorted(a-b),sorted(b-a),sorted(short.R[h]),sorted(long.R[h])])
    return dict(checked=checked,diff=diffs)

