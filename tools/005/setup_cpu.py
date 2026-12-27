"""Run via watch.supervise in a private Linux directory before offline work."""
import os,sys,subprocess,urllib.request,urllib.parse,platform
from core import *
import time
R=Path("evidence")
M=Path("model")
stamp=time.time
load=read
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def replace(p,x):
    tmp=p.with_suffix(".partial")
    tmp.write_text(json.dumps(x))
    tmp.replace(p)

S=Path(__file__).resolve().parent
def fetch(url,out,expected,limit):
    if out.exists():
        assert out.stat().st_size==limit and digest(out)==expected
        return
    ledger=R/"reserved.json"
    items=load(ledger) if ledger.exists() else []
    items.append(dict(time=stamp(),file=out.name,bytes=limit))
    assert sum(x["bytes"] for x in items)+read("config.json")["prior_bytes"]+(128<<20)<3<<30
    replace(ledger,items)
    tmp=out.with_suffix(".part")
    with urllib.request.urlopen(url,timeout=90) as r,tmp.open("wb") as f:
        assert r.geturl().startswith("https://")
        while f.tell()<limit:
            b=r.read(min(1<<20,limit-f.tell()))
            if not b:break
            f.write(b)
        assert not r.read(1)
    assert tmp.stat().st_size==limit and digest(tmp)==expected
    tmp.replace(out)
def setup():
    assert (__debug__ and sys.version_info[:2]==(3,12) and platform.machine()=="x86_64" and sys.platform=="linux")
    assert Path.cwd().parent==Path("/workspaces") and not (Path.cwd().stat().st_mode&0o077)
    assert not any((p/".git").exists() for p in [Path.cwd(),*Path.cwd().parents])
    assert sys.prefix!=sys.base_prefix and Path(sys.prefix).parent==Path.cwd()
    protocol=read("config.json")
    protocol["model"]="Qwen/Qwen3-0.6B"
    dest=Path("wheels")
    dest.mkdir(exist_ok=True)
    M.mkdir(exist_ok=True)
    wheels=load(S/"linux312.json")
    files=[]
    for name,m in wheels.items():
        url=m["url"]
        assert url.startswith(("https://files.pythonhosted.org/packages/","https://download-r2.pytorch.org/whl/cpu/"))
        p=dest/urllib.parse.unquote(url.split("/")[-1])
        assert p.parent==dest and p.suffix==".whl"
        fetch(url,p,m["sha256"],m["cap"])
        files.append(str(p))
    pip=[sys.executable,"-I","-m","pip","--isolated","--disable-pip-version-check","--no-cache-dir"]
    subprocess.run([*pip,"install","--no-deps","--no-index","--no-compile",*files],check=True)
    subprocess.run([*pip,"check"],check=True)
    replace(R/"installed.json",{n:x["sha256"] for n,x in wheels.items()})
    sizes={"config.json":726,"generation_config.json":239,"tokenizer_config.json":9732,
           "tokenizer.json":11422654,"model.safetensors":1503300328}
    for n,h in protocol["files"].items():
        fetch("https://huggingface.co/"+protocol["model"]+"/resolve/"+protocol["revision"]+"/"+n,M/n,h,sizes[n])
if __name__=="__main__":setup()
