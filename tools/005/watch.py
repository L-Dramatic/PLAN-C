"""Fail-closed Linux cgroup v2 monitor. All deadlines are absolute."""
import os,sys,time,signal,subprocess,math,json,shutil,datetime
from pathlib import Path
from functools import lru_cache
GiB=1<<30
MiB=1<<20
BJT=datetime.timezone(datetime.timedelta(hours=8))

def now():
    return datetime.datetime.now(BJT).isoformat(timespec="seconds")

@lru_cache(None)
def hierarchy():
    row=next(x for x in Path("/proc/self/cgroup").read_text().splitlines() if x.startswith("0::"))
    path=Path(row[3:])
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        if " - cgroup2 " not in line: continue
        root,mount=map(Path,line.split()[3:5])
        if path.is_relative_to(root):
            leaf=mount/path.relative_to(root)
        elif path==Path("/"):
            leaf=mount
        else:continue
        if ".." in leaf.parts or not (leaf/"cgroup.procs").exists():continue
        return [leaf,*[d for d in leaf.parents if mount in d.parents or d==mount]]
    raise OSError("No visible cgroup v2 hierarchy")

def meminfo():
    return next(int(r.split()[1])*1024 for r in Path("/proc/meminfo").read_text().splitlines() if r.startswith("MemAvailable:"))

def inspect_memory(dirs=None,host=None):
    host=meminfo() if host is None else host
    limits=[]
    free=host
    for d in hierarchy() if dirs is None else dirs:
        if not (d/"memory.max").exists():
            if (d/"memory.current").exists() or not (d/"cgroup.controllers").exists():
                raise OSError("incomplete memory controls")
            continue
        limit=(d/"memory.max").read_text().strip()
        used=int((d/"memory.current").read_text())
        cap=None if limit=="max" else int(limit)
        limits.append([cap,used])
        if cap is not None:free=min(free,max(0,cap-used))
    return dict(host=host,levels=limits,available=free)

def available():return inspect_memory()["available"]

def cpu_set(s):
    selected=set()
    for r in s.strip().split(","):
        a,*b=r.split("-")
        selected.update(range(int(a),1+int(b[0] if b else a)))
    return selected

def cpus(dirs=None,allowed=None):
    allowed=set(os.sched_getaffinity(0) if allowed is None else allowed)
    count=2
    for d in hierarchy() if dirs is None else dirs:
        if (d/"cpuset.cpus.effective").exists():
            allowed &= cpu_set((d/"cpuset.cpus.effective").read_text())
        if (d/"cpu.max").exists():
            n,p=(d/"cpu.max").read_text().split()
            if n!="max":count=min(count,max(1,int(n)//int(p)))
    result=sorted(allowed)[:count]
    if not result:raise OSError("empty cpuset")
    return result

def tree_rss(pid):
    todo=[pid]
    seen=set()
    total=0
    while todo:
        child=todo.pop()
        if child in seen:continue
        seen.add(child)
        work=Path("/proc")/str(child)
        try:
            total+=int((work/"statm").read_text().split()[1])*os.sysconf("SC_PAGE_SIZE")
            for childfile in (work/"task").glob("*/children"):
                todo.extend(map(int,childfile.read_text().split()))
        except (FileNotFoundError,ProcessLookupError):continue
    return total

def disk_usage(path):
    return sum(p.stat().st_blocks*512 for p in path.rglob("*") if p.is_file() and not p.is_symlink())

def check(m,rss,allocated,free,deadline):
    if time.time()>=deadline:raise TimeoutError("time budget")
    if rss>=7.8*GiB or m["available"]<512*MiB:raise MemoryError("memory budget")
    if allocated>=8*GiB-1024*MiB or free<256*MiB:raise OSError("storage budget")

def supervise(cmd,deadline,root,log,inspect=inspect_memory):
    root=Path(root)
    rec=dict(start=now(),cpus=cpus(),deadline=deadline,peak_rss=0,min_available=None,peak_disk=0)
    os.sched_setaffinity(0,rec["cpus"])
    before=time.monotonic()
    child=None
    last=0
    def monitor():
        nonlocal last
        m=inspect()
        rss=tree_rss(os.getpid())
        if time.monotonic()-last>3 or not last:
            rec["disk"]=disk_usage(root)
            last=time.monotonic()
        rec["peak_disk"]=max(rec["peak_disk"],rec["disk"])
        rec["peak_rss"]=max(rec["peak_rss"],rss)
        if rec["min_available"] is None or m["available"]<rec["min_available"]:
            rec["min_available"]=m["available"]
            rec["tightest"]=m
        check(m,rss,rec["disk"],shutil.disk_usage(root).free,deadline)
    def interrupt(*a):raise InterruptedError("termination")
    old={s:signal.signal(s,interrupt) for s in (signal.SIGTERM,signal.SIGHUP,signal.SIGINT)}
    try:
        monitor()
        env={k:os.environ[k] for k in ["PATH","HOME","LANG","TMPDIR","VIRTUAL_ENV"] if k in os.environ}
        env.update(OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1",
            RAYON_NUM_THREADS="1",TOKENIZERS_PARALLELISM="false",CUDA_VISIBLE_DEVICES="",
            HF_HUB_OFFLINE="1",HF_HUB_DISABLE_TELEMETRY="1",HF_HOME=str(root/"cache"),
            TVM_FFI_DISABLE_TORCH_C_DLPACK="1",PYTHONNOUSERSITE="1",PYTHONHASHSEED="0",TZ="Asia/Shanghai")
        child=subprocess.Popen(cmd,env=env,start_new_session=True,stdin=subprocess.DEVNULL)
        while child.poll() is None:
            monitor()
            time.sleep(.2)
        rec["exit"]=child.returncode
        return child.returncode
    except BaseException as e:
        rec["stop"]=type(e).__name__
        raise
    finally:
        for sig in old:signal.signal(sig,signal.SIG_IGN)
        if child:
            for sig in (signal.SIGTERM,signal.SIGKILL):
                try:os.killpg(child.pid,sig)
                except ProcessLookupError:break
                time.sleep(.15)
            rec["exit"]=child.wait(timeout=5)
        rec.update(end=now(),elapsed=time.monotonic()-before)
        with Path(log).open("a") as f:print(json.dumps(rec),file=f)
        for sig,func in old.items():signal.signal(sig,func)

if __name__=="__main__":
    os.umask(0o077)
    clock=json.loads(Path("clock.json").read_bytes())
    deadline=clock["stop_scoring"]
    assert clock["start"]<=time.time()<deadline<=clock["end"]-1800 and clock["end"]-clock["start"]<=21600
    sys.exit(supervise([sys.executable,"-B","-u",str(Path(__file__).with_name("run.py"))],deadline,
                       Path.cwd(),"evidence/monitor.jsonl"))
