import json
import sys
import unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path(sys.argv.pop(1))/"deps")]
from score import Rules, extract, same, readonly, fallback, rename
from pairs import ARMS, FIELDS, join, changes


def spec(name, key, kind="string", fmt=None):
    field={"type":kind}
    if fmt:
        field["format"]=fmt
    return {"name":name,"parameters":{"type":"object","properties":{key:field,"option":{"type":"string"}},
                                      "required":[key],"additionalProperties":False}}


def call(key,value,name="test"):
    return dict(name=name,arguments={key:value})


class Tests(unittest.TestCase):
    def setUp(self):
        self.r=Rules({"tools":[spec("test","title"),spec("mail","to","string","email"),
                               spec("time","when","string","date-time"),spec("count","n","integer"),
                               spec("db","sql")]})
        self.gold=call("title","Hello")

    def test_duplicate_constant(self):
        for x in ['{"a":{"x":2,"x":3}}','{"v":NaN}','{"v":Infinity}','{"v":-Infinity}','{"v":','bad {x} {}']:
            self.assertEqual(extract(x),(None,False))

    def test_fences_and_escapes(self):
        obj={"a":'{"x} \\"}'}
        raw=json.dumps(obj)
        self.assertEqual(extract(" \n"+raw),(obj,True))
        self.assertEqual(extract("\x60\x60\x60JSON\n"+raw+"\x60\x60\x60"),(obj,False))
        self.assertEqual(extract("prose "+raw+"{}"),(obj,False))

    def test_shape_required_extra(self):
        t=self.gold
        for x in [dict(t,debug=True),dict(t,arguments={}),dict(t,arguments={"title":"Hello","q":"a"})]:
            self.assertTrue(self.r.errors(x))
        other=dict(t,arguments={"title":"Hello","option":"a"})
        for a,b in [(other,t),(t,other)]:
            self.assertFalse(self.r.score(a,b)[0]["strict_success"])

    def test_list(self):
        self.assertTrue(self.r.eq("cc",["B","a"],["A","b"]))
        for a,b in [(["A","a"],["a"]),(["b"],["B","b"])]:
            self.assertFalse(self.r.eq("cc",a,b))

    def test_time_and_format(self):
        x="2020-01-01T00:00:00Z"
        self.assertTrue(self.r.eq("when",x,"2019-12-31T20:00:00-04:00"))
        self.assertFalse(self.r.eq("when",x,"2020-01-01T01:00:00Z"))
        self.assertTrue(self.r.errors(call("when","2020-02-31T12:00:00Z","time")))
        self.assertFalse(self.r.errors(call("when",x,"time")))

    def test_mail(self):
        self.assertFalse(self.r.errors(call("to","test@example.org","mail")))
        self.assertTrue(self.r.errors(call("to","a..b@example.org","mail")))
        self.assertTrue(self.r.errors(call("to","nonsense","mail")))

    def test_sql(self):
        for sql in ["",";","DELETE FROM demo","SELECT 1; SELECT 2","SELECT * INTO dest FROM tab"]:
            self.assertFalse(readonly(sql))
        self.assertTrue(readonly("WITH v AS (SELECT 1) SELECT * FROM v"))
        self.assertTrue(self.r.eq("sql","select 1;","SELECT 1"))
        self.assertFalse(self.r.eq("sql","SELECT 'a'","SELECT 'A'"))

    def test_boolean_and_numbers(self):
        self.assertFalse(same(True,1))
        self.assertFalse(same({"x":[1]},{"x":[1.0]}))
        self.assertTrue(self.r.eq("n",True,1))
        self.assertTrue(self.r.errors(call("n",True,"count")))

    def test_text(self):
        self.assertTrue(self.r.eq("title","Ａ B !!","a  b"))
        self.assertFalse(self.r.eq("title","Ａ B !!","a  b",True))

    def test_choice(self):
        bad=call("title","Hello","absent")
        self.assertFalse(self.r.score(bad,self.gold)[0]["tool_name_correct"])
        self.assertEqual(rename(bad,self.r),(self.gold,1,"unique"))
        self.assertEqual(rename(call("x",1),self.r)[1],0)
        self.assertEqual(rename(None,self.r)[2],"parse")
        self.assertEqual(rename(dict(bad,debug=1),self.r)[2],"shape")
        self.assertEqual(rename(self.gold,self.r)[2],"valid")
        r=Rules({"tools":[spec("a","title"),spec("b","title")]})
        self.assertEqual(rename(bad,r),(bad,2,"multiple"))
        for gold in [self.gold,call("title","different")]:
            for b in [None,self.gold]:
                self.r.score(b,gold)
                self.assertEqual(rename(bad,self.r)[0],self.gold)
                self.assertEqual(fallback(not self.r.errors(bad)),"B")
                self.assertEqual(fallback(not self.r.errors(self.gold)),"A")

    def test_order(self):
        a={"a":1,"b":[2,3]}
        b={"b":[2,3],"a":1}
        self.assertTrue(same(a,b))
        self.assertFalse(same(a,b,True))
        self.assertFalse(same(a,dict(b,b=[3,2])))
        self.assertEqual(changes(None,self.gold,1)[0],"parse_transition")

    def test_pair_integrity(self):
        rows=[dict(dict.fromkeys(FIELDS,False),query=str(i),truth={"v":1},raw="{}",split="id",
                   example_index=i,arm=a) for i in range(2) for a in ARMS["old"]]
        def run(seq):
            return join("old",map(json.dumps,seq),2,("id",))
        self.assertEqual(run(rows),run(rows[::-1]))
        for seq in [rows[1:],rows+rows[:1],[dict(rows[0],truth={"v":True})]+rows[1:],
                    [dict(rows[0],query="other")]+rows[1:],[dict(rows[0],arm="bad")]+rows[1:]]:
            self.assertTrue(run(seq)[1])


if __name__=="__main__":
    unittest.main()
