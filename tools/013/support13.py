"""All valid positions, including those in otherwise incomplete objects."""
from base13 import *
from lexical13 import extract
def endpoint(y,d,M):
    if y is not None and y==d:return None
    if not M:return 'H0'
    if len(M)==1 and (y is None or y==M[0]):return 'H1'
def evidence(y,d,M):
    c='empty' if y==None else 'explicit' if y==d else 'other'
    if not M:return c,'none'
    if y==None:return c,'single' if len(M)==1 else 'multi'
    return c,'miss' if y not in M else 'alone' if len(M)==1 else 'nested'
def endpoints(data,scope,kind):
    cand=defaultdict(lambda:[[],[]])
    for u in data.values():
        if u['pool']!='train':continue
        for j,info in u['fields'].items():
            row=u['labels'][j]
            if info['kind'] not in ranges[scope] or row['status']!='ok':continue
            y=row['y']
            M=u['matches'][j]['M']
            if endpoint(y,info['d'],M)!=kind:continue
            z=compact([u['s'],u['m'],j,sorted(M)])
            cand[z][int(y is None)].append(u['key'])
    return cand
def match(candidates,templates=None):
    keys={x for sides in candidates.values() for side in sides for x in side}
    keep=set(keys)
    if templates!=None:
        first={}
        for k in sorted(keys):first.setdefault(templates[k],k)
        keep=set(first.values())
    used=set()
    pairs=[]
    counts={}
    for z in sorted(candidates):
        a,b=[sorted(set(v)&keep) for v in candidates[z]]
        assert not set(a)&set(b)
        left=[k for k in a if k not in used]
        right=[k for k in b if k not in used]
        new=list(zip(left,right))
        for i,j in new:
            assert i!=j and i not in used and j not in used
            used.update([i,j])
            pairs.append((z.decode(),i,j))
        counts[z.decode()]=[len(a),len(b),min(len(a),len(b)),len(new)]
    return counts,pairs,used,len(keys),len(keep)
def gate_counts(out):
    results={}
    for h in ['H0','H1']:
        def row(s,m):return next(x for x in out['support'] if (x['scope'],x['kind'],x['mode'])==(s,h,m))
        q=row('nonbool','raw')
        n=q['pairs']
        domains=q['domains5']
        text=row('text','raw')['pairs']
        templ=row('nonbool','template')['pairs']
        results[h]=dict(nonbool=n,domains5=domains,text=text,template=templ,passed=n>=30 and domains>=3 and text>=10 and templ>=15)
    return results
def pairings(data,out):
    train={u['key']:u for u in data.values() if u['pool']=='train'}
    templates={k:u['template'] for k,u in train.items()}
    details={}
    for scope in ranges:
        for mode in ['raw','template']:
            union=[]
            for h in ['H0','H1']:
                c=endpoints(data,scope,h)
                counts,seq,used,raw,kept=match(c,None if mode=='raw' else templates)
                details[scope+'/'+mode+'/'+h]=dict(counts=counts,pairs=seq)
                union.append(used)
                total=Counter()
                dom=Counter()
                types=Counter()
                field_counts=defaultdict(Counter)
                for z,(p,n,m,r) in counts.items():
                    s,intent,j,M=json.loads(z)
                    item=dict(pos=p,neg=n,minimum=m,pairs=r)
                    total.update(item)
                    domain_name=domain(s)
                    dom[domain_name]+=r
                    field_counts[s,intent,j].update(item)
                for z,a,b in seq:
                    j=json.loads(z)[2]
                    types[train[a]['fields'][j]['kind']]+=1
                head=dict(scope=scope,mode=mode,kind=h)
                for name,n in sorted(dom.items()):out['domains'].append(dict(**head,domain=name,pairs=n))
                for (s,m,j),v in sorted(field_counts.items()):out['by_field'].append(dict(**head,service=s,method=m,field=j,**v))
                n=len(seq)
                peak=max(dom.values(),default=0)
                assert sum(dom.values())==n and 2*n==len(used)
                out['support'].append(dict(**head,eligible=raw,kept=kept,pos=total['pos'],neg=total['neg'],minimum=total['minimum'],
                    pairs=n,domains=sum(v>0 for v in dom.values()),domains5=sum(v>=5 for v in dom.values()),
                    max_domain=peak,share=rate(peak,n),remaining=n-peak,complete_endpoints=sum(train[k]['complete'] for k in used),
                    complete_pairs=sum(train[a]['complete'] and train[b]['complete'] for _,a,b in seq),
                    **{t:types[t] for t in ranges['all']}))
            out['overlap'].append(dict(scope=scope,mode=mode,union=len(set.union(*union)),intersection=len(set.intersection(*union))))
    put(V/'pairings.json',details)
    return gate_counts(out)
def audit(data,out):
    funnel=read(D/'selection.json')['funnel']
    out['funnel'].append(funnel)
    labels=defaultdict(Counter)
    totals=defaultdict(Counter)
    ids=defaultdict(set)
    cells=defaultdict(Counter)
    keys=defaultdict(set)
    invalid=defaultdict(Counter)
    defaults=defaultdict(Counter)
    notes=defaultdict(Counter)
    classes=defaultdict(Counter)
    catalog=read(V/'catalog.json')
    for x in catalog:
        z=x['funnel']
        out['methods'].append(dict(service=x['s'],method=x['m'],width=len(x['fields']),**{n:z.get(n,0) for n in ['explore','complete','fields','valid']}))
        for j,p in x['fields'].items():
            out['catalog'].append(dict(service=x['s'],method=x['m'],field=j,domain=domain(x['s']),kind=p['kind'],
                width=len(x['fields']),values=len(p['values']),default=p['reason']))
    for k,u in data.items():
        for j,p in u['fields'].items():
            item=u['labels'][j]
            d=p['d']
            if u['pool']=='old':
                for g in ['service/'+u['s']]+(['main'] if u['s']!=ref else []):
                    defaults[g,j].update(n=1,added=int(item['added']),state=int(item['y']!=None),explicit=int(item['y']!=None and item['y']==d))
                continue
            gs=groups(u,j)
            for g in gs:
                invalid[g][item['status']]+=1
                ids[g,'initial'].add(k)
            if item['status']!='ok':continue
            y=item['y']
            M=u['matches'][j]['M']
            c,e=evidence(y,d,M)
            z=compact([u['s'],u['m'],j,sorted(M)])
            labels[z,'strict'][y]+=1
            labels[z,'equiv'][None if y==d else y]+=1
            classes[z]['groups']=gs
            for g in gs:
                keys[g,c,e].add(k)
                cells[g,c,e]['n']+=1
                ids[g,'valid'].add(k)
                totals[g].update(valid=1,complete=int(u['complete']),added=int(item['added']),empty=int(y==None),
                    explicit=int(c=='explicit'),other=int(c=='other'),other_hit=int(c=='other' and y in M),
                    other_miss=int(c=='other' and y not in M),empty_hit=int(y==None and bool(M)))
                if u['complete']:ids[g,'complete'].add(k)
            if y is not None and y not in M:
                acts=u['acts']
                sys_hit=bool(extract(u['systems'],[y])['M'])
                for g in ['total','type/'+p['kind']]:
                    notes[g,c].update(n=1,system=int(sys_hit),annotated=int(acts!=None),
                        affirm=int('AFFIRM' in (acts or [])),select=int('SELECT' in (acts or [])),
                        either=int(bool(set(acts or [])&{'AFFIRM','SELECT'})))
    for (g,j),c in sorted(defaults.items()):out['old_defaults'].append(dict(scope=g,field=j,**c))
    for (g,c),v in sorted(notes.items()):out['annotations'].append(dict(scope=g,state=c,**v))
    for (z,mode),freq in labels.items():
        lower=sum(freq.values())-max(freq.values())
        for g in classes[z]['groups']:
            totals[g][mode]+=lower
            totals[g]['groups_'+mode]+=1
    for g,x in sorted(invalid.items()):
        z=totals[g]
        out['bounds'].append(dict(scope=g,positions=sum(x.values()),conversations=len(ids[g,'initial']),invalid=sum(x.values())-x['ok'],
            valid_dialogues=len(ids[g,'valid']),complete_dialogues=len(ids[g,'complete']),
            **{k:z[k] for k in 'valid complete added empty explicit other other_hit other_miss empty_hit strict equiv groups_strict'.split()},
            ceiling=rate(z['other_hit'],z['other'])))
        for status,n in x.items():out['quality'].append(dict(scope=g,status=status,n=n))
        for c in ('empty','explicit','other'):
            for e in (['none','single','multi'] if c=='empty' else ['none','miss','alone','nested']):
                out['evidence'].append(dict(scope=g,state=c,hit=e,n=cells[g,c,e]['n'],dialogues=len(keys[g,c,e])))
    return pairings(data,out)
