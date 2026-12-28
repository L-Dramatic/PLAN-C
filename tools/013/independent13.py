"""Post-seal second implementation. No changes to predictions or membership."""
from base13 import *
from bisect import bisect_left
def replay_text(users,values):
    def tokens(s):
        for i,w in enumerate('zero one two three four five'.split()):
            s=re.sub(r'(?<!\w)'+w+r'(?!\w)',str(i),s.lower())
        return re.findall(r'[a-z]+|[0-9]+',s)
    lines=list(map(tokens,users))
    M=set()
    best=set()
    for line in lines:
        for end in range(1,len(line)+1):
            matches=[]
            for v in values:
                w=tokens(v)
                if w and len(w)<=end and line[:end][-len(w):]==w:
                    M.add(v)
                    matches.append((len(w),v))
            if matches:best={v for n,v in matches if n==max(matches)[0]}
    return dict(M=sorted(M),U=next(iter(M)) if len(M)==1 else None,L=next(iter(best)) if len(best)==1 else None)
def matching(records,template):
    # sorted endpoints, independently take the first unused item from each side
    seen=set()
    ts=set()
    buckets=defaultdict(lambda:{True:[],False:[]})
    for k,t,z,positive in sorted(records):
        if template and t in ts and k not in seen:continue
        seen.add(k)
        ts.add(t)
        buckets[z][positive].append(k)
    used=set()
    seq=[]
    for z,ab in sorted(buckets.items()):
        p,q=iter(ab[True]),iter(ab[False])
        while True:
            i=next((k for k in p if k not in used),None)
            j=next((k for k in q if k not in used),None)
            if i==None or j==None:break
            assert i!=j
            used.add(i)
            used.add(j)
            seq.append([z.decode(),i,j])
    return seq
def run():
    gate()
    dec=read(D/'decision.json')
    assert dec['tables']==digest(V/'tables.json') and dec['sealed']==digest(D/'seal.json')
    a=read(V/'tables.json')
    raw=read(V/'rows.json')
    lex=read(D/'forward.json')
    allowed=read(S/'allowed.json')
    held=read(V/'reserve.json')
    assert len(set(held))==len(held)==a['funnel'][0]['reserve']
    assert raw.keys()==lex.keys()==allowed.keys()
    old=read(O/'reverse.json')
    truth=read(L/'vault/gold.json')
    orig=read(P/'freeze.json')['original']
    mats=defaultdict(list)
    records=defaultdict(list)
    exposure=defaultdict(list)
    seen=set()
    count=0
    for k,x in raw.items():
        key=x['key']
        u=allowed[k]
        s=x['s']
        assert all(replay_text(u['users'],vs)==v for vs,v in zip(u['values'],lex[k]['slots'],strict=True))
        lines=[]
        for line in u['users']:
            line=line.lower()
            for w in 'zero one two three four five'.split():line=re.sub(r'\b'+w+r'\b','#0#',line)
            lines.append(['#' if token[0].isdigit() else token for token in re.findall('[0-9]+|[a-z]+',line)])
        temp=sha(compact(lines))
        assert temp==lex[k]['template']
        pred={'E':{}}
        for m in ['U','L']:
            pred[m]={x['order'][i]:r[m] for i,r in enumerate(lex[k]['slots']) if r[m]!=None}
        if x['pool']=='train':
            assert key not in seen and int.from_bytes(hashlib.sha256(b'PLAN-C-013|'+key.encode()).digest(),'big')%5
            seen.add(key)
            y={}
            for i,j in enumerate(x['order']):
                label=x['labels'][j]
                if label['status']!='ok':continue
                v=label['y']
                if v!=None:y[j]=v
                info=x['fields'][j]
                d=info['d']
                M=lex[k]['slots'][i]['M']
                z=compact([s,x['m'],j,M])
                exposure[z].append((v,d))
                if v!=None and v==d:continue
                h='H1' if M else 'H0'
                if M and (len(M)>1 or v!=None and v!=M[0]):continue
                for scope,types in ranges.items():
                    if info['kind'] in types:records[scope,h].append((key,temp,z,v!=None))
            if any(r['status']!='ok' for r in x['labels'].values()):continue
            groups_=['total','service/'+s,'method/'+s+'/'+x['m'],'width/'+str(len(x['fields'])),'domain/'+domain(s)]
        else:
            y={j:truth[key]['answer'][v] for j,v in zip('AB',orig[s][1:]) if v in truth[key]['answer']}
            for m in arms:
                o,t=m.split('.')
                path=old[key]['paths'][o]
                pred[m]={j:path['p'][j] for j in y.keys()&path['p'].keys()} if t=='O' else path['pred'][t]
            layer='empty' if not y else 'explicit' if truth[key]['explicit'] else 'other'
            groups_=['service/'+s]+([] if s==ref else ['main','stratum/'+layer])
        for mode in (['strict','equiv','A','B'] if s==flight else ['strict','equiv']):
            def equivalent(p):
                def value(j,z):
                    v=z.get(j)
                    return None if (mode=='equiv' or j==mode) and v==x['fields'][j]['d'] else v
                return tuple(value(j,p) for j in x['order'])
            yy=equivalent(y)
            acc={m:equivalent(v)==yy for m,v in pred.items()}
            for g in groups_:mats[x['pool'],g,mode].append((acc,any(v!=None for v in yy)))
        count+=1
    assert not seen&set(held)
    for r in a['summary']:
        block=mats[r['pool'],r['scope'],r['mode']]
        assert len(block)==r['n'] and sum(x[r['arm']] for x,b in block)==r['correct']
        assert sum(x[r['arm']] and b for x,b in block)==r['nonempty_ok']
    for r in a['paired']:
        block=mats[r['pool'],r['scope'],r['mode']]
        c=Counter((x[r['a']],x[r['b']]) for x,_ in block)
        assert [c[True,True],c[True,False],c[False,True],c[False,False]]==[r[n] for n in ['both','left','right','neither']]
    for x in a['transition']:
        def states(mode):
            return ['both' if q[x['a']] and q[x['b']] else 'left' if q[x['a']] else 'right' if q[x['b']] else 'neither' for q,_ in mats['old',x['scope'],mode]]
        c=Counter(i+'_'+j for i,j in zip(states('strict'),states('equiv')))
        assert sum(c.values())==sum(x[k] for k in x if '_' in k)
        assert all(x[k]==v for k,v in c.items())
    total=next(x for x in a['bounds'] if x['scope']=='total')
    assert total['valid']==sum(map(len,exposure.values()))
    for mode in ['strict','equiv']:
        correct=sum(Counter((v if mode=='strict' or v!=d else None) for v,d in ls).most_common(1)[0][1] for ls in exposure.values())
        assert total['valid']-correct==total[mode]
    details=read(V/'pairings.json')
    for tag,d in details.items():
        scope,mode,h=tag.split('/')
        assert d['pairs']==matching(records[scope,h],mode=='template')
    for h in ('H0','H1'):
        def matched(s,m):return details[s+'/'+m+'/'+h]['pairs']
        x=matched('nonbool','raw')
        dom=Counter(json.loads(z)[0].rsplit('_',1)[0] for z,i,j in x)
        assert dec['gates'][h]['passed']==(len(x)>=30 and sum(c>=5 for c in dom.values())>=3 and len(matched('text','raw'))>=10 and len(matched('nonbool','template'))>=15)
    put(D/'independent.json',dict(at=now(),complete=count,lexical=len(raw),summary=len(a['summary']),paired=len(a['paired']),
        transitions=len(a['transition']),lower=2,pair_lists=len(details),gates=2,differences=0))
if __name__=='__main__':run()
