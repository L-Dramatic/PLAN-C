"""Synthetic complete-tree examples. No saved research inputs required."""
import sys,unittest,itertools,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rules import *
from crosscheck import check

class Toy:
    words=(b"xyzab",b"xyzac")
    def __init__(self,cross=False):
        self.v=dict(enumerate([b"x",b"xy",b"xyz",b"y",b"z",b"yz",b"a",b"ab",b"ac",b"b",b"c"]))
        if cross:self.v[11]=b"xyza"
    def raw(self,h):return b"".join(self.v[i] for i in h)
    def spans(self):return [(3,5),(3,5)]
    def state(self,h):
        s=self.raw(h)
        ids={i for i,w in enumerate(self.words) if w.startswith(s)}
        return ids,{t for t,u in self.v.items() if any(self.words[i].startswith(s+u) for i in ids)}

class Canonical:
    paths={(2,7):0,(2,8):1}
    A={():{2},(2,):{7,8}}
    R={():{0,1},(2,):{0,1},(2,7):{0},(2,8):{1}}
    n=2

def fixture(cross=False,seed=4):
    c,b=Canonical(),Toy(cross)
    rng=random.Random(seed)
    scores={}
    def fill(h):
        ids=b.state(h)[1]
        if ids:scores[h]={i:rng.uniform(-4,4) for i in sorted(ids)}
        for i in ids:fill(h+(i,))
    fill(())
    return c,b,scores

def exact(c,b,z,rule=None):
    final=[0.,0.];canon=[0.,0.];extra=[]
    def go(h,w):
        reach,ids=b.state(h)
        if not ids:
            i,=reach
            final[i]+=w
            if h in c.paths:canon[i]+=w
            return
        if rule=="C":ids=c.A[h]
        if rule=="J1" and h==():ids=ids-{0}
        if rule=="J2" and h==():ids=ids-{0,1}
        weights={t:exp(z[h][t]) for t in ids}
        for t,m in weights.items():
            g=h+(t,)
            value=w*m/sum(weights.values())
            if h in c.A and t not in c.A[h]:
                extra.append(dict(h=g,w=value,R=sorted(b.state(g)[0]),kind="shell" if len(b.raw(g))<=3 else "other"))
            go(g,value)
    go((),1.)
    return final,dict(k=canon,epsilon=fsum(x["w"] for x in extra),exits=extra)

class Tests(unittest.TestCase):
    def test_single_multiple(self):
        c,b,z=fixture()
        self.assertEqual(deleted(c,b,(),"J1",((),0)),{0})
        self.assertEqual(deleted(c,b,(),"J2",None),{0,1})
        self.assertEqual(deleted(c,b,(),"J1",((2,),0)),set())
        with self.assertRaises(ValueError):deleted(c,b,(),"J1",None)
    def test_boundary(self):
        c,b,z=fixture(True)
        self.assertIn(11,constrained(c,b,(),"J2",None))
        self.assertIn(6,constrained(c,b,(2,),"J2",None))
    def test_outside(self):
        c,b,z=fixture()
        self.assertEqual(constrained(c,b,(0,),"J2",None),b.state((0,))[1])
    def test_distinct_sequences(self):
        c,b,z=fixture()
        z[()]={0:3,1:4,2:0}
        z[(1,4)]={6:0,7:1,8:2}
        z[(2,)]={6:0,7:2,8:1}
        self.assertEqual(b.raw((1,4)),b.raw((2,)))
        self.assertEqual(greedy(c,b,z,"J1",((),0))["reach"],[1])
        self.assertEqual(greedy(c,b,z,"J2",None)["reach"],[0])
    def test_missing(self):
        c,b,z=fixture()
        z[()]={0:1,1:2,2:0}
        del z[(1,)]
        obs=greedy(c,b,z,"J1",((),0))
        self.assertTrue(obs["missing"])
        self.assertEqual(resolve(0,obs,(False,False)),(None,"unknown"))
        self.assertEqual(resolve(0,obs,(True,False)),(0,"certificate"))
        with self.assertRaises(ValueError):resolve(1,{"reach":[0]},(True,False))
    def test_ties(self):
        self.assertEqual(choose({1:3,2:3},{2,1}),1)
        self.assertEqual(certificate(.25,.25,2),(False,False))
    def test_precondition_fails(self):
        c,b,z=fixture(True)
        self.assertIsNone(condition(c,b,z,exact(c,b,z)[1]))
    def test_single_tool_exit(self):
        low,high,pending=frontier([.2,.4],[(.4,{0})],[.5,.5])
        close(low,.1);close(high,.1);close(pending,0.)
    def test_full_tree(self):
        for cross,seed in itertools.product([False,True],range(20)):
            c,b,z=fixture(cross,seed)
            pc,_=exact(c,b,z,"C");base=exact(c,b,z)[1]
            g=0 if z[(2,)][7]>=z[(2,)][8] else 1
            for rule in ["J1","J2"]:
                j,ref=exact(c,b,z,rule)
                got,k,masks=calculate(c,b,z,pc,base,g,rule,((),0))
                check(c,b,z,pc,base,rule,((),0),got,k,masks)
                close(got["r"],ref["epsilon"])
                for x,y in zip(k,ref["k"]):close(x,y)
                tv=.5*sum(abs(x-y) for x,y in zip(j,pc))
                self.assertTrue(got["tv_lo"]-EPS<=tv<=got["tv_hi"]+EPS)
                if not cross and rule=="J2":close(got["r"],condition(c,b,z,base)["prediction"])
if __name__=="__main__":unittest.main()
