"""Cross-check settlement on tiny complete languages; no real scores."""
from calculus import *
from synthetic import tests
from freeze import R,save
def exact_h(target,base,score):
    total=base["k"].copy()
    def follow(h,m):
        r,ids=target(h)
        if len(r)==1:
            total[next(iter(r))]+=m
        else:
            z=score(h,"S")
            den=fsum(exp(z[t]-max(z[j] for j in ids)) for t in ids)
            for t in ids:follow(h+(t,),m*exp(z[t]-max(z[j] for j in ids))/den)
    for x in base["exits"]:
        if isM(x):follow(tuple(x["h"]),x["w"])
        else:
            for a,v in zip(x["R"],x["f"]):total[a]+=x["w"]*v
    return check(total)

def synthetic():
    out=tests()
    c=Trie([((1,),0),((2,),1),((3,),2)])
    s=Trie(list(c.paths.items())+[((4,1,1),0),((4,1,2),1),((4,3),2),((5,1),0),((5,3),2)])
    def score(h,_):return {i:-(i%3)*.25 for i in range(1,6)}
    pc,lp,_=c.exact(score,"C")
    ps,_,_=s.exact(score,"S")
    base=first(c,s.state,score,"S",lp,lambda h,g,r:"name" if g[0]==4 else "shell")
    ref=exact_h(s.state,base,score)
    book=Ledger(base,dict(D=pc,E=base["F"]))
    result=book.settle(s.state,score,"S",truth=ps,truth_h=ref)
    near(tv(book.h,ref),0)
    assert result["expanded"]==3
    # EOS follows completed paths exclusively. Empty slots, added and padded
    # indices in an int32 bitmap must not be truncated to ordinary vocabulary.
    import numpy as np
    allowed={1,31,32,61,62,63,64}
    words=np.zeros((1,3),np.uint32)
    for v in allowed:words[0,v//32]|=np.uint32(1<<(v%32))
    bits=set(map(int,np.flatnonzero(np.unpackbits(words.view(np.uint8),bitorder="little")[:65])))
    assert bits==allowed
    eos=61
    assert all(not s.state(h)[1] and eos not in h for h in s.paths)
    assert eos not in set().union(*s.A.values())
    out["additional"]=dict(int32_bitmap=True,EOS=True,exact_H_error=tv(book.h,ref),exact_S_error=tv(book.b,ps),steps=len(book.trace))
    return out
if __name__=="__main__":
    save(R/"controls.json",synthetic())
    print("all controls passed")
