from fixed import *
from select011 import checkfreeze
from metrics import scores,build
import shutil,subprocess
frozen='fixed historical source select011 run blind011 metrics pipeline test_rules'.split()
shared='watch.py bootstrap.py setup_cpu.py linux312.json weights.py core.py protocol.py backend.py'.split()
def freeze():
    assert digest(W/'reports/011/TASK.md')=='d86334be10b681ec74125a2728179a45193adf88da2e6230b34167191eaebc1e'
    assert read(D/'passed.json')['historical']==digest(R/'historical.csv')
    cfg=read(J/'run/config.json')
    clock=read(D/'clock.json')
    assert cfg['seed']==20261227 and clock['end']-clock['start']==21600 and clock['end']-clock['stop']==1800
    cfg.update(stop=clock['stop'],prior_bytes=180*2**20)
    assert sum(x['cap'] for x in read(A/'public/tools/005/linux312.json').values())+1825227+sum((M/n).stat().st_size for n in cfg['files'])+cfg['prior_bytes']+128*2**20<3*2**30
    put(Z/'config.json',cfg)
    put(Z/'clock.json',dict(start=clock['start'],stop_scoring=clock['stop'],end=clock['end']))
    shutil.copyfile(J/'run/template.json',Z/'template.json')
    files={n:digest(A/'public/tools/005'/n) for n in shared}
    files['boundary.py']=digest(C/'public/tools/007/boundary.py')
    for n,v in files.items():
        assert sha(Path('tools','007' if n=='boundary.py' else '005',n).read_bytes().replace(b'\r\n',b'\n'))==v
    code={n+'.py':digest(here/(n+'.py')) for n in frozen}
    for name in code:compile((here/name).read_bytes(),name,'exec')
    files['run.py']=code['run.py']
    for n in ('dev/schema.json','sgd_x/data/v5/dev/schema.json'):
        assert hashlib.sha1(b'blob %d\0'%(Q/n).stat().st_size+(Q/n).read_bytes()).hexdigest()==next(x[2] for x in read(Q/'listing.json') if x[0]==n)
    put(D/'freeze.json',dict(at=now(),task=digest(W/'reports/011/TASK.md'),base='68bce445c02904f9527fa69e7f3d8d54422701a5',
        clock=clock,config=cfg,schema=digest(Z/'schema.json'),template=digest(Z/'template.json'),
        original=original,variant=variant,prior=read(D/'prior.json'),upper=bounds,listing=digest(Q/'listing.json'),
        historical=read(D/'passed.json'),history_seal=read(D/'history_seal.json'),code=code,worker=files,
        modes=['BA','IA_IB','v5_BA','AB','references'],thresholds=cuts,replicates=10000,seed=11,
        rules='C vs G BA; service n>=15, B>=3 absent>=5 R>=3, sum R>=10; gain>=max(3,ceil(.04N)), both positive, nonempty not lower, L=0; secondary gates in metrics.py',
        limits=dict(cores=2,peak=7.8,paths=713,cold=60,download=3,disk=8,extra_paid=0)))
def runlock():
    checkfreeze()
    z=read(D/'freeze.json')
    for n,h in read(D/'sample.json')['files'].items():assert digest(W/n)==h
    assert all(read(V/'stats.json')[t]['method']==bounds[t] for t in original)
    assert read(Z/'config.json')==z['config']
    files={'src/'+k:v for k,v in z['worker'].items()}
    for n in ['input','clock','config','schema','template']:files[n+'.json']=digest(Z/(n+'.json'))
    put(Z/'lock.json',files)
    print(len(files),digest(Z/'lock.json'))
def terminal():
    checkfreeze()
    sample=read(D/'sample.json')
    assert digest(D/'freeze.json')==sample['freeze']
    ledger=sorted(W.glob('returned-*.json'))[-1]
    assert digest(ledger)==(W/'returned.ok').read_text()
    files=read(ledger)
    paths={k:files[k] for k in files if k.startswith('q')}
    for n,h in files.items():assert digest(W/'returned'/n)==h
    z=read(D/'freeze.json')
    inputs={'returned/'+k:h for k,h in paths.items()}
    for key in ['input.json','schema.json','template.json']:
        assert read(Z/'lock.json')[key]==digest(Z/key)
        inputs['run/'+key]=digest(Z/key)
    put(D/'terminal.json',dict(at=now(),inputs=inputs,ledger=digest(ledger),run=digest(Z/'lock.json'),
        sample=digest(D/'sample.json'),expected=sample['paths'],returned=len(paths),tokenizer=z['config']['files']['tokenizer.json']))
def seal():
    checkfreeze()
    assert digest(D/'forward.json')==digest(D/'reverse.json')
    z=read(D/'terminal.json')
    for mode in ['forward','reverse']:
        log=(D/(mode+'.log')).read_text().splitlines()
        assert set(log)=={n+' '+h for n,h in z['inputs'].items()}|{'vocabulary '+z['tokenizer']}
    put(D/'seal.json',dict(at=now(),terminal=digest(D/'terminal.json'),forecast=digest(D/'forward.json'),
        errors=len(read(D/'forward.json')['errors']),logs=[digest(D/(n+'.log')) for n in ('forward','reverse')]))
def score():
    checkfreeze()
    lock=read(D/'seal.json')
    assert lock['terminal']==digest(D/'terminal.json') and lock['forecast']==digest(D/'forward.json')
    assert digest(D/'sample.json')==read(D/'terminal.json')['sample']
    for n,h in read(D/'sample.json')['files'].items():assert digest(W/n)==h
    raw=read(D/'forward.json')['units']
    selected=read(V/'mapping.json')
    gold=read(V/'gold.json')
    assert selected.keys()==gold.keys()
    data={t:[] for t in original}
    for k in sorted(selected):
        row=selected[k]
        t=row['service']
        u=raw.get(row['key'],dict(service=t,paths={}))
        assert u['service']==t
        keys=original[t][1:]
        u['y']={c:gold[k]['answer'][v] for c,v in zip('AB',keys) if v in gold[k]['answer']}
        for key in ['explicit','added']:u[key]=[c for c,v in zip('AB',keys) if v in gold[k][key]]
        build(u)
        data[t].append(u)
    data['main']=sum([data[t] for t in primary],[]) if all(data[t] for t in primary) else []
    out=defaultdict(list)
    result=scores(data,out)
    stats=read(V/'stats.json')
    fields='contains single first unique_call method user active consistent prior old fold_old text_old repeat exact fold text selected'.split()
    for t in original:out['funnel'].append(dict(service=t,**{k:stats[t].get(k,0) for k in fields}))
    put(D/'tables.json',out)
    put(D/'decision.json',dict(at=now(),gates=result,seal=digest(D/'seal.json'),tables=digest(D/'tables.json')))
    print(result)
if __name__=='__main__':
    assert __debug__
    globals()[sys.argv[1]]()
