"""Injected errors use temporary copies without the integrity layer."""
from pathlib import Path
import csv,sys,shutil,tempfile,unittest,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify_public import ROOT,verify,gate
class Public(unittest.TestCase):
    def test_faults(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            for key in ("reports/002","tools/002"):
                shutil.copytree(ROOT/key,folder/key)
            self.assertEqual(verify(folder)["decision"],"unresolved")
            def corrupt(name,what):
                path=folder/"reports/002"/(name+".csv")
                before=path.read_bytes()
                with path.open(newline="",encoding="utf8") as f:rows=list(csv.DictReader(f))
                what(rows)
                with path.open("w",newline="",encoding="utf8") as f:
                    w=csv.DictWriter(f,rows[0],lineterminator="\n")
                    w.writeheader();w.writerows(rows)
                with self.assertRaises(AssertionError):verify(folder)
                path.write_bytes(before)
            def mismatch(rows):
                r=next(x for x in rows if x["family"]!=rows[0]["family"] and x["layout"]==rows[0]["layout"])
                r["sample"],rows[0]["sample"]=rows[0]["sample"],r["sample"]
            corrupt("pairs",lambda a:a.append(a[0]))
            corrupt("pairs",lambda a:a.pop())
            corrupt("pairs",mismatch)
            corrupt("pairs",lambda a:a[0].update(D_lo=".3",D_hi=".2"))
            corrupt("pairs",lambda a:a[0].update(T_lo="0",T_hi="0"))
            corrupt("families",lambda a:a[0].update(n="90"))
            corrupt("summary",lambda a:a[0].update(checked="12"))
            corrupt("supplement/masks",lambda a:a[0].update(extra_padding="1"))
            corrupt("supplement/exit_edges",lambda a:a[0].update(edges="0"))
            corrupt("supplement/resources",lambda a:a[0].update(cpu="999"))
            corrupt("supplement/stages",lambda a:a[0].update(scored="1"))
            corrupt("summary",lambda a:a[0].update(greedy_switches="0"))
    def test_gate_math_only(self):
        sizes={k:1 if k<59 else 2 if k==59 else 5 for k in range(61)}
        values={k:[(.03,.04)]*n for k,n in sizes.items()}
        self.assertEqual(gate(values,sizes,True)[0],"review")
        values={k:[(0.,0.)]*n for k,n in sizes.items()}
        values[60]=[(.03,.04)]*5
        outcome,stats=gate(values,sizes,True)
        self.assertEqual(outcome,"stop")
        self.assertAlmostEqual(stats[0],.03/61)
        self.assertEqual(gate(values,sizes,False)[0],"unresolved")
        self.assertEqual(gate({k:[(0.,.03)]*n for k,n in sizes.items()},sizes,True)[0],"unresolved")
if __name__=="__main__":unittest.main()
