"""Negative controls. Only mutate isolated copies, never invoke historical code."""
import csv
from pathlib import Path
import shutil, subprocess, sys, tempfile, unittest

root=Path(__file__).resolve().parents[2]

class PublicAudit(unittest.TestCase):
    def test_faults(self):
        with tempfile.TemporaryDirectory() as sandbox:
            base=Path(sandbox)
            reports=base/"reports/001"
            script=base/"tools/001/verify_public.py"
            # Omit the checksum layer so these controls exercise consistency itself.
            for folder in ("tools/001","reports/001"):
                for p in (root/folder).rglob("*"):
                    if p.suffix in (".json",".py",".csv") and p.name!="FILES.csv":
                        q=base/p.relative_to(root)
                        q.parent.mkdir(exist_ok=True,parents=True)
                        shutil.copyfile(p,q)
            def execute():
                return subprocess.run([sys.executable,"-I","-B","-S",str(script)],cwd=base,capture_output=True)
            clean=execute()
            self.assertEqual(clean.returncode,0,clean.stderr)
            for file,field,value in [
                ("structure","sample",None),("structure","included","0"),
                ("supplement/forks","node_delta",0),("supplement/forks","agree_B",0),
                ("supplement/diagnostics","layout","unpaired"),("supplement/diagnostics","ab_node_delta",1),
                ("supplement/pooled_cost","nodes",0),("supplement/joint","n",0),
                ("summary","n",-1),("cost","mean",-1)]:
                with self.subTest(file=file,field=field):
                    p=reports/(file+".csv")
                    previous=p.read_bytes()
                    with p.open(encoding="utf8",newline="") as f:
                        rows=list(csv.DictReader(f))
                    rows[0][field]=rows[1][field] if value is None else value
                    with p.open("w",encoding="utf8",newline="") as f:
                        w=csv.DictWriter(f,rows[0].keys())
                        w.writeheader()
                        w.writerows(rows)
                    bad=execute()
                    p.write_bytes(previous)
                    self.assertNotEqual(bad.returncode,0)
                    self.assertIn(b"AssertionError",bad.stderr)

if __name__=="__main__":
    unittest.main()

