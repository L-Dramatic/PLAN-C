import sys,unittest,tempfile,json,random
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from measures import *
class Audit(unittest.TestCase):
    def test_five_classes(self):
        self.assertEqual("abcde","".join(relation(0,0,y,z) for y,z in [(0,0),(1,1),(0,1),(1,0),(1,2)]))
        with self.assertRaises(ValueError):relation(0,1,0,0)
    def test_wrong_order(self):
        names=["a","b"]
        words=[('{"name":"'+x+'",').encode() for x in names]
        vocab={x:bytes([x]) for x in range(256)}
        pair=[(list(w),[]) for w in words]
        self.assertEqual(verify_order(names,pair,"compact",vocab)[0],words)
        with self.assertRaises(ValueError):verify_order(names,pair[::-1],"compact",vocab)
    def test_bad_checkpoint(self):
        sys.path.insert(0,str(here.parent/"002-R1"))
        import records
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"checkpoint"
            m=dict(lock="expected",goal=8)
            records.atomic(p,dict(meta=m,data={},hash="wrong"))
            with self.assertRaisesRegex(ValueError,"checkpoint integrity"):records.read(p,m)
            with self.assertRaisesRegex(ValueError,"checkpoint integrity"):records.read(p,dict(m,lock="other"))
    def test_winner(self):
        self.assertIsNone(top([.49,.3],[.7,.49]))
        self.assertIsNone(top([.2,.3],[.7,.8]))
        self.assertEqual(top([.52,.3],[.7,.48]),0)
    def test_boundary(self):
        spans=[(3,6),(3,7)]
        self.assertEqual([category(a,b,spans,[0,1]) for a,b in ((0,3),(1,4),(3,6),(6,7),(7,8))],
                         ["shell","boundary","name","boundary","tail"])
    def test_frontier(self):
        from itertools import product
        rng=random.Random(101)
        for n in range(2,5):
            for _ in range(12):
                choices=[]
                for side in range(2):
                    x=[rng.random() for i in range(n)]
                    x=[v/sum(x) for v in x]
                    choices.append(x)
                a,b=choices
                for x in cross_check(envelope(a,[]),envelope(b,[])):equal(x,tv(a,b))
                reachable=list(range(n))
                low,high=cross_check(envelope([.7*x for x in a],[(.3,reachable)]),
                                     envelope([.6*x for x in b],[(.4,reachable)]))
                for i,j in product(reachable,repeat=2):
                    u=[.7*x+.3*(k==i) for k,x in enumerate(a)]
                    v=[.6*x+.4*(k==j) for k,x in enumerate(b)]
                    self.assertTrue(low-TOL<=tv(u,v)<=high+TOL)
if __name__=="__main__":unittest.main()
