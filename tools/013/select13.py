"""Controller sees full source files. Never project a reserved or rejected conversation."""
from base13 import *
from control13 import inputs,schemas,source
import secrets
sys.path.insert(0,str(Path('tools/009').resolve()))
from sample009 import projection
def catalog():
    out={}
    for s in read(src/'train/schema.json'):
        slots={x['name']:x for x in s['slots'] if x['is_categorical'] is True}
        for m in s['intents']:
            fields={k:field(slots[k]['possible_values'],d) for k,d in m['optional_slots'].items() if k in slots}
            if fields:out[s['service_name'],m['name']]=fields
    return out
def first(d,catalog,c):
    c['total']+=1
    if len(d['services'])!=1:return
    s=d['services'][0]
    c['single']+=1
    turns=d['turns']
    for i,u in enumerate(turns):
        if u['speaker']=='SYSTEM':
            calls=[x for x in u['frames'] if x.get('service_call')]
            if calls:break
    else:return
    c['first']+=1
    if len(calls)!=1:return
    c['unique']+=1
    if calls[0]['service']!=s:return
    c['service']+=1
    call=calls[0]['service_call']
    m=call.get('method')
    if (s,m) not in catalog:return
    c['method']+=1
    if i==0 or turns[i-1]['speaker']!='USER':return
    c['user']+=1
    frames=[x for x in turns[i-1]['frames'] if x['service']==s]
    if len(frames)!=1:return
    c['frame']+=1
    fr=frames[0]
    if fr.get('state',{}).get('active_intent')!=m:return
    c['active']+=1
    prefix=[[x['speaker'],x['utterance']] for x in turns[:i]]
    return s,m,prefix,fr,call,i
def project(fr,call,spec):
    state=fr.get('state',{}).get('slot_values')
    params=call.get('parameters')
    result={}
    for j,info in spec.items():
        try:
            if not isinstance(state,dict):raise ValueError('invalid_state')
            if not isinstance(params,dict):raise ValueError('invalid_parameters')
            if j not in state and j in params and not isinstance(info['default'],str):raise ValueError('call_extra')
            y,added=projection(state,params,{j:{'enum':info['values']}},{j:info['default']})
            result[j]=dict(y=y.get(j),added=bool(added),status='ok')
        except ValueError as ex:result[j]=dict(status=str(ex))
    return result
def choose(key,old,loc,avail,seen,s,m,counts):
    flags=[v in u for v,u in zip(key,old)]+[loc in avail]
    for n,x in zip(['exact','normalized','text','source'],flags):counts['old_'+n]+=int(x)
    if loc in avail:assert avail[loc]==key[0]
    if any(flags):
        counts['prior']+=1
        return 'prior'
    if key[2] in seen:
        counts['repeat']+=1
        counts['conflict']+=int(seen[key[2]][0]!=s)
        return 'repeat'
    seen[key[2]]=s,m
    if reserve(key[2]):
        counts['reserve']+=1
        return 'reserve'
    counts['explore']+=1
    return 'explore'
def select():
    lock=gate()
    assert source()['manifest']==lock['source']['manifest']
    assert sha(Path('tools/009/sample009.py').read_bytes().replace(b'\r\n',b'\n'))==lock['projection']
    cat=catalog()
    old,locs=inputs()
    defs=schemas()
    dev=read(L/'vault/mapping.json')
    original=read(P/'freeze.json')['original']
    public={}
    vault={}
    def insert(row,turns):
        opaque=secrets.token_hex(20)
        assert opaque not in vault
        vault[opaque]=row
        public[opaque]=dict(users=[u for a,u in turns if a=='USER'],values=[x['values'] for x in row['fields'].values()])
        row['order']=list(row['fields'])
    for k,r in dev.items():
        s=r['service']
        if s in prior:insert(dict(pool='old',s=s,m=original[s][0],fields=defs[s],key=k),r['turns'])
    c=Counter()
    seen={}
    held=[]
    funnel={x:Counter() for x in cat}
    for num in range(1,128):
        assert time.time()<lock['stop']
        for ix,d in enumerate(read(src/f'train/dialogues_{num:03}.json')):
            candidate=first(d,cat,c)
            if not candidate:continue
            s,m,turns,fr,call,i=candidate
            f=funnel[s,m]
            f['active']+=1
            ks=hashes(s,m,turns)
            why=choose(ks,old,(num,ix),locs,seen,s,m,c)
            if why=='reserve':
                held.append(ks[2])
                continue
            if why!='explore':
                f[why]+=1
                continue
            spec=cat[s,m]
            labels=project(fr,call,spec)
            cnt=sum(v['status']=='ok' for v in labels.values())
            f.update(explore=1,complete=int(cnt==len(spec)),valid=cnt,fields=len(spec))
            acts=fr.get('actions')
            insert(dict(pool='train',s=s,m=m,fields=spec,key=ks[2],source=[num,ix,i],labels=labels,
                systems=[u for a,u in turns if a=='SYSTEM'],acts=None if not isinstance(acts,list) else [a.get('act') for a in acts]),turns)
    assert c['active']==c['prior']+c['repeat']+c['reserve']+c['explore']
    assert not set(held)&{v['key'] for v in vault.values()}
    assert len(vault)==147+c['explore']
    paths={S/'allowed.json':public,V/'rows.json':vault,V/'reserve.json':held,
        V/'catalog.json':[dict(s=s,m=m,fields=z,funnel=funnel[s,m]) for (s,m),z in cat.items()]}
    for p,x in paths.items():put(p,x)
    put(D/'selection.json',dict(at=now(),freeze=digest(D/'freeze.json'),funnel=c,
        hashes={p.relative_to(W).as_posix():digest(p) for p in paths}))
    print(c,len(vault))
if __name__=='__main__':select()
