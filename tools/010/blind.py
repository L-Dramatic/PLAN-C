from evidence import *

def restrict(allowed,log):
    seen=set()
    def hook(event,args):
        if event!='open':return
        file,mode,flags=args
        if not isinstance(file,str) or file not in allowed or mode!='r' or flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC):
            log.write('DENY\n')
            raise PermissionError('outside read set')
        seen.add(file)
        log.write(allowed[file]+'\n')
    sys.addaudithook(hook)
    return seen

def predict(p,s,c):
    return {j:x for j,x in p.items() if s[j]['g']>(c[j] if isinstance(c,dict) else c)}

def split(ids):
    return {k:i%2 for i,k in enumerate(sorted(ids))}
def other(vals,fold,k):
    return mean(vals[j] for j in sorted(vals) if fold[j]!=fold[k])

def one(u,o,fit,full):
    t=u['service']
    a,b=fit['keys'][t][::1 if o=='AB' else -1]
    nat=u[o]
    p,s=nat['p'],nat['score']
    out=u['pred']
    out[o]=p
    out[o+'.g']=predict(p,s,TAU)
    out['L4.'+o]={k:v for k,v in p.items() if k in u['lex']}
    for f in ORD:
        for mode in ['J','F','K']:
            c=fit[mode][f]
            out[mode+'.'+f+'.'+o]=predict(p,s,c if mode=='J' else c[t])
    if not full:return
    assert out[o+'.g']==u['out'][o+'.g'] and out['F.BA.'+o]==u['out'][o+'.field']
    assert out['J.BA.'+o]==u['out'][o+'.joint'] and out['L4.'+o]==u['out']['L4.'+o]
    T=int(a in p)
    alt=u[o+'_alt']
    assert (a in alt['p'])!=bool(T) and nat['start']==alt['start'] and nat['valid'] and alt['valid']
    arms=[nat,alt] if T else [alt,nat]
    x,z=[arm['score'][b]['s'] for arm in arms]
    assert (x if T else z)==s[b]['s']
    branch=dict(a=a,b=b,T=T,x=x,z=z,delta=x-z,prefer=int(fit['pref'][o][t]),cut=fit['F']['BA'][t][b])
    u['branches'][o]=branch
    for tag,base,th in [('g',o+'.g',TAU),('F','F.BA.'+o,branch['cut']),('same','F.'+o+'.'+o,fit['F'][o][t][b])]:
        pair=[]
        for h in arms:
            v={k:y for k,y in out[base].items() if k==a}
            if b in h['p'] and h['score'][b]['g']>th:v[b]=h['p'][b]
            pair.append(v)
        assert pair[1-T]==out[base]
        branch[tag]=pair
        if tag!='same':
            for name,flag in [('S',1),('Z',0),('pref',branch['prefer'])]:
                out[tag+'.'+name+'.'+o]=pair[1-flag]
    repair,hit=u['repair'][o]
    assert bool(hit)==(T and a not in out[o+'.g']) and repair==branch['g'][1 if hit else 1-T]
    out['repair.'+o]=repair
    branch['trigger']=hit

def offsets(units):
    for t in sorted({u['service'] for u in units.values()}):
        ids=[k for k,v in units.items() if v['service']==t]
        fold=split(ids)
        assert Counter(fold.values())=={0:10,1:10}
        for o in ORD:
            vals={k:units[k]['branches'][o]['delta'] for k in ids}
            for k in ids:
                u=units[k]
                r=u['branches'][o]
                mu=other(vals,fold,k)
                x,z,T,b,c=[r[a] for a in ['x','z','T','b','cut']]
                sn=x if T else z
                corr=sn-(T-.5)*mu
                center=(x+z)/2
                assert min(x,z)<=center<=max(x,z)
                assert not (min(x,z)>c>=center or center>c>=max(x,z))
                r.update(fold=fold[k],mu=mu,corr=corr,center=center,outside=int(not min(x,z)<=corr<=max(x,z)))
                for name,val in [('mean',corr),('center',center)]:
                    p={j:v for j,v in u['pred']['F.BA.'+o].items() if j!=b}
                    if b in u[o]['p'] and val>c:p[b]=u[o]['p'][b]
                    u['pred'][name+'.'+o]=p

def process(n,rev,allowed,fp,log):
    root=S/n
    files={str(root/name):name+' '+h for name,h in allowed.items()}
    seen=restrict(files,log)
    check(root,allowed)
    get=lambda x:read(root/x)
    rows=get('input')
    fit=get('cuts')
    orig=get('original')
    ids=range(len(rows))
    full=n=='009'
    if full:
        tmp,layout,template,pre,old=map(get,['temp','schema','template','pre','previous'])
        v=vocabulary(root/'vocab')
        indexer=index(v)
        first={}
        for i,q in enumerate(rows):first.setdefault(q['service'],i)
    else:orig=orig['units']
    units={}
    for i in reversed(ids) if rev else ids:
        q=rows[i]
        k,t=q['key'],q['service']
        ref=orig[k]
        if full:
            rec=get(f'q{i:03}')
            assert q==dict(tmp[i],key=k) and rec['key']==tmp[i]['key']
            assert rec['prompt']==pre['prompts'][i] and rec['first']==(i==first[t]) and rec['lock']==allowed['lock']
            u=rebuild(q,rec,layout,template,old,v,indexer)
            assert json.loads(json.dumps(u))==ref and u['mechanism']
        else:
            u=dict(service=ref['t'],domain=ref['d'],fields=ref['fields'],lex=ref['l4'],
                   cost={'BA':ref['cost']['N'],'I':ref['cost']['I']})
            for j,m in [('N','BA'),('I','I')]:u[m]=dict(p=ref['p'][j],score=ref['score'][j])
        assert t==u['service'] and u['fields']==fit['keys'][t]
        u['pred']={'E':{},'I.g':predict(u['I']['p'],u['I']['score'],TAU)}
        assert u['pred']['I.g']==ref['out']['I.g']
        u['branches']={}
        for o in ORD if full else ['BA']:one(u,o,fit,full)
        if not full:
            for a,b in [('BA.g','N.g'),('L4.BA','L4.N'),('J.BA.BA','joint')]:assert u['pred'][a]==ref['out'][b]
        units[k]=u
    assert units.keys()==orig.keys() and len(units)==(140 if full else 224)
    if full:offsets(units)
    assert seen==files.keys()
    fp.write(json.dumps(units,sort_keys=True,allow_nan=False).encode())

if __name__=='__main__':
    assert __debug__
    n,way,attempt=sys.argv[1:]
    z=sealcheck()
    allowed=read(D/(n+'-allowed.json'))
    assert allowed==dict(z['inputs'][n],cuts=read(D/'old_seal.json')['cuts'])
    name=n+'-'+way+'-'+attempt
    with (D/(name+'.json')).open('xb') as fp,(D/(name+'.log')).open('x') as log:
        process(n,way=='reverse',allowed,fp,log)
