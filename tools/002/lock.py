from freeze import *
import sys,importlib.metadata as meta,platform,ast
from pathlib import Path
if __name__=="__main__":
    assert not (R/"lock.json").exists()
    assert sha(M/"model.safetensors")==load(R/"protocol.json")["weights"]
    assert load(R/"controls.json")["additional"]["exact_S_error"]<=1e-10
    records=[json.loads(r) for r in Path("transfers.jsonl").read_bytes().splitlines()]
    pkg={d.name:d.version for d in meta.distributions()}
    assert all(meta.version(k)==v for k,v in dict(torch="2.10.0+cpu",transformers="4.57.3",tokenizers="0.22.1",xgrammar="0.2.3").items())
    wheelhash={}
    for p in Path("wheels").glob("*.whl"):
        v=sha(p)
        assert any(r['path']==p.as_posix() and r.get('sha256')==v for r in records)
        wheelhash[p.name]=v
    files={}
    for p in sorted(Path("tools/002").glob("*.py")):
        ast.parse(p.read_bytes())
        files[p.as_posix()]=sha(p)
    save(R/"lock.json",dict(attempt="model01",time=stamp(),packages=pkg,python=platform.python_version(),os=platform.system(),
       wheel_sha256=wheelhash,files=files,command="python -B tools/002/watch.py run",protocol=sha(R/"protocol.json"),
       flags=dict(affinity=[0,1],torch=2,interop=1,blas=1,omp=1,rayon=1,xgrammar=1,network=False,trust_remote_code=False,seed=20261222)))
    print(stamp(),sha(R/"lock.json"),len(files),len(wheelhash))

