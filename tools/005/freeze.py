"""Local freeze and answer permutation check. No inference or gold transfer."""
from controls import *
import time,sys,random
def freeze(w):
    t=w/'public/tools/005'
    cfg=read(w/'run/config.json')
    pre=read(w/'evidence/preflight.json')
    cfg.update(preflight=sha((w/'evidence/preflight.json').read_bytes()))
    (w/'run/config.json').write_text(json.dumps(cfg))
    selected=read(w/'evidence/selection.json')
    assert selected['passed'] and selected['single']
    rows=read(w/'run/input.json')
    schema=read(w/'run/schema.json')
    template=read(w/'run/template.json')
    gold=read(w/'answers/gold.json')
    def simulated(samples):
        # References are stripped before building every input and prediction rule.
        stripped=[q for q,_ in samples]
        out=[]
        for q in stripped:
            groups={}
            features=[]
            for j in GROUPS:
                msg,keys,s=prepare(q,schema,j,template)
                langs=languages(keys,s,j)
                paths=[min(ss) for ss in langs]
                objects=[normalized(p,s) for p in paths]
                if j in ('P','Q'):
                    order=sorted(range(len(paths)-1),key=lambda i:paths[i])
                    features.append([winner(order,m) for m in range(1,1<<len(order))])
                groups[j]=dict(objs=objects,lengths=list(map(len,paths)),input=0)
                features.append([msg,[sha(b''.join(sorted(a))) for a in langs]])
            out.append([features,controls(q,schema,groups)])
        return sha(json.dumps([stripped,out],ensure_ascii=False).encode())
    labels=[gold[r['key']]['answer'] for r in rows]
    other=labels.copy()
    random.Random(cfg['seed']).shuffle(other)
    assert other!=labels
    signature=simulated(zip(rows,labels))
    assert signature==simulated(zip(rows,other))
    assert len(pre['prompts'])==len(rows)
    lock={'src/'+n:sha((t/n).read_bytes()) for n in 'watch.py bootstrap.py setup_cpu.py linux312.json weights.py core.py protocol.py backend.py run.py'.split()}
    for n in ('config.json','input.json','schema.json','template.json','clock.json'):
        lock[n]=sha((w/'run'/n).read_bytes())
    atomic(w/'run/lock.json',lock)
    files=[*t.glob('*.py'),t/'linux312.json',*list((w/'run').glob('*.json')),w/'reports/005/TASK.md',
        w/'answers/gold.json',w/'source/manifest.json',w/'evidence/selection.json',w/'evidence/preflight.json']
    hashes={p.relative_to(w).as_posix():sha(p.read_bytes()) for p in files}
    atomic(w/'freeze.json',dict(hashes=hashes,at=time.time(),permuted=signature,seed=cfg['seed'],
          rules='single, digest asc, cap16; G>=ceil(N/20), >=3 domains positive, drop max>0; signed, service-first; exact primary; no 006',
          cpu=2,peak=7.8,download=3,disk=8,clock=read(w/'run/clock.json')))
    print('frozen',len(hashes),len(rows),signature)
if __name__=='__main__':freeze(Path(sys.argv[1]))
