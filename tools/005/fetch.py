"""Only the frozen SGD training files. Verify upstream Git object and length."""
import hashlib,json,sys,time,urllib.request
from pathlib import Path
repo="google-research-datasets/dstc8-schema-guided-dialogue"
revision="e852981ae34990f4358979625854259302feaa78"
def download(root):
    ledger=root/'attempts.jsonl'
    used=sum(json.loads(l)['reserved'] for l in ledger.read_bytes().splitlines()) if ledger.exists() else 0
    def get(url,n):
        nonlocal used
        for i in range(4):
            used+=n
            assert used<=950*2**20 and time.time()<1798387852
            with ledger.open('a') as log:print(json.dumps(dict(reserved=n,attempt=i+1,time=time.time())),file=log)
            try:
                with urllib.request.urlopen(url,timeout=45) as r:
                    assert r.geturl()==url
                    data=r.read(n+1)
                    return data
            except OSError:
                if i==1 and 'raw.githubusercontent.com' in url:return b''
                if i==3:raise
                time.sleep(2**i)
    listing={}
    for folder in ['','train']:
        p=root/(folder+'-list.json')
        if not p.exists():p.write_bytes(get(f'https://api.github.com/repos/{repo}/contents/{folder}?ref={revision}',512*1024))
        listing.update({x['path']:x for x in json.loads(p.read_bytes())})
    names=['README.md','LICENSE.txt','train/schema.json']+[f'train/dialogues_{i:03}.json' for i in range(1,128)]
    assert set(names)<=listing.keys()
    print(sum(listing[n]['size'] for n in names),flush=True)
    manifest=[]
    for n in names:
        p=root/n
        x=listing[n]
        def valid(b):
            return len(b)==x['size'] and hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()==x['sha']
        if p.exists():b=p.read_bytes()
        else:
            b=get(f'https://raw.githubusercontent.com/{repo}/{revision}/{n}',x['size'])
            if not valid(b):
                print('rejected',n,len(b),x['size'],flush=True)
                with (root/'rejects.jsonl').open('a') as f:print(json.dumps([n,len(b),hashlib.sha256(b).hexdigest()]),file=f)
                import subprocess
                used+=x['size']
                assert used<=950*2**20 and time.time()<1798387852
                with ledger.open('a') as log:print(json.dumps(dict(reserved=x['size'],attempt='blob',time=time.time())),file=log)
                b=subprocess.check_output([sys.argv[2],'api','-H','Accept: application/vnd.github.raw+json',f"https://api.github.com/repos/{repo}/git/blobs/{x['sha']}"],timeout=90)
        assert valid(b), (n,len(b),x['size'])
        if not p.exists():p.write_bytes(b)
        manifest.append([n,len(b),x['sha'],hashlib.sha256(b).hexdigest()])
        if len(manifest)%20==0:print(len(manifest),used,flush=True)
    (root/'manifest.json').write_text(json.dumps(manifest,indent=1))
if __name__=='__main__':download(Path(sys.argv[1]))
