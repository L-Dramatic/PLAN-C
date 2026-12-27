"""Join sealed predictions with 009 labels exactly once."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mechanism import *
def verify(files,w):
    assert all(digest(w/n)==x for n,x in files.items())
def check_label_free(units,fit,labels):
    for (i,u),_ in zip(units.items(),labels,strict=True):
        out=policy(u,fit)
        assert out==u['out']
        repaired={n:repair(u,n,fit['g']) for n in ['AB','BA']} if u['mechanism'] else {}
        yield sha(json.dumps([i,out,repaired,{k:u[k] for k in ['I','BA','AB','BA_alt','AB_alt']}],sort_keys=True).encode())

def main(w):
    d=w/'private'
    r=w/'public/reports/009'
    seal=read(d/'seal.json')
    verify(seal['files'],w)
    assert digest(d/'forward.json')==digest(d/'reverse.json')
    units=read(d/'forward.json')
    assert len(units)==140
    fit=read(d/'fitted.json')
    sample=read(d/'sample.json')
    verify(sample,w)
    gold=read(d/'gold.json')
    assert units.keys()==gold.keys()
    labels=[gold[k]['answer'] for k in units]
    random.Random(9).shuffle(labels)
    assert labels!=[gold[k]['answer'] for k in units]
    assert list(check_label_free(units,fit,labels))==list(check_label_free(read(d/'reverse.json'),fit,[gold[k]['answer'] for k in units]))
    rows=[dict(u,id=k,gold=gold[k]['answer']) for k,u in units.items()]
    enabled=all(u['mechanism'] for u in rows)
    out=defaultdict(list)
    summarize(rows,out)
    analyze(rows,out,fit,enabled)
    resample(rows,out,enabled)
    for n,ls in out.items():table(r,n,ls)
    put(r/'checks.json',dict(ordered=True,shuffle=9,dialogues=len(units),identifiable=sum(u['mechanism'] for u in rows),
        seal=digest(d/'seal.json'),at=seal['at'],fit_at=read(d/'fit_lock.json')['at'],
        sample_at=read(d/'sample_time.json')['at'],score_at=time.time(),new_overlap=[0,0,0],
        historical=read(d/'historical.log'),old=read(d/'fit_lock.json')['checks'],mechanism=enabled))
if __name__=='__main__':
    assert __debug__
    main(Path(sys.argv[1]))
