"""A pair compares one named field, either first vs second or string vs null."""
from stats import *
focus={('Hotels_1','star_rating'),('Flights_1','seating_class')}
def entry(z,k,tau,field):
    s=z['score'][k]
    raw=z['p'].get(k)
    return {'raw':raw,'g':raw if s['g']>tau else None,'field':raw if s['g']>field else None,'s':s['s'],'m':s['m']}

def stats(group,kind,scope,state):
    z=Counter(n=len(group))
    scores={'s':[],'m':[]}
    for a,b,y in group:
        flips=[]
        for mode in ['raw','g','field']:
            x,w=a[mode],b[mode]
            l,r=x is not None,w is not None
            flips.append(int(l)-int(r))
            for k,v in dict(both=l and r,left=l and not r,right=r and not l,neither=not l and not r,
                    different=l and r and x!=w,net=int(l)-int(r)).items():z[mode+'_'+k]+=int(v)
            for lab,val in [('l',x),('r',w)]:
                for metric,v in [('ok',val==y),('extra',y is None and val is not None),
                     ('miss',y is not None and val is None),('wrong',val is not None and y is not None and val!=y)]:
                    z[mode+'_'+lab+'_'+metric]+=int(v)
        d,e=flips[:2]
        z.update(stable=int(d==e==0),gone=int(d!=0 and not e),appeared=int(not d and e!=0),
                 persisted=int(d==e!=0),reversed=int(d*e<0))
        for k in scores:scores[k].append(a[k]-b[k])
    rates={}
    for n in ['raw','g','field']:
        rates[n+'_delta']=ratio(z[n+'_net'],z['n'])
        rates[n+'_flips']=z[n+'_left']+z[n+'_right']
        for met in ['ok','extra','miss','wrong']:rates[n+'_'+met+'_diff']=z[n+'_l_'+met]-z[n+'_r_'+met]
    for k,v in scores.items():
        for f,q in [('q1',.25),('med',.5),('q3',.75)]:
            rates[k+'_'+f]=round(qtile(v,q),4) if len(v)>=5 else 'NA'
    return dict(kind=kind,scope=scope,state=state,**z,**rates)

def analyze(rows,out,fit,enabled):
    groups=defaultdict(list)
    bounds=defaultdict(Counter)
    repairs=defaultdict(Counter)
    for u in rows:
        g=u['gold']
        t=u['service']
        u['D0']=u['Dg']=0
        for letter,k in zip('AB',u['fields']):
            first,last=('AB','BA') if letter=='A' else ('BA','AB')
            tau=fit['g']
            def val(n):return entry(u[n],k,tau,fit['field'][t][k])
            def add(kind,x,y,scopes):
                for scope in scopes:
                    for state in ['all','present' if k in g else 'absent']:
                        groups[kind,scope,state].append((x,y,g.get(k)))
            common=['all','d_'+u['domain'],'s_'+t,letter,'f_'+t+'.'+letter,
                    'focus' if (t,k) in focus else 'others']
            add('order',val(first),val(last),common)
            if not enabled:continue
            front=next(j for j in u['fields'] if j!=k)
            natural=u[last]['p']
            alt=last+'_alt'
            assert (front in natural)!=(front in u[alt]['p'])
            a,b=(val(last),val(alt)) if front in natural else (val(alt),val(last))
            if k not in g:
                for label,mode in [('Dg','g'),('D0','raw')]:
                    u[label]+=int(a[mode] is not None)-int(b[mode] is not None)
            add('intervention',a,b,common+[last,'front_given' if front in g else 'front_absent',
                'front_ok' if natural.get(front)==g.get(front) else 'front_error'])
            p=u['out'][last+'.g']
            changed,trigger=u['repair'][last]
            ok=p.get(front)==g.get(front)
            bounds[last].update(n=1,string=int(front in natural),deleted=int(trigger),front_ok=int(trigger and ok),
                   upper=int(trigger and ok and p.get(k)!=g.get(k)))
            z=repairs[last]
            z.update(n=1,trigger=int(trigger),base=int(p==g),after=int(changed==g),
                     rescue=int(p!=g and changed==g),harm=int(p==g and changed!=g),
                     different=int(changed!=p),net=int(changed==g)-int(p==g))
            z.update({j:cost*int(trigger) for j,cost in u['cost'][alt].items()})
            z['suffix']+=int(trigger)*(u[alt]['length']-u[alt]['start'])
    for (kind,scope,state),items in sorted(groups.items()):
        r=stats(items,kind,scope,state)
        # Keep small cross-tabulations in the private output only.
        if len(items)<5 and scope not in ('all','AB','BA','A','B') and not scope.startswith('d_'):continue
        if scope.startswith('f_') and state!='all' and min(len(items),20-len(items))<5:continue
        out['mechanism'].append(r)
    if enabled:
        for n in ['BA','AB']:
            assert repairs[n]['rescue']<=bounds[n]['upper']
            out['upper'].append(dict(order=n,**bounds[n]))
            out['repair'].append(dict(order=n,**repairs[n]))
