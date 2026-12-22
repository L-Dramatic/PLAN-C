from fetch import *
import shutil
sys.path.insert(0,"tools/002")
from freeze import R,C,load
import psutil
assert psutil.virtual_memory().available>800*1024**2
assert shutil.disk_usage(".").free>4*1024**3
assert sum(p.stat().st_size for p in Path().rglob("*") if p.is_file())<4*1024**3
assert load(R/'synthetic.json')['passed']
rows=[load(C/'struct'/f"{i:03d}.json") for i in range(161)]
for f in ['space','compact']:
 assert [sum(r[f][k] for r in rows) for k in ['canonical','augmented']]==[458,2807]
assert not any(s["errors"] for r in rows for s in r["formats"].values())
print("stream only, available",psutil.virtual_memory().available,flush=True)
get(hf+'model.safetensors','model/model.safetensors',1550000000,load(R/'protocol.json')['weights'])
