from fixed import *
import subprocess
REV='e852981ae34990f4358979625854259302feaa78'
repo='google-research-datasets/dstc8-schema-guided-dialogue'
def get(part,limit):
    gh=Path('local/private/r1/bin/gh.exe').resolve()
    ledger=D/'network.jsonl'
    for trial in range(3):
        used=sum(json.loads(x)['reserve'] for x in ledger.read_text().splitlines()) if ledger.exists() else 0
        assert used+limit<180*2**20 and time.time()<read(D/'clock.json')['stop']
        with ledger.open('a') as f:print(json.dumps(dict(at=now(),reserve=limit)),file=f)
        p=subprocess.run([gh,'api','-H','Accept: application/vnd.github.raw+json','repos/'+repo+'/'+part],capture_output=True,timeout=90)
        if p.returncode==0:
            assert len(p.stdout)<=limit
            return p.stdout
        time.sleep(2**trial)
    raise RuntimeError('upstream unavailable')
def download(mode):
    assert __debug__
    if mode=='schema':
        items=[]
        for folder,blob in [('dev','17c2be3f31433521f2c3d14ac0db7f0608a79b28'),('sgd_x/data/v5/dev','959cc497875d4bcbd0adbbc9429b07e14c0f2945')]:
            listing={x['name']:x for x in json.loads(get('contents/'+folder+'?ref='+REV,1024*1024))}
            assert listing['schema.json']['sha']==blob
            for name in ['schema.json']+([f'dialogues_{i:03}.json' for i in range(1,21)] if folder=='dev' else []):
                x=listing[name]
                items.append([x['path'],x['size'],x['sha']])
        put(Q/'listing.json',items)
    else:
        assert mode=='dev' and digest(Q/'listing.json')==read(D/'freeze.json')['listing']
    manifest=[]
    for n,size,blob in read(Q/'listing.json'):
        if mode=='schema' and not n.endswith('schema.json'):continue
        path=Q/n
        path.parent.mkdir(parents=True,exist_ok=True)
        b=path.read_bytes() if path.exists() else get('git/blobs/'+blob,size)
        assert len(b)==size and hashlib.sha1(b'blob %d\0'%size+b).hexdigest()==blob
        if not path.exists():path.write_bytes(b)
        manifest.append(dict(file=n,bytes=size,blob=blob,sha256=sha(b)))
    print(len(manifest),sum(x[1] for x in read(Q/'listing.json')))
    if mode=='dev':table('sources',manifest)
if __name__=='__main__':download(sys.argv[1])
