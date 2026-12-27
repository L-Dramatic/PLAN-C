"""Local evidence gate. Historical task contents and row identifiers stay private."""
import sys,os,time,itertools,random
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path[:0]=[str(base)]+[str(base.parent/n) for n in ['009','008','007','006','005']]
from paths import *
from protocol import GROUPS
from evaluate import errors,groups,rates,compare
from replay import rebuild
from sample009 import digest as visible
from datetime import datetime,timezone,timedelta
W=Path(os.environ.get('PC010','.')).resolve()
R=W/'public/reports/010'
D=W/'private'
S=W/'sandbox'
def prior(n):return W.parent/('PlanC-'+n+'-1506269539')
A,B,C,H,J=map(prior,['005','006','007','008','009'])
tok=Path('local/private/round002/model/tokenizer.json').resolve()
TAU=float.fromhex('0x1.a58ee80000000p+2')
ORD=['AB','BA']
def now():return datetime.now(timezone(timedelta(hours=8))).isoformat()
def hist(n,name):return read(Path('reports',n,name+'.json'))
def check(f,files):
    for n,h in files.items():assert digest(f/n)==h,n
def codes():
    return {p.name:digest(p) for p in base.glob('*.py')}
def sealcheck():
    z=read(D/'freeze.json')
    assert z['code']==codes() and time.time()<z['clock']['stop']
    return z

def inventories():
    assert digest(A/'freeze.json')==hist('005','lock')['freeze_sha256']
    check(A,read(A/'freeze.json')['hashes'])
    b=read(B/'private/sealed.json')
    assert b['freeze']==digest(B/'private/freeze.json')==hist('006','lock')['private_lock_sha256']
    assert b['sha256']==digest(B/'private/units.json')==digest(B/'private/reversed.json')
    for f,n,key in [(C,'007','private_seal'),(H,'008','pre_score_seal'),(J,'009','seal')]:
        p=f/'private/seal.json'
        assert digest(p)==hist(n,'checks')[key]
        files=read(p)['files']
        assert all('gold' not in x for x in files)
        check(f,files)
    assert digest(H/'private/inputs.json')==hist('008','lock')['inputs']
    old=read(H/'private/inputs.json')
    check(A,old['old'])
    check(C,old['analysis'])
    assert digest(H/'private/analysis.json')==digest(H/'private/analysis_reverse.json')
    assert digest(J/'private/forward.json')==digest(J/'private/reverse.json')
    assert digest(J/'private/old_detail.json')==read(J/'private/fit_lock.json')['private']
    assert digest(J/'private/fitted.json')==read(J/'private/fit_lock.json')['digest']
    check(J,read(J/'private/input_lock.json'))
    ref=hist('005','lock')
    assert ref['manifest_sha256']==digest(A/'source/manifest.json')==hist('007','lock')['source_manifest']==hist('009','lock')['manifest']
    assert all(hist(n,'lock')['source']==ref['source'] for n in ['007','008','009'])
    layout=read(A/'run/schema.json')
    inventory={}
    inputs={}
    audit={}
    for f,n,count,each in [(A,'005',123,16),(J,'009',156,20),(C,'007',235,32)]:
        ledger=sorted(f.glob('returned-*.json'))[-1]
        assert digest(ledger)==(f/'returned.ok').read_text().strip()
        if f==J:assert digest(ledger)==hist(n,'resources')['return_ledger']
        assert len(read(ledger))==count
        check(f/'returned',read(ledger))
        cfg=read(f/'run/config.json')
        assert cfg['revision']==ref['revision']==hist('008','lock')['revision']
        assert cfg['template']==ref['template'] and digest(f/'run/template.json')==hist('008','lock')['template']
        assert cfg['files']['tokenizer.json']==hist('008','lock')['tokenizer']==digest(tok)
        schema=read(f/'run/schema.json')
        assert all(layout[t]==s and list(s['fields'])==list(layout[t]['fields']) for t,s in schema.items())
        rows=read(f/('private/input.json' if f==J else 'run/input.json'))
        by={}
        for q in rows:
            k,t=q['key'],q['service']
            method=layout[t]['method']
            assert k==visible([t,method,q['turns']]) and k not in by
            by[k]=[t,visible([t,method,[[s,' '.join(x.casefold().split())] for s,x in q['turns']]])]
        assert len(by)==7*each and set(Counter(x[0] for x in by.values()).values())=={each}
        inventory[n]=by
        audit[n]=dict(ledger=digest(ledger),files=count,run=digest(f/'run/lock.json'),n=len(by),
            labels=read(f/'private/sample.json')['private/gold.json'] if f!=A else read(A/'freeze.json')['hashes']['answers/gold.json'])
        if f==A:continue
        files={'input':f/('private/input.json' if f==J else 'run/input.json')}
        if f==J:
            files.update({x:f/('run/'+x+'.json') for x in ['schema','template','lock']})
            files.update(temp=f/'run/input.json',pre=f/'returned/pre1.json',original=f/'private/forward.json',vocab=tok,previous=f/'private/fitted.json')
            files.update({f'q{i:03}':f/'returned'/f'q{i:03}.json' for i in range(140)})
        else:files.update(original=H/'private/analysis.json')
        inputs[n]=files
    return inventory,inputs,audit

def freeze():
    inv,files,audit=inventories()
    put(D/'inventory.json',inv)
    put(D/'freeze.json',dict(at=now(),clock=read(D/'clock.json'),task=digest(W/'reports/010/TASK.md'),
        previous=read(D/'prior.json'),source=audit,inventory=digest(D/'inventory.json'),code=codes(),
        inputs={n:{a:digest(p) for a,p in z.items()} for n,z in files.items()},seed=10,reps=10000,
        folds='service sorted key parity, opposite mean',tau=TAU,cpu=2,MiB=512,forward=0,
        decisions='F AB net>=6 NE>=0; 007 BA F total and NE>=g; positive H and Hobj,3 domains,LOO; center BA >=2 both NE>=0 AB>=0',
        python=sys.version.split()[0],formula='J/F choose005; strict; H=sum((T-p)d); Hobj=sum((T-p)wd); signed half correction and midpoint'))
def stage():
    z=sealcheck()
    inv,files,audit=inventories()
    assert inv==read(D/'inventory.json') and audit==z['source']
    for n,paths in files.items():
        root=S/n
        root.mkdir()
        paths['cuts']=D/'cuts.json'
        want=dict(z['inputs'][n],cuts=read(D/'old_seal.json')['cuts'])
        for name,p in paths.items():
            assert digest(p)==want[name]
            (root/name).write_bytes(p.read_bytes())
        put(D/(n+'-allowed.json'),want)

if __name__=='__main__':
    assert __debug__
    {'audit':inventories,'freeze':freeze,'stage':stage}[sys.argv[1]]()
