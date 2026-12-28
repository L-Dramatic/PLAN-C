from base12 import *
import subprocess,shutil
from sample009 import digest as visible
def audit():
    def git(*args):return subprocess.check_output(['git',*args])
    commit='5923849bd5304c08bddcfc4ac644fcb3dff11bbd'
    assert git('rev-list','-3','HEAD').decode().split()==[base,commit,'68bce445c02904f9527fa69e7f3d8d54422701a5']
    assert not git('diff','--name-only',commit,base,'--','tools','reports')
    def obj(n):return sha(git('show',commit+':reports/011/'+n))
    manifest=obj('FILES.csv')
    assert manifest=='7f58ba55272e6253ad373b3373295496799db960a3b9310215ea828b6ba37d2c'
    assert obj('lock.json')==digest(P/'freeze.json')=='b1b82f12e180ce252f787219b3562a7cf4ec1bb0651a4d410c0c8e39938b019f'
    assert read(D/'audit.json')==read(RR/'public_audit.json')
    checks=read(RR/'checks.json')
    old=read(P/'freeze.json')
    extra={}
    files=rows(RR/'FILES.csv')
    for x in files:
        path=Path(x['path'])
        raw=path.read_bytes().replace(b'\r\n',b'\n')
        assert sha(raw)==x['sha256'] and len(raw)==int(x['bytes'])
        if path.suffix=='.py':
            if path.name in old['code']:assert old['code'][path.name]==sha(raw)
            else:extra[path.name]=sha(raw)
    assert len(old['code'])==9 and set(extra)=={'verify_public.py','independent.py','release011.py'}
    assert digest(L/'reports/011/TASK.md')==old['task']=='d86334be10b681ec74125a2728179a45193adf88da2e6230b34167191eaebc1e'
    assert old['config']['revision']=='c1899de289a04d12100db370d81485cdf75e47ca'
    assert old['thresholds']==cuts and all(x.hex()==old['prior']['thresholds'][k] for k,x in cuts.items())
    assert old['original']==original and old['variant']==variant
    z=read(P/'sample.json')
    term=read(P/'terminal.json')
    seal=read(P/'seal.json')
    dec=read(P/'decision.json')
    assert checks['seal']==seal and not seal['errors'] and dec['seal']==digest(P/'seal.json')
    assert term['sample']==digest(P/'sample.json') and seal['terminal']==digest(P/'terminal.json')
    assert z['freeze']==digest(P/'freeze.json')==checks['freeze']
    assert seal['forecast']==digest(P/'forward.json')==digest(P/'reverse.json')=='166cf13955aba5f9e81909e7b1b302d0b1ac8603f6ad4dcdd68f95742a97c036'
    assert [digest(P/(way+'.log')) for way in ('forward','reverse')]==seal['logs']
    assert checks['score_at']==dec['at']>seal['at']>term['at']>z['at']>old['at']
    assert digest(tokenizer)==term['tokenizer']==old['config']['files']['tokenizer.json']
    lock=L/'run/lock.json'
    assert digest(lock)==term['run']==checks['run_lock']
    assert read(L/'run/config.json')==old['config']
    for n,h in read(lock).items():
        if n.startswith('src/'):
            name=n.split('/')[-1]
            assert h==old['worker'][name]
            d='011' if name=='run.py' else '007' if name=='boundary.py' else '005'
            assert sha(Path('tools',d,name).read_bytes().replace(b'\r\n',b'\n'))==h
        else:assert digest(L/'run'/n)==h
    ledger=sorted(L.glob('returned-*.json'))[-1]
    assert term['ledger']==digest(ledger)==checks['ledger']==(L/'returned.ok').read_text()
    assert len(read(ledger))==724 and len(term['inputs'])==701
    for n,h in read(ledger).items():assert digest(L/'returned'/n)==h
    assert read(L/'returned/installed.json')=={k:v['sha256'] for k,v in read(Path('tools/005/linux312.json')).items()}
    for name,h in term['inputs'].items():assert digest(L/name)==h
    assert digest(L/'vault/mapping.json')==z['files']['vault/mapping.json']
    assert digest(L/'run/input.json')==z['files']['run/input.json']
    src={x['file']:x['sha256'] for x in rows(RR/'sources.csv')}
    for n in ['dev/schema.json','sgd_x/data/v5/dev/schema.json']:assert digest(L/'source'/n)==src[n]
    schema=read(L/'run/schema.json')
    defs={}
    for version,n in enumerate(['dev/schema.json','sgd_x/data/v5/dev/schema.json']):
        raw=read(L/'source'/n)
        if not version:first=raw
        for t,fields in original.items():
            if version and t not in variant:continue
            s,m,*keys=variant[t] if version else [t,*fields]
            i,=[i for i,x in enumerate(first) if x['service_name']==t]
            v=raw[i]
            ix,=[j for j,x in enumerate(first[i]['intents']) if x['name']==fields[0]]
            choice=v['intents'][ix]
            assert v['service_name']==s and choice['name']==schema[s]['method']==m
            assert list(schema[s]['fields'])==keys
            for role,k,init in zip('AB',keys,fields[1:]):
                q,=[j for j,x in enumerate(first[i]['slots']) if x['name']==init]
                slot=v['slots'][q]
                assert slot['name']==k and slot['possible_values']==schema[s]['fields'][k]['enum']==schema[t]['fields'][init]['enum']
                assert slot['description']==schema[s]['fields'][k]['description']
                default=choice['optional_slots'][k]
                assert defs.setdefault(t,{}).setdefault(role,default)==default
    assert defs[F]==dict(A='0',B='Economy') and defs[H]['B']=='dontcare'
    mapping=read(L/'vault/mapping.json')
    keys={}
    for k,u in mapping.items():
        assert set(u)=={'service','turns','key'}
        assert k==visible([u['service'],original[u['service']][0],u['turns']])
        keys[u['key']]=k
    assert len(keys)==len(mapping)==191 and Counter(u['service'] for u in mapping.values())==sizes
    inv={v[0]:t for t,v in variant.items()}
    for q in read(L/'run/input.json'):
        u=mapping[keys[q['key']]]
        assert set(q)=={'service','turns','key','mode'} and q['turns']==u['turns'] and inv.get(q['service'],q['service'])==u['service']
    for way in ('forward','reverse'):
        y=read(P/(way+'.json'))
        assert not y['errors'] and y['units'].keys()==keys.keys()
        for u in y['units'].values():
            assert set(u)=={'service','paths'}
            for path in u['paths'].values():
                assert not set(path)-set('p g pos near cost pred signature'.split()) and 'O' not in path['pred']
    return dict(manifest=manifest,old_files=len(files),old_code=old['code'],later=extra,forecast=seal['forecast'],old_task=old['task'],
        old_lock=z['freeze'],ledger=term['ledger'],run=term['run'],tokenizer=term['tokenizer'],revision=old['config']['revision'],
        config=checks['runtime_config'],template=old['template'],cost=read(RR/'resources.json')['costs']),keys,defs

def stage():
    info,keys,defs=audit()
    put(D/'defaults.json',defs)
    put(S/'keys',keys)
    for way in ['forward','reverse']:shutil.copyfile(P/(way+'.json'),S/way)
    for k in read(P/'terminal.json')['inputs']:
        shutil.copyfile(L/k,S/Path(k).stem)
    shutil.copyfile(tokenizer,S/'vocab')
    put(D/'audit12.json',info)
    print(info['old_files'],len(keys),len(list(S.iterdir())))
def freeze():
    info=read(D/'audit12.json')
    files={p.name:digest(p) for p in S.iterdir()}
    assert len(files)==705
    assert files['forward']==files['reverse']==info['forecast']
    term=read(P/'terminal.json')
    for n,h in term['inputs'].items():assert files[Path(n).stem]==h
    assert files['vocab']==info['tokenizer']
    assert digest(W/'reports/012/TASK.md')=='2979cde8f23a02b408e5b3f4dfeb1b2a87aacfa7dce1f77a3fa0fed244288cc3'
    put(D/'allow.json',files)
    put(D/'freeze.json',dict(at=now(),task=digest(W/'reports/012/TASK.md'),base=base,code=code(),previous=info,
        allow=digest(D/'allow.json'),defaults=digest(D/'defaults.json'),clock=read(D/'clock.json'),cores=2,disk_MiB=512,
        python=sys.version.split()[0],new_forward=0,seed=12,reps=10000,sizes=sizes,cut_hex={k:v.hex() for k,v in cuts.items()},
        folds='per service k ascending parity opposite fold all signed scores, fsum',methods=['S','F','R','M','LN','LV','ZL'],
        gates='F-S and F-C >=5, each service and pooled nonempty nondecrease, no new correct deletions vs C; same-value rank support 5/5'))
def seal():
    z=gate()
    assert digest(D/'forward.json')==digest(D/'reverse.json')
    files=read(D/'allow.json')
    counts=[]
    for way,other in [('forward','reverse'),('reverse','forward')]:
        logs=Counter((D/(way+'.log')).read_text().splitlines())
        assert logs.keys()=={n+' '+h for n,h in files.items() if n!=other}
        for cat in ('q','meta','units','vocab','keys'):
            def group(n):
                if n.startswith('q'):return 'q'
                if n==way:return 'units'
                return n if n in ('vocab','keys') else 'meta'
            part={n:h for n,h in files.items() if n!=other and group(n)==cat}
            counts.append(dict(direction=way,category=cat,n=len(part),opens=sum(logs[n+' '+v] for n,v in part.items()),sha256=sha(json.dumps(part,sort_keys=True).encode())))
    table('access',counts)
    put(D/'seal.json',dict(at=now(),freeze=digest(D/'freeze.json'),forecast=digest(D/'forward.json'),access=digest(R/'access.csv')))
if __name__=='__main__':
    assert __debug__
    globals()[sys.argv[1]]()
