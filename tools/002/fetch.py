import json,sys,urllib.request,urllib.parse,hashlib,time,os,datetime,re
from pathlib import Path
def sha(p):
 with p.open("rb") as f:return hashlib.file_digest(f,'sha256').hexdigest()
def get(url,path,limit,digest=None):
 p=Path(path)
 if p.exists():
  if digest:assert sha(p)==digest
  return p.read_bytes() if p.stat().st_size<30000000 else None
 log=Path("transfers.jsonl")
 q=p.with_suffix(p.suffix+".part")
 used=sum(json.loads(r)['received'] for r in log.read_bytes().splitlines()) if log.exists() else 0
 assert used+limit<3*1024**3-64*1024**2
 n=0
 rec=dict(url=url,path=path,time=datetime.datetime.now().astimezone().isoformat())
 try:
  start=q.stat().st_size if q.exists() else 0
  req=urllib.request.Request(url,headers={'Range':f'bytes={start}-'} if start else {})
  with urllib.request.urlopen(req,timeout=55) as r:
   assert r.url.startswith("https://")
   if start and r.status==200:
    assert used+limit<3*1024**3-64*1024**2
    start=0
   if r.status==206:assert r.headers['Content-Range'].startswith(f"bytes {start}-")
   assert int(r.headers.get('Content-Length',0))+start<=limit
   with q.open("ab" if start else "wb") as f:
    while block:=r.read(262144):
     n+=len(block)
     assert start+n<=limit
     f.write(block)
   assert n==int(r.headers.get("Content-Length",n))
   rec['sha256']=sha(q)
   if digest:assert rec['sha256']==digest
   q.rename(p)
   rec['size']=p.stat().st_size
 except Exception as exc:
  rec['error']=type(exc).__name__+str(getattr(exc,'code',''))
  raise
 finally:
  rec["received"]=n
  with log.open("a") as f: print(json.dumps(rec),file=f)
  print(path,n,rec.get('error','ok'),flush=True)
 if p.stat().st_size<30000000:return p.read_bytes()
hf='https://huggingface.co/Qwen/Qwen3-0.6B/resolve/c1899de289a04d12100db370d81485cdf75e47ca/'
if __name__=="__main__":
 for name in ['config.json','generation_config.json','tokenizer_config.json','tokenizer.json']:
  try:get(hf+name,'model/'+name,12000000,'aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4' if name=="tokenizer.json" else None)
  except Exception as e:print(type(e).__name__)
 for name,url in [('xgrammar','https://pypi.org/pypi/xgrammar/0.2.3/json'),('torch','https://download.pytorch.org/whl/cpu/torch/')]:
  try:
   data=get(url,'cache/'+name,5000000)
   if name=='xgrammar':
    d=json.loads(data)
    print(d['info']['requires_dist'],[z['filename'] for z in d['urls'] if "win" in z['filename']])
   else:print([x for x in data.decode().splitlines() if 'torch-2.10.0' in x and 'win_amd64' in x and 'cp313-' in x][:2])
  except Exception as e: print(type(e).__name__)
