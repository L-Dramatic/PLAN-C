from calculus import *
from language import Byte,boundary
from freeze import save,R

def example(p,after=None):
    c=Trie([((0,),0),((1,),1)])
    s=Trie([((0,),0),((1,),1),((2,3),0)]+([((2,4),1)] if after else []))
    def score(h,tag):
        if not h:return {i:log(v) for i,v in enumerate(p)}
        return {3:log(after[0]),4:log(after[1])} if after else {3:0.}
    pc,lp,ce=c.exact(score,'C')
    ps,_,se=s.exact(score,'S')
    base=first(c,s.state,score,'S',lp,lambda *x:'name')
    book=Ledger(base,dict(D=pc,E=base['F']))
    before=book.snapshot()
    out=book.settle(s.state,score,"budget",truth=ps)
    outvals={k:v[0] for k,v in out["metrics"].items()}
    for a,b in out["metrics"].values():near(a,b)
    g=[]
    for t in (c,s):
        h=()
        while h not in t.paths:
            h+=(winner(score(h,""),t.A[h])[0],)
        g.append(t.paths[h])
    near(pc[0],p[0]/(p[0]+p[1]))
    if after:
        for k in "DEN":near(outvals[k],0 if after[0]==.6 else .2)
        near(ps[0],.6 if after[0]==.6 else .4)
    else:
        near(outvals["N"],0)
        near(ps[0],p[0]+p[2])
        assert g==([1,0] if p[2]==.4 else [1,1])
    return dict(input=p,after=after,C=pc,B=ps,greedy=g,zero=before["metrics"],metrics=outvals,formula_error=base["k_error"])

def tests():
    examples=[example((.26,.34,.4)),example((.26,.44,.30)),example((.36,.24,.4),(.6,.4)),example((.36,.24,.4),(.1,.9))]
    def z(h,tag):return {0:0.,1:1.,2:-.5,3:.6,4:-.9}
    pairs=[((0,2),0),((1,3),1)]
    c=Trie(pairs)
    p,lp,_=c.exact(z,"")
    assert first(c,c.state,z,"",lp,lambda *a:'tail')["epsilon"]==0
    for entries in (pairs[::-1],pairs+pairs,pairs+[((0,4),0)]):
        near(tv(Trie(entries).exact(z,"")[0],p),0)
    near(tv(Trie([(h,1-a) for h,a in pairs]).exact(z,"")[0],p[::-1]),0)
    for call in (lambda:norm({},[]),lambda:Trie(pairs+[((0,2),1)])):
        try:call()
        except AssertionError:pass
        else:raise ValueError("expected rejection")
    assert winner({3:2.,2:2.},[3,2])[0]==2
    assert [classify(i,j,[(1,4)],[0]) for i,j in [(0,1),(0,2),(1,4),(3,5),(4,6)]]==["shell","boundary","name","boundary","tail"]
    assert classify(3,5,[(1,4),(1,6)],[0,1])=="boundary"
    v={i:bytes([i]) for i in range(256)}
    v[256]=b"ab"
    b=Byte([b"abc",b"abd"],v,{k:i for i,k in v.items()})
    assert b.raw((256,))==b.raw((97,98))
    t=Trie([((256,99),0),((256,100),1),((97,98,99),0),((97,98,100),1)])
    def zz(h,tag):
        if not h:return {256:0.,97:0.}
        if h==(97,):return {98:0.}
        return {99:log(.8 if h==(256,) else .1),100:log(.2 if h==(256,) else .9)}
    near(t.exact(zz,"")[0][0],.45)
    import json
    raw=[json.dumps(x,ensure_ascii=False).encode()+b',' for x in ['a','ab','a"','火\\']]
    bb=Byte(raw,v,{k:i for i,k in v.items()})
    assert all(not bb.allowed[x] for x in raw)
    assert 257 not in bb.allowed[b''] and 300 not in bb.allowed[b'']
    return dict(examples=examples,passed=["no_exit","dedup","order","label","post","empty_mask","alias_conflict","tie","boundary","history","prefix_name","escape","utf8","ordinary_only"])
if __name__=="__main__":
    res=tests()
    save(R/"synthetic.json",res)
    print(res["passed"])

