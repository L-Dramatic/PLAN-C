from common15 import *
def audit():
    def git(*args):return subprocess.check_output(['git',*args])
    assert git('rev-list','-3','HEAD').decode().split()==[base,prev,'382be491dc7db696b2d40627c643d5e2be27600b']
    assert not git('status','--porcelain') and not git('diff','--name-only',prev,base,'--','tools','reports')
    files=rows(Q/'FILES.csv')
    assert len(files)==43
    anchors={'FILES.csv':'159e0304c092f1973262370b5b628ce75ebebce188ffbfd8af65aaef20b58f9a','checks.json':'689f49bdb275537204086ba30c5742aa49719d78e6479d255994576933c0ae98','lock.json':'e1855aa44c7a29ff90b503f868d74206de565bf27c426b3e265e426d2e48f84f','public_audit.json':'ae05d87fb33e2467de3002e1e5a3a34a1f16fcf84845fbfaf6ba3485e6259e5c'}
    for n,h in anchors.items():assert hashlib.sha256(git('show',prev+':reports/014/'+n)).hexdigest()==h
    programs={}
    for x in files:
        b=git('show',prev+':'+x['path'])
        assert hashlib.sha256(b).hexdigest()==x['sha256'] and len(b)==int(x['bytes']) and b==Path(x['path']).read_bytes().replace(b'\r\n',b'\n')
        if x['path'].endswith('.py'):programs[Path(x['path']).name]=x['sha256']
    z=rd(P/'freeze.json')
    c=rd(Q/'checks.json')
    assert len(z['code'])==9 and len(programs)==12 and programs==z['code']|c['repair']['scripts']|c['auxiliary']
    assert sha(Y/'reports/014/TASK.md')==z['task']=='0decad27e704ab5e65c00fd3e3b14ccf65e5ed8330cdf1ff375bf12ab6cff553'
    assert sha(P/'freeze.json')==anchors['lock.json']
    assert sha(P/'selection.json')==c['seal']['selection']=='514f06b613ae68a83f9e88c4e965334387cac24faa1ad5931d24a17c0b233a62'
    assert sha(P/'inputs.json')==c['seal']['inputs']=='273a2dd7e8dfd64cf3843d5676f646df66c71cf62f68290ad0f49bf741812e99'
    assert sha(P/'forward.json')==sha(P/'reverse.json')==c['seal']['forecast']=='5110b08252e21f7902c8192a012ec1fdfe2211deb8883e6fc61e4bc1a065ea05'
    assert sha(B/'tables.json')==c['decision']['tables']=='9d5fe85aae5fe4400d4068a6340786fa0ebde5538c0fd55aa1cfc66ab42636c2'
    sel=rd(P/'selection.json')
    assert sel['freeze']==sha(P/'freeze.json') and rd(P/'seal.json')==c['seal'] and rd(P/'decision.json')==c['decision']
    assert sha(P/'seal.json')==c['decision']['seal'] and sha(P/'repair.json')==c['seal']['repair']
    for n in ('data','pairs'):assert sha(B/(n+'.json'))==sel[n]
    tasks=rd(P/'inputs.json')
    receipt=rd(P/'forward.json')
    assert len(tasks)==27 and tasks.keys()==receipt.keys()
    for n,t in tasks.items():
        assert sha(Y/'sandbox'/(n+'.json'))==t['source']==receipt[n]['input']
        for way in ['forward','reverse']:
            assert sha(B/(n+'_'+way+'.json'))==receipt[n]['output']
            assert sha(P/(n+'_'+way+'.log'))==receipt[n]['access']
    for script in ['test_rules','verify_public']:
        output=subprocess.check_output([sys.executable,'-ISB','tools/014/'+script+'.py'])
        if script=='verify_public':assert hashlib.sha256(output.replace(b'\r\n',b'\n')).hexdigest()==anchors['public_audit.json']
    return dict(base=base,previous=prev,anchors=anchors,task=z['task'],programs=programs,seal=c['seal'],tables=c['decision']['tables'],selection=sel)
def payload(data,v,i):
    x={'train':{},'test':{}}
    for k,u in data.items():
        r=dict(s=u['s'],vs=u['values'],lines=u['lines'][-1:] if v=='T' else u['lines'])
        if u['fold']==i:x['test'][k]=r
        else:x['train'][k]=dict(r,y=u['y'])
    return x
def prepare():
    info=audit()
    from worker15 import p
    data=rd(B/'data.json')
    pairs=rd(B/'pairs.json')
    graph=defaultdict(set)
    first={}
    def edge(a,b):
        graph[a].add(b)
        graph[b].add(a)
    for k,u in data.items():
        assert u['turns'][0][0]=='USER' and [a for a,t in u['turns']]==['USER','SYSTEM']*(len(u['turns'])//2)+['USER']
        assert sig([[a,' '.join(t.casefold().split())] for a,t in u['turns']])==u['key']
        u['lines']=[t for a,t in u.pop('turns') if a=='USER']
        assert sig([['#' if w.isdigit() else w for w in p.split(t)] for t in u['lines']])==u['template']
        assert [u['method'],u['field']]==rd(Q/'lock.json')['routes'][u['s']]
        assert u['y'] in [None,*u['values']] and u['d']==('Standard' if dom(u)=='RentalCars' else None)
        edge(k,first.setdefault(u['template'],k))
        u['pred']={'E':None,'L':u['old']['L']}
    assert len(set(u['key'] for u in data.values()))==len(data)==343
    seq=[]
    assert len(pairs)==44 and len(set(itertools.chain(*pairs)))==88
    assert {a for a,b in pairs}=={k for k,u in data.items() if not u['M'] and u['y'] not in [None,u['d']]}
    for a,b in pairs:
        x,y=data[a],data[b]
        assert x['s']==y['s'] and x['side']=='positive' and y['side']=='negative' and not y['M'] and y['y']==None
        seq.append([enc([x['s'],x['method'],x['field'],[]]).decode(),x['key'],y['key']])
        edge(a,b)
    assert sig(seq)==info['selection']['original_sequence']
    assert Counter(dom(data[a]) for a,b in pairs)==dict(zip(domains,[27,12,5]))
    seen=set()
    counts=Counter()
    for k in data:
        if k in seen:continue
        block=set()
        todo=[k]
        while todo:
            a=todo.pop()
            if a in block:continue
            block.add(a)
            todo.extend(graph[a])
        seen.update(block)
        counts[len(block)]+=1
        key=min(data[b]['key'] for b in block)
        i=int(hashlib.sha256(('PLAN-C-014|'+key).encode()).hexdigest(),16)%5
        assert all(data[b]['component']==key and data[b]['fold']==i for b in block)
    assert counts=={1:253,2:45}
    assert Counter(u['fold'] for u in data.values())==dict(enumerate([75,74,59,68,67]))
    for r in rows(Q/'fields.csv'):
        items=[u for u in data.values() if r['service'] in ('all',u['s'])]
        assert [len(items),sum(u['y']==None for u in items),sum(u['y']==u['d']!=None for u in items),sum(u['y'] not in (None,u['d']) for u in items)]==[int(r[n]) for n in ('n','empty','explicit','other')]
    assert [sum(not u['M'] and u['y']==y for u in data.values()) for y in [None,'Standard']]==[256,10]
    assert sum(not u['M'] for u in data.values())==310
    jobs={}
    for v,oldv in [('T','T'),('U','Uall')]:
        r=rd(B/('rule_'+oldv+'_None_forward.json'))['results']
        for k,u in data.items():
            lines=u['lines'][-1:] if v=='T' else u['lines']
            assert p.rule(lines,u['values'])==r[k]
            if v=='U':assert u['M']==r[k]['M'] and u['pred']['L']==r[k]['L']
            u['pred']['A-'+v]=r[k]['A']
        for i in range(5):
            x=payload(data,v,i)
            n=v+str(i)
            src=S/(n+'.json')
            put(src,x)
            jobs[n]=sha(src)
            res=rd(B/('knn_'+oldv+'_'+str(i)+'_forward.json'))['results']
            assert res.keys()==x['test'].keys()
            for k,val in res.items():data[k]['pred']['K-'+v]=val['value']
    def correct(k,a):return data[k]['pred'][a]==data[k]['y']
    for a,goal in [('A-U',[307,312,16,44,16]),('K-U',[276,285,15,42,14])]:
        def eq(u,x):return x if x!=u['d'] else None
        assert [sum(correct(k,a) for k in data),sum(eq(u,u['pred'][a])==eq(u,u['y']) for u in data.values()),sum(correct(k,a) for k,b in pairs),sum(correct(b,a) for k,b in pairs),sum(correct(k,a)*correct(b,a) for k,b in pairs)]==goal
    for both,g in [(False,[2,13,14,15]),(True,[2,12,14,16])]:
        c=Counter(tuple(correct(k,a) and (not both or correct(b,a)) for a in ('K-U','A-U')) for k,b in pairs)
        assert [c[i] for i in itertools.product((True,False),repeat=2)]==g
    assert sum(data[a]['pred']['A-U']==None for a,b in pairs)==14
    assert sum(u['y']==None!=u['pred']['A-U'] for u in data.values())==0
    assert sum(u['y']!=None==u['pred']['A-U'] for u in data.values())==19
    put(V/'records.json',data)
    put(D/'inputs.json',jobs)
    put(D/'audit.json',info)
