import os,sys,psutil,datetime,time,json,subprocess
from pathlib import Path
def run():
 p=psutil.Process()
 p.cpu_affinity([0,1])
 os.environ.update(OMP_NUM_THREADS="1",MKL_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",RAYON_NUM_THREADS="1",
   TOKENIZERS_PARALLELISM="false",TVM_FFI_DISABLE_TORCH_C_DLPACK="1",CUDA_VISIBLE_DEVICES="",HF_HUB_OFFLINE="1",
   HF_HUB_DISABLE_TELEMETRY="1",HF_HOME=str(Path("cache").resolve()),TVM_FFI_CACHE_DIR=str(Path("cache").resolve()))
 start=time.time()
 rec={"start":datetime.datetime.now().astimezone().isoformat(),"job":sys.argv[1],"peak":0,"cpu":0,"min_available":psutil.virtual_memory().available}
 child=subprocess.Popen([sys.executable,"-u","-B","tools/002/"+sys.argv[1]+".py",*sys.argv[2:]])
 deadline=datetime.datetime.fromisoformat("2026-12-23T07:45:11+08:00").timestamp()
 while child.poll() is None:
    try:
        family=[p]+p.children(recursive=True)
        rss=sum(q.memory_info().peak_wset for q in family)
        cpu=sum(sum(q.cpu_times()[:2]) for q in family)
        avail=psutil.virtual_memory().available
        rec.update(peak=max(rec["peak"],rss),cpu=max(rec["cpu"],cpu),min_available=min(rec["min_available"],avail))
        if rss>7.8*2**30 or avail<512*2**20 or time.time()>=deadline:
            rec["stop"]="safety"
            child.terminate()
        time.sleep(.2)
    except psutil.Error:pass
 rec.update(wall=time.time()-start,exit=child.wait())
 with open("jobs.jsonl","a") as f:print(json.dumps(rec),file=f)
 print(rec)
 sys.exit(rec["exit"])
if __name__=="__main__":run()
