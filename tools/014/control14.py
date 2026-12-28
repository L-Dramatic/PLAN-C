"""Control plane only. No access to any original dialogue file or held dialogue."""
from shared14 import *
from predict14 import aliases,split,rule
import subprocess,secrets
def audit():
    def git(*args):return subprocess.check_output(['git',*args])
    assert git('rev-list','-3','HEAD').decode().split()==[base,prev,'74fba64f545269769439e917e2fb5612c0f2f566']
    assert not git('status','--porcelain') and not git('diff','--name-only',prev,base,'--','tools','reports')
    def g(n):return sha(git('show',prev+':reports/013/'+n))
    assert g('FILES.csv')=='058ad7d42e37d4d95a77ec7be02f915dee2cc8661b215084f4d9b313e3efa631'
    assert g('lock.json')==digest(P/'freeze.json')=='2e5770017222f87c57b2a65556845504a747ad84cc21ad9d227cc657e7f441b7'
    assert g('checks.json')=='c093df4366518ea54205d6934834fb084577791782631c408f21f054a2e6472c'
    z=read(P/'freeze.json')
    assert digest(Y/'reports/013/TASK.md')==z['task']=='5716a1da218db4e70cafdab814494d22ce9ae4fc0213c7fbc81e34ef8fc3f11e'
    files=rows(old/'FILES.csv')
    scripts={}
    for x in files:
        p=Path(x['path'])
        raw=git('show',prev+':'+x['path'])
        assert p.read_bytes().replace(b'\r\n',b'\n')==raw and sha(raw)==x['sha256'] and len(raw)==int(x['bytes'])
        if p.suffix=='.py':scripts[p.name]=sha(raw)
    assert len(files)==43 and len(z['scripts'])==10
    assert scripts==dict(z['scripts'],**{'package13.py':scripts['package13.py']})
    assert digest(D/'audit.json')==g('public_audit.json')
    checks=read(old/'checks.json')
    sel,seal,dec=[read(P/(n+'.json')) for n in ['selection','seal','decision']]
    assert sel['freeze']==checks['freeze']==digest(P/'freeze.json')
    assert seal==checks['receipt'] and seal['controller']==digest(P/'selection.json')
    assert checks['decision']==dec and dec['sealed']==digest(P/'seal.json')
    assert seal['forecast']==digest(P/'forward.json')==digest(P/'reverse.json')=='fba4730b89f2c110811a2b91c76ee99845ecab605e7c66b60e879ed96c05ef0d'
    assert dec['tables']==digest(Y/'vault/tables.json')=='50ee1108146fca989ed143d57182147d0268246803953e4afb5e18845a3c6fba'
    assert set(sel['hashes'])=={'sandbox/allowed.json','vault/rows.json','vault/catalog.json','vault/reserve.json'}
    for n,h in sel['hashes'].items():assert digest(Y/n)==h
    assert checks['input_digest']==sel['hashes']['sandbox/allowed.json']
    assert len(read(Y/'vault/reserve.json'))==sel['funnel']['reserve']==547
    return dict(base=base,previous=prev,manifest=g('FILES.csv'),old_lock=g('lock.json'),checks=g('checks.json'),files=len(files),
        old_task=z['task'],old_programs=len(scripts),selection=digest(P/'selection.json'),forecast=seal['forecast'],tables=dec['tables'],
        pairing_observed=digest(Y/'vault/pairings.json'),audit=digest(D/'audit.json'))
def freeze():
    info=audit()
    h=digest(W/'reports/014/TASK.md')
    assert h=='0decad27e704ab5e65c00fd3e3b14ccf65e5ed8330cdf1ff375bf12ab6cff553'
    assert time.time()<start+9300
    put(D/'freeze.json',dict(at=now(),task=h,history=info,code=scripts(),python=sys.version.split()[0],start=start,stop=start+9300,
        end=start+10800,cores=2,MiB=512,neural=0,routes=routes,views=views,arms=arms,pairs=contrasts,modes=modes,
        aliases=sha(compact(aliases)),folds=5,grouping='template and original pair closure, min digest, PLAN-C-014| prefix, SHA256 mod 5',
        training='same field only; binary speaker-specific words, bigrams, 3/4 chars; train idf and L2; round12; top3 positive with ties; squared votes; tied abstain',
        gates=dict(simple=[30,288,296],gain=[5,5,0,0],system='also strict >288 and > A-U'),
        evidence='A-T prediction correct, earlier USER alias hit, SYSTEM exact, residual. Keep overlaps and all alias hits.'))
    print(info)
def reconstruct(raw,lex,scope):
    buckets=defaultdict(lambda:[[],[]])
    for k,u in raw.items():
        if u['pool']!='train':continue
        for ix,j in enumerate(u['order']):
            x=u['labels'][j]
            field=u['fields'][j]
            if x['status']!='ok' or field['kind']=='bool' or (scope=='text' and field['kind']!='text'):continue
            if lex[k]['slots'][ix]['M']:continue
            if x['y']!=None and x['y']==field['d']:continue
            name=compact([u['s'],u['m'],j,[]])
            buckets[name][int(x['y']==None)].append(u['key'])
    used=set()
    pairs=[]
    counts={}
    for name,(pos,neg) in sorted(buckets.items()):
        p=sorted(set(pos)-used)
        n=sorted(set(neg)-used)
        for x,y in zip(p,n):
            assert not {x,y}&used and x!=y
            used.update([x,y])
            pairs.append([name.decode(),x,y])
        counts[name.decode()]=[len(pos),len(neg),min(len(pos),len(neg)),min(len(p),len(n))]
    return dict(counts=counts,pairs=pairs)
def ztotals(allpairs):
    out=[]
    for tag,item in sorted(allpairs.items()):
        scope,mode,h=tag.split('/')
        c=item['counts']
        assert all(min(p,n)==m and q<=m for p,n,m,q in c.values())
        out.append(dict(scope=scope,mode=mode,kind=h,groups=len(c),two_sided=sum(x[2]>0 for x in c.values()),
            minimum=sum(x[2] for x in c.values()),pairs=sum(x[3] for x in c.values())))
    assert [{k:str(v) for k,v in x.items()} for x in out]==rows(old/'z_totals.csv')
    return out
def assign(data,pairs):
    graph=defaultdict(set)
    seen={}
    def connect(x,y):
        graph[x].add(y)
        graph[y].add(x)
    for k,u in data.items():connect(k,seen.setdefault(u['template'],k))
    for x,y in pairs:connect(x,y)
    done=set()
    for k in sorted(data):
        if k in done:continue
        block=set()
        stack=[k]
        while stack:
            a=stack.pop()
            if a in block:continue
            block.add(a)
            stack.extend(graph[a]-block)
        name=min(data[x]['key'] for x in block)
        fold=int(sha(('PLAN-C-014|'+name).encode()),16)%5
        for x in block:data[x].update(component=name,fold=fold)
        done.update(block)
    assert all(data[x]['fold']==data[y]['fold'] for x in graph for y in graph[x])
def old_counts(data,pairs):
    results=[]
    want=dict(zip(routes,[(115,27,27),(83,8,7),(94,15,6),(51,5,5)]))
    for s in [*routes,'all']:
        ls=[x for x in data.values() if s=='all' or x['s']==s]
        z=dict(service=s,n=len(ls),complete=sum(x['complete'] for x in ls),empty=sum(x['y']==None for x in ls),
            explicit=sum(x['y']!=None and x['y']==x['d'] for x in ls),other=sum(x['y']!=None and x['y']!=x['d'] for x in ls))
        for mode in modes:
            freq=defaultdict(Counter)
            for u in ls:freq[u['s'],tuple(u['M'])][label(u['y'],u['d'],mode)]+=1
            z[mode]=sum(sum(c.values())-max(c.values()) for c in freq.values())
            for arm in 'EUL':
                z[mode+'_'+arm]=sum(label(u['old'][arm],u['d'],mode)==label(u['y'],u['d'],mode) for u in ls)
        results.append(z)
    put(D/'counts.json',results)
    for r in results[:-1]:assert (r['n'],r['strict'],r['equiv'])==want[r['service']]
    assert [z[k] for k in ('n','empty','explicit','other','strict','equiv')]==[343,256,20,67,55,45]
    for mode,goal in [('strict',[256,286,286]),('equiv',[276,296,296])]:
        assert [z[mode+'_'+a] for a in 'EUL']==goal
    assert len(pairs)==44 and len({v for p in pairs for v in p})==88
    assert Counter(domain(data[x]['s']) for x,y in pairs)==dict(zip(domains,[27,12,5]))
def select():
    lock=gate()
    assert lock['history']==audit()
    raw=read(Y/'vault/rows.json')
    allowed=read(Y/'sandbox/allowed.json')
    lex=read(P/'forward.json')
    pairing=read(Y/'vault/pairings.json')
    assert raw.keys()==allowed.keys()==lex.keys()
    totals=ztotals(pairing)
    for r in ['nonbool','text']:assert reconstruct(raw,lex,r)==pairing[r+'/raw/H0']
    h0=pairing['nonbool/raw/H0']['pairs']
    text=[r for r in h0 if domain(json.loads(r[0])[0])!='Music']
    assert len(text)==39 and text==pairing['text/raw/H0']['pairs']
    reserved=set(read(Y/'vault/reserve.json'))
    data={}
    ids={}
    for k,u in raw.items():
        s=u['s']
        if u['pool']!='train' or s not in routes or u['m']!=routes[s][0]:continue
        j=routes[s][1]
        item=u['labels'][j]
        if item['status']!='ok':continue
        i=u['order'].index(j)
        f=u['fields'][j]
        vs=f['values']
        d=f['d']
        assert vs==allowed[k]['values'][i] and all(v in aliases for v in vs)
        assert d==('Standard' if s.startswith('RentalCars') else None)
        users=allowed[k]['users']
        systems=u['systems']
        assert len(users)==len(systems)+1
        turns=[]
        for x,y in zip(users,systems):turns.extend([['USER',x],['SYSTEM',y]])
        turns.append(['USER',users[-1]])
        key=u['key']
        assert sha(compact(folded(turns)))==key and key not in ids and key not in reserved
        assert sha(compact([['#' if x.isdigit() else x for x in split(line)] for line in users]))==lex[k]['template']
        z=lex[k]['slots'][i]
        assert item['y'] in [None,*vs]
        q=secrets.token_hex(20)
        ids[key]=q
        data[q]=dict(key=key,s=s,field=j,method=u['m'],turns=turns,template=lex[k]['template'],values=vs,d=d,y=item['y'],M=z['M'],
            old=dict(E=None,U=z['U'],L=z['L']),side=None,complete=all(c['status']=='ok' for c in u['labels'].values()))
    pairs=[[ids[a],ids[b]] for name,a,b in h0]
    for a,b in pairs:
        p,n=data[a],data[b]
        assert p['s']==n['s'] and p['complete'] and n['complete'] and not p['M'] and not n['M']
        assert p['y'] not in (None,p['d']) and n['y']==None
        p['side']='positive'
        n['side']='negative'
    old_counts(data,pairs)
    assign(data,pairs)
    put(V/'data.json',data)
    put(V/'pairs.json',pairs)
    put(D/'z_totals.json',totals)
    put(D/'selection.json',dict(at=now(),freeze=digest(D/'freeze.json'),counts=digest(D/'counts.json'),data=digest(V/'data.json'),
        pairs=digest(V/'pairs.json'),original_sequence=sha(compact(h0)),text_equal=True,component_crossings=0,views_checked=len(data)))
    print(len(data),len(pairs))
if __name__=='__main__':
    assert __debug__
    globals()[sys.argv[1]]()
