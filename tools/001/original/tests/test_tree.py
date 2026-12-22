from pathlib import Path
import sys,unittest,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from tree import *
from finite import selftest
from codec import spelling
import verify

class Tests(unittest.TestCase):
    def test_math(self):
        s=selftest()
        self.assertAlmostEqual(s['exact']['dist']['A'],1/7)
        self.assertAlmostEqual(s['f_g']['dist']['A'],.475)
        self.assertEqual(s["post_difference"],0)
    def test_invariances(self):
        items=[((4,5),0),((4,6,8),1)]
        a=Trie(items)
        self.assertEqual(a.reach,Trie(items+items[::-1]).reach)
        self.assertEqual(a.map,Trie(items[::-1]).map)
        self.assertEqual(Trie([(p,1-i) for p,i in items]).depths,a.depths)
        self.assertIn((4,5,END),a.reach)
        self.assertRaises(AssertionError,Trie,items+[((4,5),1)])
    def test_boundary(self):
        # Tokens 21 and 22 include final name bytes and the next field delimiter.
        original=[((1,21,3),0),((1,22,4),1)]
        altered=[((1,21,5,6),0),((1,22,7),1)]
        crossing=[((1,23,3),0),((1,22,4),1)]
        def before(rows):
            t=Trie(rows)
            return {p:t.children[p] for p in t.children if len(t.reach[p])>1}
        self.assertEqual(before(original),before(altered))
        self.assertNotEqual(before(original),before(crossing))
        self.assertLessEqual(difference(product(original,weight)[0],product(altered,weight)[0]),TOL)
    def test_switch(self):
        a=[((1,2,8),0),((1,2,9),1)]
        b=[((1,3,6),0),((1,3,7),1)]
        x,y,u=map(Trie,[a,b,a+b])
        self.assertTrue(switch(x,y,u,bytes,[2,2])[1])
        self.assertLessEqual(mixture(x,y,u,( (1,),2,3)),TOL)
        self.assertFalse(switch(x,y,u,bytes,[1,1])[2])
        # Same label sets, different suffix languages.
        wrong=Trie(a+[((1,3,10),0),((1,3,11),1)])
        self.assertFalse(switch(x,y,wrong,bytes,[2,2])[2])
    def test_typed_names(self):
        for name in ['a"b','a\\b','火车','a.b','a_b','a\nb']:
            tight=spelling(name,0)[0];space=spelling(name,1)[0]
            self.assertEqual(tight.replace('":','": ',1),space)
            self.assertEqual(json.loads(tight[:-1]+'}')['name'],name)
    def test_distinguish(self):
        class Dummy:
            decode_prefix=staticmethod(bytes)
        a=[((1,2),0),((1,3),1)]
        e=[((1,4,5),0)]
        self.assertFalse(alternate(Trie(a+e),Trie(a),Dummy(),1)[0]['witness'])
        plus=e+[((1,4,6),1)]
        self.assertTrue(alternate(Trie(a+plus),Trie(a),Dummy(),1)[0]['witness'])
        self.assertEqual(verify.validate(Trie(a),a)[1],2)
if __name__=="__main__":unittest.main()
