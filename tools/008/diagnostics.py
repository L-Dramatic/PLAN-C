"""Field-paired ordering, masked local mass, and label-free shift evaluation."""
from common import *
from diagnosis import rank
from evaluate import compare,errors,deletion
from fractions import Fraction as F
from itertools import product

def ranks(v):
    order=sorted(range(len(v)),key=v.__getitem__)
    i=0
    z=[0]*len(v)
    while i<len(v):
        j=i+1
        while j<len(v) and v[order[j]]==v[order[i]]:j+=1
        for k in order[i:j]:z[k]=(i+1+j)/2
        i=j
    return z

def rho(x,y):
    if len(set(x))<2 or len(set(y))<2:return 'NA'
    a,b=ranks(x),ranks(y)
    mu=(len(a)+1)/2
    return sum((i-mu)*(j-mu) for i,j in zip(a,b))/math.sqrt(sum((i-mu)**2 for i in a)*sum((j-mu)**2 for j in b))

def byfield(xs):
    cells=defaultdict(list)
    for z in xs:cells[z['service'],z['pos']].append(z)
    return cells

def auc(xs,arm,layer,target,score,tables):
    meta=dict(arm=arm,layer=layer,target=target,score=score)
    def item(z):return dict(y=z['y'] if target=='state' else z[arm]['ok'],val=z[arm][score])
    valid=[]
    parts=[]
    dom=defaultdict(list)
    for (t,k),group in byfield(xs).items():
        res=rank(list(map(item,group)),'val')
        if not res['pairs']:continue
        d=t.split('_')[0]
        pos=sum(item(z)['y'] for z in group)
        parts.append(dict(**meta,domain=d,pos=pos,neg=len(group)-pos,**res))
        valid.extend(group)
        dom[d].append(F(2*res['win']+res['tie'],2*res['pairs']))
    tables['auc_cells'].extend(sorted(parts,key=lambda x:tuple(x.values())))
    c={k:sum(x[k] for x in parts) for k in ('win','tie','loss','pairs')}
    pooled=rank(list(map(item,xs)),'val')
    def counts(items):
        pos=sum(item(x)['y'] for x in items)
        return dict(n=len(items),pos=pos,neg=len(items)-pos,dialogs=len({z['id'] for z in items}))
    tables['auc'].append(dict(**meta,**counts(xs),**{'c_'+k:v for k,v in counts(valid).items()},
        fields=len(parts),domains=len(dom),**c,macro=float(mean(mean(x) for x in dom.values())) if dom else 'NA',
        weighted=ratio(2*c['win']+c['tie'],2*c['pairs']),**{'pool_'+k:v for k,v in pooled.items()}))

def order_changes(items,score):
    c=Counter(dict.fromkeys('ww wl lw ll tied tie_I tie_X tie_both'.split(),0))
    for group in byfield(items).values():
        for a,b in product([x for x in group if x['y']],[x for x in group if not x['y']]):
            l=a['I'][score]-b['I'][score]
            r=a['X'][score]-b['X'][score]
            if l==0 or r==0:
                c['tied']+=1
                c['tie_I']+=int(l==0)
                c['tie_X']+=int(r==0)
                c['tie_both']+=int(l==r==0)
            else:c[('w' if l>0 else 'l')+('w' if r>0 else 'l')]+=1
    return dict(c)

def ordering(data,tables):
    for a in ['I','N']:
        for k in ['s','m']:auc(data,a,'all','state',k,tables)
        for target in ['state','correct']:
            for k in ['g','m']:auc([x for x in data if x[a]['has']],a,'value',target,k,tables)
    for layer,xs in [('all',data),('X_null',[z for z in data if not z['X']['has']]),
                     ('lost',[z for z in data if z['I']['has'] and not z['X']['has']])]:
        scopes=defaultdict(list)
        for x in xs:
            for h in ['all','d_'+x['domain'],'s_'+x['service']+'.'+x['pos']]:scopes[h].append(x)
        for score in ['m','s']:
            auc(xs,'X',layer,'state',score,tables)
            if layer!='all':auc(xs,'I',layer,'state',score,tables)
            for h,items in sorted(scopes.items()):
                if len(items)<5:continue
                vals=[[z[a][score] for z in items] for a in ['I','X']]
                delta=[b-a for a,b in zip(*vals)]
                stats={}
                for n,t in zip(['I','X','delta'],[*vals,delta]):
                    stats.update({n+'_'+k:v for k,v in describe(t).items()})
                tables['shift_stats'].append(dict(layer=layer,score=score,scope=h,n=len(items),**stats,
                    up=sum(x>0 for x in delta),equal=delta.count(0),down=sum(x<0 for x in delta),
                    rho=rho(*vals) if h.startswith('s_') else 'NA',**order_changes(items,score)))

def local_mass(data,tables):
    tests=Counter()
    for z in data:
        for k,b in z['local']['tests'].items():tests[k]+=int(b)
    layers=dict(all=data,I_value=[x for x in data if x['I']['has']],I_keep=[x for x in data if x['I']['keep']],
        lost=[x for x in data if x['I']['has'] and not x['X']['has']],
        same=[x for x in data if x['I']['has'] and x['I']['value']==x['X']['value']],
        both_null=[x for x in data if not x['I']['has'] and not x['X']['has']])
    for layer,xs in layers.items():
        for metric in ('a','z','w','r','p','delta'):
            v=[x['local'][metric] for x in xs if metric in x['local']]
            above=sum(y>.01 for y in v)
            tables['mass'].append(dict(layer=layer,metric=metric,n=len(xs),valid=len(v),**describe(v),
                minimum=min(v,default='NA'),maximum=max(v,default='NA'),above=above,rate=ratio(above,len(v))))
    tests['unresolved']=sum('p' not in x['local'] for x in data)
    tests['bound_pass']=sum(z['local'].get('bound',False) for z in layers['I_keep'])
    tests['limit_pass']=sum(z['local'].get('limit',False) for z in layers['I_keep'])
    return dict(tests)

def shifts(rows,offsets,tables):
    for fold in (0,1):
        for score in ('m','s'):
            for k,v in sorted(offsets[str(fold)+score].items()):
                if k=='global':name=k
                else:
                    t,key=k.split('/',1)
                    name=t+'.'+'AB'[next(x['fields'] for x in rows if x['t']==t).index(key)]
                tables['offsets'].append(dict(test=fold,train=1-fold,score=score,cell=name,n=224 if name=='global' else 16,delta=v))
    for score in ('m','s'):
        for rule in ['orig','raw','global_shift','field_shift']:
            for fold in ['all','0','1']:
                items=[u for u in rows if fold=='all' or int(fold)==u['fold']]
                c=Counter()
                for u in items:
                    keys={k for k in u['fields'] if u['flags'][score][k][rule]}
                    g=u['gold'].keys()
                    o={k for k in u['fields'] if u['flags'][score][k]['orig']}
                    c.update(n=2,both=len(keys&o),opened=len(keys-o),closed=len(o-keys),neither=2-len(keys|o),
                        tp=len(keys&g),fp=len(keys-g),fn=len(g-keys),tn=2-len(keys|g),keys=int(keys==g),
                        no_X=len(keys-u['p']['X'].keys()),no_I=len(keys-u['p']['I'].keys()),
                        gained_keys=int(keys==g and o!=g),lost_keys=int(o==g and keys!=g),
                        fixed_fp=len((o-keys)-g),new_fn=len((o-keys)&g),new_fp=len((keys-o)-g),fixed_fn=len((keys-o)&g))
                tables['decisions'].append(dict(score=score,rule=rule,fold=fold,dialogs=len(items),**c,
                    same=c['both']+c['neither'],recover=ratio(c['both'],c['both']+c['closed']),
                    precision=ratio(c['tp'],c['tp']+c['fp']),recall=ratio(c['tp'],c['tp']+c['fn'])))
            for scope in ['all','empty','nonempty']:
                c=Counter()
                for u in rows:
                    g=u['gold']
                    if scope!='all' and bool(g)!=(scope=='nonempty'):continue
                    base=u['p']['I']
                    p={k:v for k,v in base.items() if u['flags'][score][k][rule]}
                    c.update(errors(p,g))
                    c.update(deletion(base,p,g))
                    c.update(compare(p,u['out']['I.g'],g))
                tables['dual'].append(dict(score=score,rule=rule,scope=scope,**c,net=c['left']-c['right']))
