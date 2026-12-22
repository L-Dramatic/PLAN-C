"""Offline native ByteLevel tokenizer. Construct and verify an independent inverse table."""
import json
from pathlib import Path
from tokenizers import Tokenizer
from collections import Counter

def byte_inverse():
    keep=list(range(33,127))+list(range(161,173))+list(range(174,256))
    extra=[b for b in range(256) if b not in keep]
    return {**{chr(i):i for i in keep},**{chr(256+k):b for k,b in enumerate(extra)}}

def spelling(name,fmt):
    head='{"name":'+(' ' if fmt else '')+'"'
    middle=json.dumps(name,ensure_ascii=False)[1:-1]
    return head+middle+'",',len(head),len(head)+len(middle.encode())

class Codec:
    def __init__(self,tag):
        root=Path("local/private/inputs")/tag
        obj=json.loads((root/'tokenizer.json').read_bytes())
        assert obj['decoder']['type']=='ByteLevel' and obj['model']['type']=='BPE'
        self.engine=Tokenizer.from_file(str(root/'tokenizer.json'))
        self.engine.no_padding(); self.engine.no_truncation()
        vocab=obj['model']['vocab']
        decoder=byte_inverse()
        added={x['id'] for x in obj['added_tokens']}
        assert not (set(vocab.values())&added)
        self.bytes={v:bytes(decoder[c] for c in k) for k,v in vocab.items()}
        self.ids={b:v for v,b in self.bytes.items()}
        assert len(self.ids)==len(vocab) and b'' not in self.ids
        # Every single byte is present. Also verify bytes invalid in isolation via
        # full token sequences inside UTF-8 contexts and exact recovery below.
        assert set(range(256))=={b[0] for b in self.ids if len(b)==1}
        for k,v in vocab.items():
            assert self.engine.id_to_token(v)==k
            assert self.engine.decode([v],skip_special_tokens=False)==self.bytes[v].decode('utf8',errors='replace')
        for n in range(256):
            assert self.engine.id_to_token(self.ids[bytes([n])]) in decoder
        for s in ['编解码测试','é🙂','Œ / \n\t','{}","']:
            assert self.engine.decode([self.ids[bytes([n])] for n in s.encode()],skip_special_tokens=False)==s
        self.stats=Counter(base_vocab=len(vocab),extra=len(added),special=sum(x['special'] for x in obj['added_tokens']))
        self.merge=[x.split(' ') if isinstance(x,str) else x for x in obj['model']['merges']]
        self.special={x['id'] for x in obj['added_tokens'] if x['special']}
        self.extra=[x["content"] for x in obj["added_tokens"]]

    def verify(self,seq,text,name):
        assert all(i in self.bytes and i not in self.special for i in seq)
        raw=b''.join(self.bytes[i] for i in seq)
        assert raw==text.encode()
        decoded=self.engine.decode(list(seq),skip_special_tokens=False)
        assert decoded==text and json.loads(decoded[:-1]+'}')=={'name':name}
        # A non-base token cannot occur in an ordinary two-piece decomposition
        # unless its decoded text can occur in the replaced bytes.
        assert not any(t in text for t in self.extra)

    def paths(self,name,fmt):
        text,start,end=spelling(name,fmt)
        val=self.engine.encode(text,add_special_tokens=False)
        assert not any(val.special_tokens_mask)
        seq=tuple(val.ids)
        self.verify(seq,text,name)
        self.stats['canonical']+=1
        boundaries={len(text[:i].encode()) for i in range(len(text)+1)}
        left=0; valid=[]
        for j,t in enumerate(seq):
            right=left+len(self.bytes[t])
            if left<end and right>start:
                if start<=left<right<=end and left in boundaries and right in boundaries:
                    valid.append(j)
                else:
                    self.stats['name_boundary_cross_or_partial']+=1
            left=right
        out=[]
        for j in valid[:2]:
            b=self.bytes[seq[j]]
            self.stats['positions']+=1
            for s in range(1,len(b)):
                self.stats['splits']+=1
                if b[:s] in self.ids and b[s:] in self.ids:
                    alt=seq[:j]+(self.ids[b[:s]],self.ids[b[s:]])+seq[j+1:]
                    self.verify(alt,text,name)
                    out.append((alt,j))
        assert len(out)==len(set(z for z,_ in out))
        self.stats['alternates']+=len(out)
        return seq,tuple(out)

    def decode_prefix(self,p):
        return b''.join(self.bytes[t] for t in p)

