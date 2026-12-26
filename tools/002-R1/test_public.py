"""CPU-only deterministic tests. Never opens research inputs or calls a model."""
import json,sys,os,time,tempfile,hashlib,unittest,copy
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import watch,probe,records as ck,verify_public as verify,export,synthetic
class MockMask:
    def compile(self,ss):return ss
    def compare(self,g,b,obs):
        return dict(counts=dict(checked=len(obs),terminal=sum(not b.state(h)[1] for h in obs)),errors=[])
def forward(self,h,uncached=False):
    z={v:(v%17)/10+(len(h)%4)*.3*(v%3) for v in self.lang.state(h)[1]}
    return z,10.
class Suite(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d=Path(self.tmp.name)
    def test_math(self):
        self.assertEqual(len(synthetic.tests()["passed"]),14)
    def test_resume(self):
        q=dict(id="fixture",family="fixture",function=[dict(name="ab"),dict(name="ac")])
        vocab={i:bytes([i]) for i in range(256)}
        vocab.update({256:b"ab",257:b"ac"})
        rev={b:i for i,b in vocab.items()}
        (self.d/"struct").mkdir()
        ck.atomic(self.d/"struct/000.json",dict(id_hash=hashlib.sha256(b"[1]").hexdigest()))
        prev=None
        for j,(fmt,goal) in enumerate(ck.PHASES):
            if goal==0:prev=None
            pair=[]
            for a,b in enumerate(probe.strings(q,fmt)):
                i=len(b)-4
                pair.append((list(b[:i])+[256+a]+list(b[-2:]),[(list(b),i)]))
            with patch.object(probe,"C",self.d),patch.object(probe,"prompt",return_value=("",[1])),patch.object(probe.Scorer,"forward",forward):
                d=probe.evaluate(q,pair,fmt,0,goal,None,vocab,rev,None,MockMask(),prev and prev["data"])
            meta=ck.metadata("lock",1,q,0,j,prev)
            p=self.d/str(j)
            row=ck.commit(p,d,meta,prev)
            self.assertEqual(ck.read(p,meta,prev),row)
            self.assertGreater(export.recompute(row["data"])["epsilon"],0)
            for m in [dict(meta,lock="stale"),dict(meta,attempt=2),dict(meta,ix=5),dict(meta,parent="invalid")]:
                with self.assertRaises(ValueError):ck.read(p,m,prev)
            p.write_text("{")
            with self.assertRaises(ValueError):ck.read(p,meta,prev)
            for name in ["reject","different_masks","extra_added","missing_ordinary","stop_error"]:
                invalid=copy.deepcopy(row["data"])
                invalid["masks"]["counts"][name]=1
                with self.assertRaises(ValueError):ck.validate(invalid,meta)
            with self.assertRaises(ValueError):ck.mask(dict(counts={"checked":3,"terminal":1},errors=[1]))
            prev=row
    def test_gate(self):
        qs=[dict(family=f) for f,n in enumerate([95]+[2]*5+[1]*56) for i in range(n)]
        ids=export.aliases(qs)
        ck.atomic(self.d/"lock.json",dict(base=ck.BASE,protocol=ck.PROTOCOL))
        def case(x,n,expected,passed=True,fail=False):
            ck.atomic(self.d/"checks.json",dict(controls=passed,trajectory=True,integrity=True,backend=True,
                     lock_sha256=hashlib.sha256((self.d/"lock.json").read_bytes()).hexdigest()))
            row={k+"_"+s:x for k in export.METS for s in ["lo","hi"]}
            row.update(CS="identical",CB="switch",SB="switch",M=.3,epsilon=.5,wall=1.)
            v={(u//161,u%161):row for u in range(n)}
            export.project(self.d,qs,ids,v,{(1,0)} if fail else set(),passed)
            out=verify.audit(self.d)
            self.assertEqual(out["decision"],expected)
            if n:self.assertEqual(out["stages"][0]["switches"]["CB"],min(n,161))
            return out
        case(.03,0,"unresolved")
        case(.03,160,"unresolved")
        case(.03,161,"unresolved",False)
        case(.03,161,"unresolved",True,True)
        case(.02,161,"unresolved")
        case(.001,161,"stop")
        self.assertEqual(case(.025,162,"review")["primary"],"space:0")
        self.assertEqual(case(.025,805,"review")["primary"],"space:32")
        p=self.d/"pairs.csv"
        saved=p.read_bytes()
        for bad in [saved+saved.splitlines(True)[1],b"".join(saved.splitlines(True)[:-1])]:
            p.write_bytes(bad)
            with self.assertRaises(AssertionError):verify.audit(self.d)
        p.write_bytes(saved)
        (self.d/"lock.json").write_text("{}")
        with self.assertRaises(AssertionError):verify.audit(self.d)
    def test_limits(self):
        for n,v in enumerate([256,80]):
            p=self.d/str(n)
            p.mkdir()
            for k,x in {"memory.current":"10","memory.max":str(v),"cpu.max":"200000 100000","cpuset.cpus.effective":"3-6"}.items():
                (p/k).write_text(x)
        dirs=list(self.d.iterdir())
        self.assertEqual(watch.inspect_memory(dirs,1000)["available"],70)
        self.assertEqual(watch.inspect_memory(dirs,50)["available"],50)
        self.assertEqual(watch.cpus(dirs,{4,5,9}),[4,5])
        for n,rss in [(511*watch.MiB,1),(watch.GiB,8*watch.GiB)]:
            with self.assertRaises(MemoryError):watch.check(dict(available=n),rss,0,watch.GiB,time.time()+5)
        with self.assertRaises(OSError):watch.check(dict(available=watch.GiB),0,8*watch.GiB,watch.GiB,time.time()+5)
    @unittest.skipUnless(sys.platform=="linux","requires Linux procfs")
    def test_supervisor(self):
        os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2])
        log=self.d/"monitor"
        def ok():return dict(available=watch.GiB)
        def broken():
            if (self.d/"pid").exists():raise OSError("synthetic monitor fault")
            return ok()
        self.assertEqual(watch.supervise([sys.executable,"-c","exit(7)"],time.time()+5,self.d,log,ok),7)
        for func,limit,error in [(ok,.65,TimeoutError),(broken,5,OSError)]:
            f=self.d/"pid"
            f.unlink(missing_ok=True)
            child=[sys.executable,"-c","import os,sys,time;open(sys.argv[1],'w').write(str(os.getpid()));time.sleep(30)",str(f)]
            with self.assertRaises(error):watch.supervise(child,time.time()+limit,self.d,log,func)
            self.assertFalse((Path("/proc")/f.read_text()).exists())
            self.assertLess(json.loads(log.read_bytes().splitlines()[-1])["exit"],0)
if __name__=="__main__":unittest.main(verbosity=2)
