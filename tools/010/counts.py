from evidence import *
def scope(rows):
    yield from groups(rows)
    for name,omit in [('reduced',{'Homes_1','Hotels_2'}),('posthoc',{'Buses_2','Hotels_2'})]:
        yield name,[u for u in rows if u['service'] not in omit]

def blocks(rows):
    return [sorted((u for u in rows if u['service']==t),key=lambda u:u['id']) for t in sorted({u['service'] for u in rows})]

def contrasts(full):
    pairs=[('F.BA.BA',b) for b in ['L4.BA','I.g','BA.g']]
    if full:
        for mode in 'FJK':
            aa,ba,ab,bb=[mode+'.'+j for j in ['AB.AB','BA.AB','AB.BA','BA.BA']]
            pairs.extend([(aa,ba),(bb,ab),(bb,aa)])
        pairs.extend([('F.AB.AB',b) for b in ['AB.g','L4.AB']])
        for o in ORD:
            pairs.extend([('center.'+o,b+o) for b in ['F.BA.','mean.']])
            pairs.append(('repair.'+o,o+'.g'))
            for mode,nat in [('g',o+'.g'),('F','F.BA.'+o)]:
                pref=mode+'.pref.'+o
                s,z=[mode+'.'+j+'.'+o for j in 'SZ']
                pairs.extend([(pref,nat),(pref,s),(pref,z),(nat,s),(nat,z)])
    return pairs

def describe_hist(out,name,meta,vals,div=1):
    vals=sorted(vals)
    for x,n in sorted(Counter(vals).items()):out[name+'_hist'].append(dict(**meta,value=x,count=n))
    out[name].append(dict(**meta,reps=len(vals),scale=div,avg=mean(vals)/div,lo=vals[249]/div,hi=vals[9749]/div))

def bootstrap(rows,out,n):
    rng=random.Random(10)
    pairs=contrasts(n=='009')[:18 if n=='009' else 3]
    if n=='009':
        pairs=contrasts(True)[:14]+[('center.'+o,b+o) for o in ORD for b in ['F.BA.','mean.']]
    def ok(u,a):return int(u['pred'][a]==u['gold'])
    data=[[tuple(ok(u,a)-ok(u,b) for a,b in pairs) for u in block] for block in blocks(rows)]
    samples=[]
    for _ in range(10000):
        draw=[b[rng.randrange(len(b))] for b in data for _ in b]
        samples.append(tuple(map(sum,zip(*draw))))
    for (a,b),vals in zip(pairs,zip(*samples),strict=True):
        describe_hist(out,'bootstrap',dict(batch=n,a=a,b=b),vals)

def expense(u,name):
    z=Counter(calls=0,inputs=0,generated=0,needed_calls=0,needed_inputs=0,needed_generated=0,additional=0)
    if name=='E':return z
    o=name if name in ORD else name.split('.')[-1]
    if name.endswith('.g'):o=name.split('.')[0]
    z.update(u['cost'][o])
    if o in u['branches']:
        r=u['branches'][o]
        extra=(name.startswith(('mean.','center.')) or (name.startswith('repair.') and r['trigger']))
        if name.count('.')==2 and name.split('.')[1] in ['S','Z','pref']:
            flag={'S':1,'Z':0,'pref':r['prefer']}[name.split('.')[1]]
            extra=flag!=r['T']
        if extra:
            z.update(u['cost'][o+'_alt'])
            z['additional']=1
    if not (name.startswith('L4.') and not u['lex']):
        for j in ['calls','inputs','generated']:z['needed_'+j]=z[j]
    return z

def summarize(rows,out,n):
    full=n=='009'
    orders=ORD if full else ['BA']
    macro=defaultdict(list)
    for u in rows:
        for o in orders:
            u['pred']['O.'+o]={k:v for k,v in u[o]['p'].items() if k in u['gold']}
    for h,items in scope(rows):
        assert len(items)>=5
        for arm in sorted(rows[0]['pred']):
            c=Counter()
            for u in items:
                c.update(errors(u['pred'][arm],u['gold']))
                c.update(expense(u,arm))
            out['summary'].append(dict(batch=n,scope=h,arm=arm,**c,**{k+'_rate':ratio(c[k],c[d]) for k,d in rates.items()}))
            if h.startswith('d_'):
                for k,d in rates.items():
                    ls=macro[arm,k]
                    if c[d]:ls.append(c[k]/c[d])
        for a,b in contrasts(full):
            c=Counter()
            for u in items:c.update(compare(u['pred'][a],u['pred'][b],u['gold']))
            net=c['left']-c['right']
            out['paired'].append(dict(batch=n,scope=h,a=a,b=b,n=len(items),**c,net=net,pp=100*net/len(items)))
            if h.startswith('d_'):macro[a+'~'+b,'net'].append(net/len(items))
    for (arm,k),ls in macro.items():
        out['macro'].append(dict(batch=n,arm=arm,metric=k,domains=len(ls),rate=mean(ls) if ls else 'NA'))
    for block in blocks(rows):
        t=block[0]['service']
        for o in orders:
            for letter,j in zip('AB',block[0]['fields']):
                c=Counter()
                for u in block:
                    p,y=u[o]['p'],u['gold']
                    c.update(n=1,requested=int(j in y),absent=int(j not in y),extra=int(j in p and j not in y),
                        supplied=int(j in p and j in y),missing=int(j not in p and j in y),
                        wrong=int(j in p and j in y and p[j]!=y[j]))
                out['field'].append(dict(batch=n,service=t,order=o,field=letter,**c))
    allok={x['arm']:x['correct'] for x in out['summary'] if x['scope']=='all' and x['batch']==n}
    for o in orders:
        for mode in 'JFK':
            for f in ORD:
                a=mode+'.'+f+'.'+o
                out['matrix'].append(dict(batch=n,mode=mode,fit=f,use=o,n=len(rows),C=allok[a],O=allok['O.'+o],gap=allok['O.'+o]-allok[a]))
    bootstrap(rows,out,n)

def events(p,q,y,a,b,T):
    S,Z=p.get(b),q.get(b)
    v=y.get(b)
    w=int(p.get(a)==y.get(a))
    assert p.get(a)==q.get(a)
    cs,cz=int(S==v),int(Z==v)
    d=cs-cz
    nat=cz+T*d
    best=max(cs,cz)
    only=S is not None and Z is None
    return dict(n=1,T=T,front_needed=int(a in y),w=w,need=int(b in y),
        both=int(S!=None and Z!=None),onlyS=int(only),onlyZ=int(S==None and Z!=None),neither=int(S==Z==None),
        different=int(S!=None and Z!=None and S!=Z),goodS=int(S!=None and S==v),goodZ=int(Z!=None and Z==v),
        wrongS=int(S!=None and S!=v and v!=None),wrongZ=int(Z!=None and Z!=v and v!=None),
        extraS=int(S!=None and v==None),extraZ=int(Z!=None and v==None),
        risk=int(only and v==None),exposed=int(only and v==None and T),help=int(only and S==v),saved=int(only and S==v and T),
        cS=cs,cZ=cz,d=d,Td=T*d,wd=w*d,Twd=T*w*d,wZ=w*cz,natural=nat,object=w*nat,
        best=best,upper=w*best,blocked=(1-w)*best,blocked_rescue=(1-w)*(best-nat),rescue=w*(best-nat))

def effect(group):
    n=len(group)
    c=Counter()
    for r in group:c.update(r)
    k=c['T']
    num=n*c['Td']-k*c['d']
    obj=n*c['Twd']-k*c['wd']
    active=int(0<k<n and len({r['d'] for r in group})>1)
    if k in [0,n]:assert num==obj==0
    return dict(T=k,d=c['d'],wd=c['wd'],Td=c['Td'],Twd=c['Twd'],Z=c['cZ'],wZ=c['wZ'],
        positive=sum(x['d']==1 for x in group),negative=sum(x['d']==-1 for x in group),
        mode_agree=max(k,n-k),constant=int(k in [0,n]),active=active,effective=n*active,H20=num,Hobj20=obj)

def shuffle_pair(block,rng):
    idx=list(range(len(block)))
    rng.shuffle(idx)
    return [block[i] for i in idx]

def simulate(data,out):
    rng=random.Random(10)
    keys=[(m,o) for m in ['g','F'] for o in ORD]
    blocks0=[]
    offset=[]
    for t,rows in sorted(data.items()):
        pairs=[tuple(x['g',o]['T'] for o in ORD) for x in rows]
        values=[tuple(r[key][j] for key in keys for j in ['d','wd']) for r in rows]
        blocks0.append((pairs,values))
        offset.append([sum(p[i//2%2] for p in pairs)*sum(v[i] for v in values) for i in range(8)])
    base=list(map(sum,zip(*offset)))
    hist=[]
    for _ in range(10000):
        total=[0]*8
        for pairs,values in blocks0:
            for p,v in zip(shuffle_pair(pairs,rng),values):
                if p[0]:
                    for i in (0,1,4,5):total[i]+=v[i]
                if p[1]:
                    for i in (2,3,6,7):total[i]+=v[i]
        hist.append([20*x-b for x,b in zip(total,base)])
    for i,vals in enumerate(zip(*hist)):
        m,o=keys[i//2]
        describe_hist(out,'shuffle',dict(rule=m,order=o,metric=['H','Hobj'][i%2]),vals,20)

def mechanism(rows,out):
    data={}
    for block in blocks(rows):
        t=block[0]['service']
        data[t]=[]
        for u in block:
            z={}
            for o,r in u['branches'].items():
                for m in ['g','F','same']:
                    e=events(*r[m],u['gold'],r['a'],r['b'],r['T'])
                    z[m,o]=e
            data[t].append(z)
    for m in ['g','F','same']:
        for o in ORD:
            allrows=[]
            sub=[]
            for t,items in data.items():
                ls=[row[m,o] for row in items]
                allrows.extend(ls)
                if m!='same':sub.append(dict(service=t,**effect(ls)))
            for var in ['all','need','T','front_needed','w']:
                for val in (['all'] if var=='all' else [0,1]):
                    ls=[x for x in allrows if var=='all' or x[var]==val]
                    if len(ls)<5 or 0<140-len(ls)<5:continue
                    sums=Counter()
                    for x in ls:sums.update(x)
                    out['branch'].append(dict(rule=m,order=o,stratum=var,value=val,**sums))
            for var in ['T','front_needed','w']:
                for need in [0,1]:
                    cells=[[x for x in allrows if x['need']==need and x[var]==v] for v in [0,1]]
                    if min(map(len,cells))<5:continue
                    for val,ls in enumerate(cells):
                        c=Counter()
                        for x in ls:c.update(x)
                        out['branch'].append(dict(rule=m,order=o,stratum=var+'_need'+str(need),value=val,**c))
            if not sub:continue
            for h,items in scope(rows):
                if h in ['empty','nonempty']:continue
                ts={x['service'] for x in items}
                z=Counter()
                for x in sub:
                    if x['service'] in ts:z.update({k:v for k,v in x.items() if k!='service'})
                out['effect'].append(dict(rule=m,order=o,scope=h,n=len(items),**z,
                    expected=z['Z']+z['Td']-z['H20']/20,expected_obj=z['wZ']+z['Twd']-z['Hobj20']/20,
                    H=z['H20']/20,Hobj=z['Hobj20']/20))
        active={x['scope'] for x in out['effect'] if x['rule']==m and x['scope'].startswith('s_') and x['active']}
        if m!='same':
            out['variation'].append(dict(rule=m,groups=sum(x['active'] for x in out['effect'] if x['rule']==m and x['scope'].startswith('s_')),
                services=len(active),distinct_dialogues=20*len(active)))
    simulate(data,out)
