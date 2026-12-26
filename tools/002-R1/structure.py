from language import *
import traceback
def run(runtime):
    rows,paths=data()
    tok,vocab,V=runtime
    rev={v:k for k,v in vocab.items()}
    print("vocab",len(vocab),V,tok.eos_token_id,len(tok))
    try:backend=Backend(tok,V,vocab)
    except Exception:
        traceback.print_exc()
        backend=None
    dr=C/"struct"
    dr.mkdir(exist_ok=True)
    for ix,q in enumerate(rows):
        path=dr/f"{ix:03d}.json"
        if path.exists():raise RuntimeError("uncertified structure cache")
        txt,ids=prompt(q,tok)
        rec=dict(input_tokens=len(ids),id_hash=hashlib.sha256(json.dumps(ids).encode()).hexdigest(),text_hash=hashlib.sha256(txt.encode()).hexdigest(),formats={})
        for fmt in ("space","compact"):
            start=time.monotonic()
            pair=paths[q["id"]][int(fmt=="space")]
            ss=strings(q,fmt)
            c,s=trees(pair)
            b=Byte(ss,vocab,rev)
            stats=Counter()
            for p,i in s.paths.items():
                assert b.raw(p)==ss[i] and b.R[b.raw(p)]=={i}
                assert tok.decode(ids+list(p),clean_up_tokenization_spaces=False).encode()==txt.encode()+ss[i]
                assert len(ids)+len(p)+1<=load(M/"config.json")["max_position_embeddings"]
                if p in c.paths:
                    assert tok.encode(ss[i].decode(),add_special_tokens=False)==list(p)
                    both=tok.encode(txt+ss[i].decode(),add_special_tokens=False)
                    stats["retokenized"]+=int(both!=ids+list(p))
                    offsets=tok(txt+ss[i].decode(),add_special_tokens=False,return_offsets_mapping=True)["offset_mapping"]
                    stats["cross_input"]+=int(any(a<len(txt)<z for a,z in offsets))
            for i,(p,alts) in enumerate(pair):
                l,r=b.spans()[i]
                j=0;valid=[]
                raw=ss[i]
                for at,v in enumerate(p):
                    k=j+len(vocab[v])
                    if l<=j<k<=r and raw[:j].decode(errors="ignore").encode()==raw[:j] and raw[:k].decode(errors="ignore").encode()==raw[:k]:valid.append(at)
                    j=k
                expected=[]
                for at in valid[:2]:
                    seg=vocab[p[at]]
                    for j in range(1,len(seg)):
                        if seg[:j] in rev and seg[j:] in rev:
                            expected.append([p[:at]+[rev[seg[:j]],rev[seg[j:]]]+p[at+1:],at])
                assert alts==expected
            assert all(s.R[h]<=b.state(h)[0] and a<=b.state(h)[1] for h,a in s.A.items())
            cases=[("short",ss,c,s,b)]
            if fmt=="space":
                long=[x+b' "arguments": {}}' for x in ss]
                lc=Trie([(tok.encode(t.decode(),add_special_tokens=False),a) for a,t in enumerate(long)])
                lb=Byte(long,vocab,rev)
                rec["boundary"]={"C":boundary(c,lc),"B":boundary(b,lb,True)}
                rec["cross"]=[sum(1 for p,a in lc.paths.items() if len(ss[a]) not in {len(lb.raw(p[:i])) for i in range(len(p)+1)}),
                    sum(1 for h in lb.R for t in lb.allowed[h] if any(len(h)<len(ss[a])<len(h)+len(vocab[t]) for a in lb.R[h+vocab[t]]))]
                cases.append(("extended",long,lc,lc,lb))
            stats.update(canonical=len(c.paths),augmented=len(s.paths))
            for label,seq,ct,st,lang in cases:
                all_h=set(st.R)|{h for H in lang.rep.values() for h in H}
                for h in all_h:
                    assert lang.raw(h) in lang.R
                res=dict(byte_states=len(lang.R),paired=sum(len(H)>1 for H in lang.rep.values()),histories=len(all_h),C_prefixes=len(ct.R))
                if backend:
                    try:
                        g=backend.compile(seq)
                        res.update(backend.compare(g,lang,all_h))
                    except Exception as exc:
                        traceback.print_exc()
                        res["blocked"]=type(exc).__name__
                        backend=None
                rec["formats"][fmt+"_"+label]=res
            rec[fmt]=dict(stats)
            rec[fmt]["seconds"]=time.monotonic()-start
        save(path,rec)
        if ix%20==0:print(ix,{k:(v["histories"],len(v.get("errors",[]))) for k,v in rec["formats"].items()})
    print("done",len(list(dr.glob("*.json"))))
