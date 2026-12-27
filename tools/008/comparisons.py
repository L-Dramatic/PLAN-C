"""Dialogues stay intact for pairing and resampling."""
from common import *
from evaluate import errors,rates,deletion,compare,groups
import random

def source(a):
    return 'E' if a=='E' else 'I' if a in ['I','I.g','L4.I'] else 'N'

def summarize(rows,tables):
    arms=sorted(rows[0]['out'])
    pairs=[('N.g',a) for a in arms if a!='N.g']+[(a,b) for a in ['joint','position','N.m'] for b in ['N.g','L4.N','I.g']]
    macro=defaultdict(list)
    for scope,items in groups(rows):
        for a in arms+['true.I','true.N']:
            stat=Counter()
            for u in items:
                gold=u['gold']
                if a.startswith('true.'):
                    base=u['p'][a[-1]]
                    p={k:v for k,v in base.items() if k in gold}
                else:
                    p=u['out'][a]
                    base=u['out'][source(a)]
                stat.update(errors(p,gold))
                stat.update(deletion(base,p,gold))
            dest='oracle' if a.startswith('true.') else 'summary'
            tables[dest].append(dict(scope=scope,arm=a,**stat,**{k+'_rate':ratio(stat[k],stat[d]) for k,d in rates.items()}))
            if scope.startswith('d_') and dest=='summary':
                for k,d in rates.items():
                    if stat[d]:macro['metric',a,k].append(stat[k]/stat[d])
                for k in ['removed_extra','removed_ok','removed_wrong']:
                    if stat['n']:macro['metric',a,k].append(stat[k]/stat['n'])
        for a,b in pairs:
            c=Counter()
            for u in items:c.update(compare(u['out'][a],u['out'][b],u['gold']))
            c['net']=c['left']-c['right']
            tables['paired'].append(dict(scope=scope,a=a,b=b,n=len(items),**c,pp=100*c['net']/len(items)))
            if scope.startswith('d_'):
                for k,v in c.items():macro[a,b,k].append(v/len(items))
    for (a,b,m),v in macro.items():
        tables['macro'].append(dict(a=a,b=b,metric=m,domains=len(v),rate=mean(v)))
    for a in arms:
        raw=Counter(calls=0,inputs=0,generated=0)
        reduced=raw.copy()
        for u in rows:
            if a=='E':continue
            c=u['cost'][source(a)]
            raw.update(c)
            if not (a.startswith('L4.') and not u['l4']):reduced.update(c)
        tables['cost'].append(dict(arm=a,source=source(a),**raw,**{'needed_'+k:x for k,x in reduced.items()},
                                   skippable=raw['calls']-reduced['calls']))

def bootstrap(rows,tables):
    arms=['L4.N','I.g','joint','position','N.m']
    rng=random.Random(7)
    blocks=[]
    for t in sorted({u['t'] for u in rows}):
        sub=sorted([u for u in rows if u['t']==t],key=lambda u:u['id'])
        assert len(sub)==32
        blocks.append([tuple(int(u['out']['N.g']==u['gold'])-int(u['out'][a]==u['gold']) for a in arms) for u in sub])
    assert len(blocks)==7
    reps=[]
    for _ in range(10000):
        diffs=[v[rng.randrange(32)] for v in blocks for j in range(32)]
        reps.append(tuple(map(sum,zip(*diffs))))
    for a,v in zip(arms,zip(*reps)):
        z=sorted(v)
        tables['bootstrap'].append(dict(b=a,n=len(z),low=z[249],high=z[9749],low_pp=100*z[249]/224,high_pp=100*z[9749]/224))
        for val,n in sorted(Counter(z).items()):tables['histogram'].append(dict(b=a,net=val,count=n))

def flatten(rows):
    data=[]
    for u in rows:
        for pos,k in zip('AB',u['fields'],strict=True):
            g=u['gold']
            x=dict(id=u['id'],service=u['t'],domain=u['d'],pos=pos,y=k in g,
                   prev='start' if pos=='B' else 'string' if u['fields'][1] in u['p']['N'] else 'null',
                   local=u['diag'][k],same_step=len({s['i'] for s in u['score']['N'].values()})==1)
            for a in ['I','N','X']:
                z=u['score'][a][k]
                v=u['p'][a].get(k)
                x[a]=dict(z,value=v,ok=k in g and g[k]==v,keep=k in u['out'][a+'.g'] if a!='X' else u['flags']['s'][k]['raw'])
            data.append(x)
    return data

def transitions(data,tables,tau):
    strata=defaultdict(list)
    for x in data:
        for a in ['all',x['pos'],'d_'+x['domain'],'s_'+x['service'],'s_'+x['service']+'.'+x['pos'],
                  'd_'+x['domain']+'.'+x['pos']]+(['A_after_'+x['prev']] if x['pos']=='A' else []):
            strata[a].append(x)
    for h,items in sorted(strata.items()):
        c=Counter(dict.fromkeys('both_null lost gained same different retain_both only_I only_N retain_neither'.split(),0))
        for z in items:
            a,b=z['I'],z['N']
            if a['has'] and b['has']:
                if a['value']==b['value']:
                    c['same']+=1
                    c[['retain_neither','only_I','only_N','retain_both'][int(a['keep'])+2*int(b['keep'])]]+=1
                else:c['different']+=1
            else:c['lost' if a['has'] else 'gained' if b['has'] else 'both_null']+=1
        tables['transition'].append(dict(scope=h,n=len(items),**c))
        for a in ['N','I','X']:
            st=Counter()
            for z in items:
                s=z[a]
                st.update(nonnull=int(s['has']),positive=int(z['y']),extra=int(s['has'] and not z['y']),
                    wrong=int(s['has'] and z['y'] and not s['ok']),miss=int(not s['has'] and z['y']),
                    lost_ok=int(not s['keep'] and s['ok']),lost_required=int(not s['keep'] and z['y'] and s['has']),
                    kept_extra=int(s['keep'] and not z['y']),kept=int(s['keep']),
                    overlap=int(s['overlap']),shared=int(s['shared']),tie=int(s['tie']),mtie=int(s['mtie']),
                    gm=int(s['has'] and s['g']==s['m']),sm=int(s['s']==s['m']),
                    decision_diff=int(s['keep']!=(s['has'] and s['m']>tau)))
            tables['field_stats'].append(dict(arm=a,scope=h,n=len(items),**st))
            if h in ['all','B','A','A_after_null','A_after_string']:
                for score in ['g','m','s']:
                    for subset in ['all','strings']:
                        v=[x[a][score] for x in items if subset=='all' or x[a]['has']]
                        tables['position'].append(dict(scope=h,arm=a,score=score,subset=subset,n=len(v),
                            **describe(v if len(v)>=5 else [])))
