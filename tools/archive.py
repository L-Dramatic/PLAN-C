"""Local PLAN-C queue, wake signal and readback receipts. Windows desktop only."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import delivery as d
import visible as v

HOME=Path(os.environ.get("LOCALAPPDATA",str(Path.home()))) / "PlanC-1506269539"
CONFIG=HOME/"project.json"
PAUSE=HOME/"PAUSE"
QUEUE=HOME/"queue.json"
CODE=("archive.py","delivery.py","visible.py")


def put(file,value):
    tmp=file.with_suffix(".tmp"+secrets.token_hex(4))
    tmp.write_text(json.dumps(value,indent=2,ensure_ascii=False),encoding="utf8")
    tmp.replace(file)


def read(file):
    return json.loads(file.read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def prepare(base,sid,since):
    root=Path.cwd().resolve(strict=True)
    v.check(HOME.is_dir() and not any(HOME.iterdir()),"fresh-folder-required")
    v.check((root/"tools"/"archive.py")==Path(__file__).resolve(),"installer-root")
    v.check(not (root/".codex"/"hooks.json").exists(),"existing-hooks")
    cfg=dict(root=str(root),url=d.URL,ref=d.REF,repository=d.RID,base=base,
             initial_session=sid,since=since,secret=secrets.token_hex(32),
             deny=[os.environ["USERNAME"],os.environ["COMPUTERNAME"],d.ACCOUNT])
    d.github(d.local_check(cfg))
    v.check(d.head(root,d.URL)==base and d.git(root,"rev-parse","HEAD").decode().strip()==base,"base")
    for fn in CODE:
        v.check(d.content(root,base,"tools/"+fn)==(root/"tools"/fn).read_bytes(),"code")
    header=d.content(root,base,v.INDEX).decode().split(v.MARK)[0]
    cfg["header"]=sha(header.encode())
    v.validate_index(d.content(root,base,v.INDEX),cfg["header"])
    file=dict(v.sessions(cfg))[sid]
    with file.open("rb") as f:
        while True:
            offset=f.tell()
            line=f.readline()
            v.check(line,"start-not-found")
            if since.encode() in line[:100] and b"task_started" in line[:180]:
                first=json.loads(line)
                v.check(first["type"]=="event_msg" and first["timestamp"]==since,"start")
                cfg["offset"]=offset
                cfg["first"]=v.uid(cfg,sid,first["payload"]["turn_id"])
                break
    initial=next(v.extract(cfg,sid,file))
    v.check(initial["key"]==cfg["first"] and initial["messages"][0][1]=="用户"
            and "plan-c_CODEX_NEXT_000_repository_setup.md" in initial["messages"][0][2],"bootstrap")
    PAUSE.touch()
    put(QUEUE,{})
    for fn in CODE:
        shutil.copyfile(root/"tools"/fn,HOME/fn)
    put(CONFIG,cfg)
    cmd=f'"{sys.executable}" -I -S -B "{HOME / "archive.py"}" wake'
    hooks={"hooks":{event:[{"hooks":[{"type":"command","command":cmd,"timeout":3}]}]
                    for event in ("SessionStart","Stop","Interrupt")}}
    hook=root/".codex"/"hooks.json"
    hook.parent.mkdir(exist_ok=True)
    with hook.open("x",encoding="utf8") as f:
        json.dump(hooks,f,indent=2)
    put(HOME/"hook-hash.json",sha(hook.read_bytes()))


def process(item,cfg,folder,queue,guard):
    key=item["key"]
    q=queue.setdefault(key,{})
    if q.get("state") in ("verified","private","held") or q.get("next",0)>time.time():
        return
    if item["status"] in ("进行中","等待最终答复"):
        if q.get("reason")!=item["status"]:
            q.update(state="pending",reason=item["status"],time=v.now())
            put(folder/"queue.json",queue)
        return
    try:
        name,body=v.render(item,cfg)
        v.check(q.get("digest",sha(body))==sha(body),"content-changed")
        q.update(state="sending",file=name,digest=sha(body),time=v.now(),reason=item["status"])
        put(folder/"queue.json",queue)
        commit=d.deliver(cfg,folder,name,body,item["status"],guard)
        q.update(state="verified",reason="reachable-and-byte-checked",commit=commit,time=v.now())
    except v.Block as exc:
        q.update(state="private" if str(exc)=="private" else "held",reason=str(exc),time=v.now())
    except d.Transient as exc:
        n=q.get("attempts",0)+1
        q.update(state="retry" if n<7 else "held",reason=str(exc),attempts=n,
                 next=time.time()+min(600,5*2**n),time=v.now())
    except Exception as exc:
        q.update(state="held",reason=type(exc).__name__,time=v.now())
    put(folder/"queue.json",queue)


def guard(cfg):
    v.check(not PAUSE.exists() and cfg==read(CONFIG),"paused-or-binding")
    d.github(d.local_check(cfg))
    v.check(not PAUSE.exists(),"paused")


def watch(cfg):
    import msvcrt
    with (HOME/"worker.lock").open("a+b") as lock:
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        queue=read(QUEUE)
        seen={}
        last=0
        while not PAUSE.exists() and CONFIG.exists():
            try:
                for sid,path in v.sessions(cfg):
                    sig=(path.stat().st_size,path.stat().st_mtime_ns)
                    if seen.get(sid)==sig:
                        continue
                    retry_at=[]
                    for item in v.extract(cfg,sid,path):
                        if PAUSE.exists():
                            return
                        process(item,cfg,HOME,queue,lambda:guard(cfg))
                        rec=queue[item["key"]]
                        if rec["state"]=="retry":
                            retry_at.append(rec["next"])
                    if not retry_at:
                        seen[sid]=sig
                if time.time()-last>25:
                    put(HOME/"health.json",dict(time=v.now(),state="watching"))
                    last=time.time()
            except Exception as exc:
                put(HOME/"health.json",dict(time=v.now(),state=type(exc).__name__))
                last=0
            for _ in range(8):
                if PAUSE.exists():
                    return
                if (HOME/"wake").exists():
                    (HOME/"wake").unlink(missing_ok=True)
                    break
                time.sleep(.25)


def main():
    action=sys.argv[1]
    if action=="install":
        prepare(*sys.argv[2:])
        return
    if action=="status":
        print("installed",CONFIG.exists(),"paused",PAUSE.exists())
        for file in (HOME/"health.json",QUEUE):
            if file.exists():
                print(json.dumps(read(file),ensure_ascii=False,indent=2))
        return
    cfg=read(CONFIG)
    if action=="wake":
        evt=json.load(sys.stdin)
        if evt.get("hook_event_name") in ("SessionStart","Stop","Interrupt") and v.real(evt["cwd"])==Path(cfg["root"]) and not PAUSE.exists():
            (HOME/"wake").touch()
    elif action=="watch":
        watch(cfg)
    elif action=="pause":
        PAUSE.touch()
    elif action=="resume":
        d.github(d.local_check(cfg))
        PAUSE.unlink(missing_ok=True)
    elif action=="retry":
        v.check(PAUSE.exists(),"pause-first")
        queue=read(QUEUE)
        rec=queue[sys.argv[2]]
        v.check(rec["state"] in ("retry","held") and rec["reason"] not in ("review","identifier","private"),"requires-review")
        rec.update(state="retry",attempts=0,next=0)
        put(QUEUE,queue)
    elif action=="unhook":
        v.check(PAUSE.exists(),"pause-first")
        hook=Path(cfg["root"])/".codex"/"hooks.json"
        v.check(sha(hook.read_bytes())==read(HOME/"hook-hash.json"),"hooks-changed")
        hook.unlink()
    else:
        raise SystemExit("status | watch | pause | resume | retry KEY | unhook")


if __name__=="__main__":
    main()
