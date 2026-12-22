"""Fixed-file retrieval only. No dataset loaders, model code or credentials."""
from pathlib import Path
import hashlib,json,datetime,sys,urllib.request
L=Path('local/private')
def get(url,rel,cap=36*1024**2):
    file=L/rel
    if file.exists():
        return file.read_bytes()
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"plan-c-cpu-audit/1"}),timeout=30) as r:
            data=r.read(cap+1)
            if len(data)>cap or (rel.endswith('.pdf') and not data.startswith(b'%PDF')):raise ValueError('size or type')
            stamp=r.headers.get('X-Repo-Commit')
        file.parent.mkdir(exist_ok=True,parents=True)
        file.write_bytes(data)
        rec=dict(time=datetime.datetime.now().astimezone().isoformat(timespec='seconds'),url=url,path=rel,size=len(data),sha256=hashlib.sha256(data).hexdigest(),header=stamp)
        with (L/'fetch.jsonl').open('a') as f:print(json.dumps(rec),file=f)
        print(rel,len(data),flush=True)
        return data
    except Exception as exc:
        with (L/'errors.log').open('a') as f:print(rel,type(exc).__name__,str(exc)[:100],file=f)
        print(rel,type(exc).__name__,str(exc)[:90],flush=True)
        return None

def sources():
    for ident,kind,repo in [('bfcl','datasets','gorilla-llm/Berkeley-Function-Calling-Leaderboard'),('q3','models','Qwen/Qwen3-4B-Instruct-2507'),('q25','models','Qwen/Qwen2.5-7B-Instruct')]:
        m=get(f'https://huggingface.co/api/{kind}/{repo}',f'sources/{ident}.json')
        if m is None:continue
        rev=json.loads(m)['sha']
        print(ident,rev,flush=True)
        base='https://huggingface.co/'+('datasets/' if ident=='bfcl' else '')+repo+'/resolve/'+rev+'/'
        if ident=='bfcl':
            get(base+'README.md','inputs/bfcl/README.md')
        else:
            for name in ('tokenizer_config.json','tokenizer.json'):
                get(base+name,'inputs/'+ident+'/'+name)
if __name__=='__main__':
    if sys.argv[1]=='sources':sources()
    if sys.argv[1]=='papers':
        for tag,url in zip('surface gad proposal cligen draft pa interface shape parser trie'.split(),[
         'https://aclanthology.org/2021.emnlp-main.564.pdf','https://arxiv.org/pdf/2405.21047',
         'https://proceedings.mlr.press/v306/dang26c/dang26c.pdf','https://arxiv.org/pdf/2612.20920v2',
         'https://proceedings.mlr.press/v306/reddy26a/reddy26a.pdf','https://aclanthology.org/2026.acl-long.948.pdf',
         *['https://arxiv.org/pdf/'+num for num in ['2610.20576','2609.34971','2608.10137','2608.12574']]]):
            get(url,'literature/'+tag+'.pdf')
