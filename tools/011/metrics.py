"""Predeclared aggregate measures, whole-dialogue contrasts and screens."""
from fixed import *
from evaluate import errors,compare,rates
def band(p,g):
    if 'B' not in p:return 'null'
    return ['low','change','b_h','h_f','above'][sum(g['B']>x for x in (tau,b,h,f))]
def transition(x,y,truth):
    one,two=x['p'].get('B'),y['p'].get('B')
    m,n=x['pred']['C'],y['pred']['C']
    flip=('B' in m)!=('B' in n)
    result=dict(n=1,raw_same=int(one==two),appear=int(one==None and two!=None),vanish=int(one!=None and two==None),
        different=int(one!=None and two!=None and one!=two),decision=int(flip),filter_flip=int(one==two and flip),
        kept_change=int(m.get('B')!=n.get('B')),new_win=int(n==truth!=m),old_win=int(m==truth!=n))
    for k in ['raw','G','C','O']:
        u,v=x['pred'][k],y['pred'][k]
        result[k+'_gain']=int(v==truth!=u)
        result[k+'_loss']=int(u==truth!=v)
    result['delta_diff']=result['C_gain']-result['C_loss']-result['G_gain']+result['G_loss']
    return result
def per(z,y):
    p=z['p']
    pred=z['pred']
    aok=pred['G'].get('A')==y.get('A')
    truth=y.get('B')
    base=pred['G'].get('B')
    ok=truth!=None and base==truth
    removed='B' in pred['G'] and 'B' not in pred['C']
    assert (pred['G']!=pred['C'])==removed==(band(p,z['g'])=='change')
    contribution=int(removed and aok)*(int(truth==None)-int(ok))
    assert contribution==int(pred['C']==y)-int(pred['G']==y)
    return dict(n=1,need=int(truth!=None),absent=int(truth==None),R=int(ok),L=int(ok and removed),
        extra=int(base!=None and truth==None),deleted_extra=int(removed and truth==None),
        deleted_wrong=int(removed and truth!=None and not ok),changed=int(removed),net=contribution,
        lostT=int(ok and 'T' in pred and 'B' not in pred['T']))
def bin_event(z,y):
    pred=z['pred']
    v=z['p'].get('B')
    truth=y.get('B')
    aok=int(pred['G'].get('A')==y.get('A'))
    case='absent' if truth==None else 'missing' if v==None else 'ok' if v==truth else 'wrong'
    return dict(n=1,**{k:int(case==k) for k in ('absent','ok','wrong','missing')},
        **{'A_'+k:int(case==k)*aok for k in ('absent','ok','wrong','missing')})
def pairs(o,t):
    if o=='I':return []
    if o=='AB':return [('C','G'),('first','G'),('C','first')]
    return [('C',m) for m in ['G','P','J','L4','D']]+([('T',m) for m in ['C','X','Ulow','Uhigh']] if t!='Restaurants_2' else [])+([('C','origL4')] if o=='V' else [])
def diff(u,x,y):
    return int(u[x]==u['y'])-int(u[y]==u['y'])
def build(u):
    for o,z in u['paths'].items():
        if o in ['IA','IB']:continue
        pred=z['pred']
        pred['O']={k:x for k,x in z['p'].items() if k in u['y']}
        for key,p in pred.items():u[o+'.'+key]=p
def pairlist(o,t,complete):
    tests=[(o+'.'+a,o+'.'+b) for a,b in pairs(o,t)]
    if o=='BA' and 'I' in complete:tests.append(('BA.C','I.G'))
    if o in ['AB','V'] and 'BA' in complete:tests.extend([(o+'.'+x,'BA.'+x) for x in ['raw','G','C','O']])
    return tests
def boot(blocks,tests,out):
    if not tests:return
    rng=random.Random(11)
    data=[[[diff(u,x,y) for x,y in tests] for u in block] for block in blocks]
    samples=[]
    for _ in range(10000):
        draw=[block[rng.randrange(len(block))] for block in data for _ in block]
        samples.append(tuple(map(sum,zip(*draw))))
    for (x,y),vals in zip(tests,zip(*samples),strict=True):
        v=sorted(vals)
        out['bootstrap'].append(dict(left_arm=x,right_arm=y,n=sum(map(len,data)),net=sum(diff(u,x,y) for block in blocks for u in block),
            equal_pp=100*mean(mean(diff(u,x,y) for u in block) for block in blocks),lo=v[249],hi=v[9749],reps=len(vals)))
        for value,count in sorted(Counter(vals).items()):out['histogram'].append(dict(left_arm=x,right_arm=y,value=value,count=count))
def sufficient(stats):
    return all(x['n']>=15 and x['need']>=3 and x['absent']>=5 and x['R']>=3 for x in stats) and sum(x['R'] for x in stats)>=10
def status(stats,ne,main):
    if not sufficient(stats):return 'insufficient'
    n=sum(x['n'] for x in stats)
    ok=all(x['net']>0 and x['L']==0 for x in stats) and min(ne)>=0
    if main:ok=ok and sum(x['net'] for x in stats)>=max(3,math.ceil(.04*n))
    return 'pass' if ok else 'fail'
def scores(data,out):
    gates={}
    results={}
    risks={}
    for t,ls in data.items():
        complete=[o for o in ['BA','I','V','AB'] if ls and all(o in u['paths'] for u in ls)]
        tests=[]
        for o in complete:
            tests.extend(pairlist(o,t,complete))
            block=[u['paths'][o] for u in ls]
            cost=Counter()
            for v in block:cost.update(v['cost'])
            out['cost'].append(dict(scope=t,order=o,n=len(ls),**cost))
            for arm in sorted(block[0]['pred']):
                key=o+'.'+arm
                z=Counter()
                for u in ls:z.update(errors(u[key],u['y']))
                results[t,key]=z
                upper=sum(u[o+'.O']==u['y'] for u in ls)
                out['summary'].append(dict(scope=t,arm=key,**z,upper=upper,filter_loss=upper-z['correct'],unreachable=len(ls)-upper,
                    **{k+'_rate':ratio(z[k],z[d]) for k,d in rates.items()}))
                for field in 'AB':
                    c=Counter()
                    for u in ls:
                        p=u[key].get(field)
                        y=u['y'].get(field)
                        c.update(n=1,need=int(y!=None),absent=int(y==None),extra=int(p!=None and y==None),missing=int(y!=None and p==None),
                            supplied=int(p!=None and y!=None),wrong=int(p!=None and y!=None and p!=y),correct=int(p==y),
                            explicit=int(field in u['explicit']),implicit=int(field in u['added']),
                            explicit_ok=int(field in u['explicit'] and p==y),implicit_extra=int(field in u['added'] and p!=None))
                    out['fields'].append(dict(scope=t,arm=key,field=field,**c))
            if o=='I':continue
            c=Counter()
            bins=defaultdict(Counter)
            for u in ls:
                z=u['paths'][o]
                c.update(per(z,u['y']))
                bins[band(z['p'],z['g'])].update(bin_event(z,u['y']))
            risks[t,o]=c
            out['risk'].append(dict(scope=t,order=o,**c,loss_rate=ratio(c['L'],c['R']),
                zero_upper=1-.05**(1/c['R']) if c['R'] and not c['L'] else 'NA'))
            if t=='main':
                for name in ['null','low','change','b_h','h_f','above']:
                    d=bins[name]
                    out['bands'].append(dict(order=o,band=name,**{k:d[k] for k in 'n absent ok wrong missing A_absent A_ok A_wrong A_missing'.split()}))
            if o!='BA' and 'BA' in complete:
                c=Counter()
                for u in ls:c.update(transition(u['paths']['BA'],u['paths'][o],u['y']))
                assert c['delta_diff']==risks[t,o]['net']-risks[t,'BA']['net']
                out['switch'].append(dict(scope=t,variant=o,**c))
        for x,y in tests:
            for group in ['all','empty','nonempty']:
                sub=[u for u in ls if group=='all' or bool(u['y'])==(group=='nonempty')]
                cnt=Counter(dict.fromkeys(compare({},{},{}),0))
                for u in sub:cnt.update(compare(u[x],u[y],u['y']))
                net=cnt['left']-cnt['right']
                out['paired'].append(dict(scope=t,stratum=group,a=x,b=y,n=len(sub),**cnt,different=len(sub)-cnt['equal'],net=net,pp=ratio(100*net,len(sub))))
        if t=='main':
            boot([data[i] for i in primary],tests,out)
    def net(t,x,y,key='correct'):return results[t,x][key]-results[t,y][key]
    for o in ('BA','V'):
        if not all((t,o) in risks for t in primary):
            gates[o]='incomplete'
            continue
        stats=[risks[t,o] for t in primary]
        ne=[net(t,o+'.C',o+'.G','nonempty_ok') for t in primary]
        gates[o]=status(stats,ne,o=='BA')
        for t in primary:
            c=risks[t,o]
            gates[o+'_'+t]='harm' if c['L'] else 'no_space' if c['extra']==0 else 'uncovered' if not c['deleted_extra'] else 'covered'
    gates['T']='incomplete'
    if gates['BA']!='incomplete':
        diag=['BA.'+m for m in ('C','X','Ulow','Uhigh')]
        same=[x for x in diag if all(u['BA.T']==u[x] for u in data['main'])]
        gates['identical']=same
        good=not same and all(net('main','BA.T',x)>=2 and net('main','BA.T',x,'nonempty_ok')>=0 for x in diag)
        good=good and all(net(t,'BA.T','BA.C')>=0 and not risks[t,'BA']['lostT'] for t in primary)
        gates['T']='insufficient' if gates['BA']=='insufficient' else 'pass' if good else 'fail'
        gates['competitive']=[x for t,x in results if t=='main' and x.startswith(('BA.','I.','AB.')) and x!='BA.C' and not x.endswith('.O')
            and net(t,x,'BA.C')>=0 and net(t,x,'BA.C','nonempty_ok')>=0]
    return gates
