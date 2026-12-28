from base13 import *
import subprocess
def schemas():
    oldlock=read(P/'freeze.json')
    paths=['dev/schema.json','sgd_x/data/v5/dev/schema.json']
    sums={x['file']:x['sha256'] for x in rows(Path('reports/011/sources.csv'))}
    for n in paths:assert digest(L/'source'/n)==sums[n]
    schema=read(L/'run/schema.json')
    assert digest(L/'run/schema.json')==oldlock['schema']
    defs=read(O/'defaults.json')
    result={}
    raw=[read(L/'source'/n) for n in paths]
    for t in prior:
        fields={}
        for i,(s,m,*js) in enumerate([[t,*oldlock['original'][t]],oldlock['variant'][t]]):
            q,=[q for q in raw[i] if q['service_name']==s]
            intent,=[z for z in q['intents'] if z['name']==m]
            assert list(schema[s]['fields'])==js and schema[s]['method']==m
            for j,k in zip('AB',js):
                v,=[x for x in q['slots'] if x['name']==k]
                assert v['is_categorical'] and v['possible_values']==schema[s]['fields'][k]['enum']
                d=intent['optional_slots'][k]
                assert d==defs[t][j]
                spec=field(v['possible_values'],d)
                assert fields.setdefault(j,spec)==spec
        result[t]=fields
    assert [result[flight][j]['d'] for j in 'AB']==['0','Economy']
    return result
def inputs():
    inv=K/'private/inventory.json'
    assert digest(inv)==read(Path('reports/010/lock.json'))['inventory']
    hist=read(inv)
    assert digest(A/'freeze.json')==read(Path('reports/005/lock.json'))['freeze_sha256']
    oldschemas=read(A/'run/schema.json')
    assert digest(A/'run/schema.json')==read(A/'freeze.json')['hashes']['run/schema.json']
    seen=[set(),set(),set()]
    locations={}
    for n,w,p,g in [('005',A,'run/input.json','answers/gold.json'),('007',C,'run/input.json','private/gold.json'),('009',J,'private/input.json','private/gold.json')]:
        lock=read(w/'private/sample.json') if n!='005' else read(w/'freeze.json')['hashes']
        for path in [p,g]:assert digest(w/path)==lock[path]
        index=read(w/g)
        data=read(w/p)
        assert {x['key'] for x in data}==hist[n].keys()==index.keys()
        for x in data:
            k=x['key']
            s,h=hist[n][k]
            vals=hashes(s,oldschemas[s]['method'],x['turns'])
            assert s==x['service'] and (k,h)==vals[:2]
            for a,b in zip(seen,vals):a.add(b)
            position=tuple(index[k]['source'][:2])
            assert position not in locations
            locations[position]=k
    assert len(seen[0])==len(locations)==476
    mapping=read(L/'vault/mapping.json')
    assert len(mapping)==191
    layout=read(P/'freeze.json')['original']
    for k,x in mapping.items():
        s=x['service']
        vals=hashes(s,layout[s][0],x['turns'])
        assert vals[0]==k
        for a,b in zip(seen,vals):a.add(b)
    assert len(seen[0])==667
    temp={x['key']:x for x in mapping.values()}
    for q in read(L/'run/input.json'):assert q['turns']==temp[q['key']]['turns']
    return seen,locations
def source():
    p=src/'manifest.json'
    lock=read(Path('reports/005/lock.json'))
    assert digest(p)==lock['manifest_sha256']=='3aee1ff595e8fd87ba5dd0d0575dc2fa53c75421312937df902122af1e82556a'
    assert lock['source']=='e852981ae34990f4358979625854259302feaa78'
    files=read(p)
    assert len(files)==130 and {x[0] for x in files}=={'README.md','LICENSE.txt','train/schema.json',*[f'train/dialogues_{i:03}.json' for i in range(1,128)]}
    for n,size,blob,h in files:
        data=(src/n).read_bytes()
        assert len(data)==size and sha(data)==h and hashlib.sha1(b'blob '+str(size).encode()+b'\0'+data).hexdigest()==blob
    return dict(source=lock['source'],manifest=digest(p),files=len(files),bytes=sum(x[1] for x in files))
def audit():
    def git(*a):return subprocess.check_output(['git',*a])
    assert git('rev-list','-3','HEAD').decode().split()==[base,old,'6e824b88d35c50474a6f47c3a1778c8fde164d20']
    assert not git('diff','--name-only',old,base,'--','tools','reports')
    assert not git('status','--porcelain')
    folder=Path('reports/012')
    def get(name):return sha(git('show',old+':reports/012/'+name))
    assert get('FILES.csv')=='50fe78b70b40f2f001abae891d4332d9d8d1ef6488e59b59c0849d1f45f1f500'
    assert get('lock.json')==digest(O/'freeze.json')=='1789cd87e086e3d39f9f45ccbd4d3009b34dbc42ff63ebe062524407da5ec22b'
    lock=read(O/'freeze.json')
    assert lock['task']==digest(N/'reports/012/TASK.md')=='2979cde8f23a02b408e5b3f4dfeb1b2a87aacfa7dce1f77a3fa0fed244288cc3'
    manifest=rows(folder/'FILES.csv')
    extra=[]
    for x in manifest:
        p=Path(x['path'])
        raw=git('show',old+':'+x['path'])
        assert sha(raw)==x['sha256'] and len(raw)==int(x['bytes']) and p.read_bytes().replace(b'\r\n',b'\n')==raw
        if p.suffix=='.py':
            if p.name in lock['code']:assert lock['code'][p.name]==sha(raw)
            else:extra.append(p.name)
    assert len(manifest)==49 and len(lock['code'])==7 and sorted(extra)==['independent.py','release12.py','verify_public.py']
    assert digest(D/'audit.json')==get('public_audit.json')
    dec=read(O/'decision.json')
    seal=read(O/'seal.json')
    chk=read(folder/'checks.json')
    assert all(dec[k]==chk[k] for k in dec)
    assert seal==chk['blind'] and digest(O/'seal.json')==dec['seal'] and digest(O/'tables.json')==dec['tables']
    assert digest(O/'defaults.json')==lock['defaults'] and seal['freeze']==get('lock.json')
    assert seal['forecast']==digest(O/'forward.json')==digest(O/'reverse.json')=='69643d5d39807c659e47ab2793ce1b05fc5237b8d93b614a82d9ed5e7add7e2f'
    assert digest(P/'freeze.json')==lock['previous']['old_lock']==read(P/'sample.json')['freeze']
    assert digest(P/'sample.json')==read(P/'terminal.json')['sample'] and digest(P/'terminal.json')==read(P/'seal.json')['terminal']
    assert digest(P/'seal.json')==read(P/'decision.json')['seal']
    assert read(P/'seal.json')==read(Path('reports/011/checks.json'))['seal']
    for n,h in read(P/'sample.json')['files'].items():assert digest(L/n)==h
    seen,locations=inputs()
    schemas()
    info=dict(**source(),base=base,prior=old,previous_files=get('FILES.csv'),previous_lock=get('lock.json'),forecast=seal['forecast'],
        old_keys=len(locations),dev=191,identities=[len(x) for x in seen],programs=[len(lock['code']),len(extra)],old_checks=digest(D/'audit.json'))
    return info
def freeze():
    info=audit()
    task=digest(W/'reports/013/TASK.md')
    assert task=='5716a1da218db4e70cafdab814494d22ce9ae4fc0213c7fbc81e34ef8fc3f11e'
    start=1798466755
    assert time.time()<start+9300
    put(D/'freeze.json',dict(at=now(),task=task,source=info,start=start,stop=start+9300,end=start+10800,cores=2,disk_MiB=512,
      python=sys.version.split()[0],scripts=scripts(),projection=sha(Path('tools/009/sample009.py').read_bytes().replace(b'\r\n',b'\n')),
      selection='single service, first unique call, previous active user, exclude prior location and 3 hashes, first normalized prefix in file order',
      split='sha256(PLAN-C-013|text_hex) mod 5, remainder 0 reserved before projection',
      lexical='opaque key, USER and enums only, U unique, L latest end then longest, ties abstain',
      labels=['strict','concrete','flight_A','flight_B'],prior=arms,pairs=pairs+plain_pairs,scope=ranges,
      order='compact UTF8 JSON z then folded prefix digest, each scope independent, template first eligible dialogue',
      gates=dict(nonbool=30,domains=3,per_domain=5,text=10,template=15),forward=0))
    print(info)
def seal():
    gate()
    h=digest(D/'forward.json')
    assert h==digest(D/'reverse.json')
    control=read(D/'selection.json')
    assert control['freeze']==digest(D/'freeze.json')
    for p in control['hashes']:assert digest(W/p)==control['hashes'][p]
    for n in ('forward','reverse'):assert (D/(n+'.log')).read_text().splitlines()==['permitted']
    put(D/'seal.json',dict(at=now(),forecast=h,controller=digest(D/'selection.json'),logs=[digest(D/(n+'.log')) for n in ('forward','reverse')]))
if __name__=='__main__':
    assert __debug__
    globals()[sys.argv[1]]()
