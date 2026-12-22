"""Necessary first-departure mask counts, no synthetic scores on research inputs."""
from language import *
from calculus import classify
def run():
    keep=list(range(33,127))+list(range(161,173))+list(range(174,256))
    inv={chr(i):i for i in keep}
    inv.update({chr(256+j):b for j,b in enumerate(i for i in range(256) if i not in keep)})
    vocab={v:bytes(inv[x] for x in s) for s,v in load(M/"tokenizer.json")["model"]["vocab"].items()}
    rev={v:k for k,v in vocab.items()}
    rows,paths=data()
    out=[]
    for ix,q in enumerate(rows):
        for fmt in ("space","compact"):
            c,s=trees(paths[q["id"]][int(fmt=="space")])
            b=Byte(strings(q,fmt),vocab,rev)
            for tag,target in (("B",b.state),("S",s.state)):
                edges=[]
                for h,allowed in c.A.items():
                    rt,ids=target(h)
                    assert allowed<=ids and c.R[h]<=rt
                    for v in sorted(ids-allowed):
                        g=h+(v,)
                        r,_=target(g)
                        kind=classify(len(b.raw(h)),len(b.raw(g)),b.spans(),r)
                        edges.append(dict(parent=h,token=v,kind=kind,reach=sorted(r),parent_C=len(c.R[h]),parent_target=len(rt)))
                out.append(dict(ix=ix,fmt=fmt,target=tag,edges=edges))
    save(C/"exit_masks.json",out)
    print("rows",len(out))
if __name__=="__main__":run()
