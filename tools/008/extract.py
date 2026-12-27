"""Read only one split per process. No gold or source mappings."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from recover import *

def shift(units,tau):
    folds=fold_ids(units)
    offsets={}
    for f in [0,1]:
        train=[u for i,u in sorted(units.items()) if folds[i]!=f]
        assert len(train)==112
        for s in ['m','s']:
            cells=defaultdict(list)
            for u in train:
                for k in u['fields']:
                    z=u['score']['I'][k][s]-u['score']['X'][k][s]
                    cells['global'].append(z)
                    cells[u['t']+'/'+k].append(z)
            assert len(cells)==15 and all(len(v)==(224 if k=='global' else 16) for k,v in cells.items())
            offsets[str(f)+s]={k:median(v) for k,v in cells.items()}
    for i,u in units.items():
        u['fold']=folds[i]
        u['flags']={}
        for s in ['m','s']:
            d=offsets[str(folds[i])+s]
            u['flags'][s]={}
            for k in u['fields']:
                y=u['score']['X'][k][s]
                u['flags'][s][k]=dict(orig=u['score']['I'][k][s]>tau,raw=y>tau,
                    global_shift=y+d['global']>tau,field_shift=y+d[u['t']+'/'+k]>tau)
    return offsets

def main(root,tok,d,old,reverse,output):
    spec=read(d/'inputs.json')
    files=spec['old' if old else 'analysis']
    allow={root/k for k in files}|{tok}
    if not old:
        allow|={d/'calibration.json',d/'calibration_seal.json'}
    seen=guard(allow)
    for n,h in files.items():assert digest(root/n)==h
    assert digest(tok)==spec['tokenizer']
    tau=spec['tau']
    if not old:
        assert digest(d/'calibration.json')==read(d/'calibration_seal.json')['fit']
        fit=read(d/'calibration.json')
        assert fit['tau']==tau
    v=vocabulary(tok)
    rev=index(v)
    src=root/'run'
    rows=read(src/'input.json')
    layout=read(src/'schema.json')
    template=read(src/'template.json')
    lock=digest(src/'lock.json')
    ref=read(root/('predictions.json' if old else 'private/units.json'))
    pre=read(root/('evidence/preflight.json' if old else 'returned/pre1.json'))['prompts']
    assert sorted(ref)==[q['key'] for q in rows] and len(rows)==(112 if old else 224)
    assert sorted(Counter(q['service'] for q in rows).values())==[16 if old else 32]*7
    result={}
    first={}
    for i,q in enumerate(rows):first.setdefault(q['service'],i)
    for i in (reversed(range(len(rows))) if reverse else range(len(rows))):
        q=rows[i]
        t=q['service']
        assert q['turns'][-1][0]=='USER' and set(q)=={'key','turns','service'}
        key=sha(json.dumps([t,layout[t]['method'],q['turns']],ensure_ascii=False,separators=(',',':')).encode())
        assert key==q['key']
        rec=read(root/'returned'/f'q{i:03}.json')
        assert rec['first']==(first[t]==i) and rec['prompt']==pre[i] and rec['lock']==lock
        u=unit(q,rec,layout,template,ref[key],v,rev,tau,old)
        if not old:
            u['out']=policies(u,fit)
            for a,b in [('N','N-BA'),('I.g','g'),('L4.I','L4.I'),('L4.N','L4.N-BA')]:
                assert u['out'][a]==ref[key]['pred'][b]
        result[key]=u
    offsets={} if old else shift(result,tau)
    assert seen==allow
    output.write(json.dumps(dict(units=result,offsets=offsets,opened=len(seen)),sort_keys=True,allow_nan=False).encode())
    print('checked',len(result),len(seen))

if __name__=='__main__':
    assert __debug__
    root,tok,d,out=[Path(k).resolve() for k in sys.argv[1:5]]
    assert tok.name=='tokenizer.json' and out.parent==d
    with out.open('xb') as h:main(root,tok,d,sys.argv[5]=='old',sys.argv[6]=='reverse',h)
