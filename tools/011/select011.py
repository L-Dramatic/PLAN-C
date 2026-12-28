from fixed import *
from sample009 import projection,digest as compact
import secrets,shutil
def schemas():
    ds=read(Q/'dev/schema.json')
    vs=read(Q/'sgd_x/data/v5/dev/schema.json')
    assert len(ds)==len(vs)
    train=read(A/'source/train/schema.json')
    assert not set(primary)&{s['service_name'] for s in train}
    layout={}
    defaults={}
    for t,(method,*names) in original.items():
        i,=[i for i,x in enumerate(ds) if x['service_name']==t]
        s=ds[i]
        m,=[m for m,x in enumerate(s['intents']) if x['name']==method]
        indexes=[next(j for j,x in enumerate(s['slots']) if x['name']==k) for k in names]
        for data in ([ds,vs] if t in variant else [ds]):
            service=data[i]
            intent=service['intents'][m]
            slots=[service['slots'][j] for j in indexes]
            name=service['service_name']
            assert [name,intent['name'],*[x['name'] for x in slots]]==([t,*original[t]] if data is ds else variant[t])
            fields={}
            for k,x in zip(names,slots):
                key=x['name']
                assert key in intent['optional_slots'] and x['is_categorical'] and all(type(v)==str for v in x['possible_values'])
                assert x['possible_values']==s['slots'][indexes[names.index(k)]]['possible_values']
                fields[key]=dict(type='string',enum=x['possible_values'],description=x['description'])
            layout[name]=dict(method=intent['name'],fields=fields)
            if data is ds:defaults[t]={k:intent['optional_slots'][k] for k in names}
    for t,old,j,default,values in [('Flights_3','Flights_1','seating_class','Economy',['Economy','Premium Economy','Business','First Class']),
            ('Hotels_4','Hotels_1','star_rating','dontcare',list('12345'))]:
        y,=[x for x in train if x['service_name']==old]
        m,=[x for x in y['intents'] if x['name']==original[t][0]]
        field,=[x for x in y['slots'] if x['name']==j]
        key=original[t][2]
        assert m['optional_slots'][j]==defaults[t][key]==default and field['possible_values']==layout[t]['fields'][key]['enum']==values
    return layout,defaults

def hashes(t,turns):
    a=[t,original[t][0]]
    norm=[[s,' '.join(u.casefold().split())] for s,u in turns]
    return compact(a+[turns]),compact(a+[norm]),compact(norm)
def rank(k):return sha(('PLAN-C-011|'+k).encode('ascii'))
def duplicate(values,seen):
    return [int(x in seen[i]) for i,x in enumerate(values)]
def add(values,seen):
    for x,s in zip(values,seen):s.add(x)
def tasks(t):
    if t in primary:return [(0,'BA'),(1,'IA'),(1,'IB'),(2,'V'),(3,'AB')]
    return [(4,'BA'),(4,'V')] if t=='Hotels_1' else [(4,'BA')]
def checkfreeze():
    lock=read(D/'freeze.json')
    assert digest(Z/'schema.json')==lock['schema'] and digest(Z/'template.json')==lock['template']
    for n,h in lock['code'].items():assert digest(here/n)==h
    assert time.time()<lock['clock']['stop']
def select():
    checkfreeze()
    layout,defaults=schemas()
    assert layout==read(Z/'schema.json')
    old=[set() for _ in range(3)]
    hist=read(K/'private/inventory.json')
    assert digest(K/'private/inventory.json')==read(Path('reports/010/lock.json'))['inventory']
    for n,p in [('005',A/'run/input.json'),('007',C/'run/input.json'),('009',J/'private/input.json')]:
        data=read(p)
        assert len(data)==len(hist[n])
        for x in data:
            k=x['key']
            t,fold=hist[n][k]
            turns=[[s,' '.join(u.casefold().split())] for s,u in x['turns']]
            assert fold==compact([t,read(A/'run/schema.json')[t]['method'],turns]) and x['service']==t
            add([k,fold,compact(turns)],old)
    assert len(old[0])==476
    stats={t:Counter() for t in original}
    eligible=[]
    total=0
    for num in range(1,21):
        for ix,d in enumerate(read(Q/f'dev/dialogues_{num:03}.json')):
            total+=1
            for t in original:
                if t in d['services']:stats[t]['contains']+=1
            if len(d['services'])!=1 or d['services'][0] not in original:continue
            t=d['services'][0]
            z=stats[t]
            z['single']+=1
            turns=d['turns']
            for j,x in enumerate(turns):
                if x['speaker']!='SYSTEM':continue
                calls=[r for r in x['frames'] if r.get('service_call')]
                if calls:break
            else:continue
            z['first']+=1
            if len(calls)!=1:continue
            z['unique_call']+=1
            call=calls[0]['service_call']
            if calls[0]['service']!=t or call['method']!=original[t][0]:continue
            z['method']+=1
            if not j or turns[j-1]['speaker']!='USER':continue
            z['user']+=1
            frames=[r for r in turns[j-1]['frames'] if r['service']==t]
            if len(frames)!=1 or frames[0]['state']['active_intent']!=original[t][0]:continue
            z['active']+=1
            try:y,added=projection(frames[0]['state']['slot_values'],call['parameters'],layout[t]['fields'],defaults[t])
            except ValueError as exc:
                z[str(exc)]+=1
                continue
            z['consistent']+=1
            shown=[[u['speaker'],u['utterance']] for u in turns[:j]]
            hashes0=hashes(t,shown)
            flags=duplicate(hashes0,old)
            for label,flag in zip(['old','fold_old','text_old'],flags):z[label]+=flag
            if any(flags):
                z['prior']+=1
                continue
            k=hashes0[0]
            source=['dev',num,ix,j]
            truth=dict(answer=y,added=added,source=source,explicit=[v for v in y if y[v].casefold()==defaults[t][v].casefold()])
            eligible.append(((list(original).index(t),rank(k),k,source),hashes0,t,shown,truth))
    assert total==2482
    seen=[set() for _ in range(3)]
    selected={}
    gold={}
    for _,key,t,turns,y in sorted(eligible,key=lambda x:x[0]):
        flags=duplicate(key,seen)
        for lab,flag in zip(['exact','fold','text'],flags):stats[t][lab]+=flag
        if any(flags):
            stats[t]['repeat']+=1
            continue
        add(key,seen)
        k=key[0]
        selected[k]=dict(service=t,turns=turns,key=secrets.token_hex(16))
        gold[k]=y
        stats[t]['selected']+=1
    put(V/'gold.json',gold)
    put(V/'stats.json',stats)
    put(V/'mapping.json',selected)
    keys=sorted(selected,key=lambda k:(list(original).index(selected[k]['service']),k))
    plan=[]
    for stage in range(5):
        for k in keys:
            row=selected[k]
            for level,mode in tasks(row['service']):
                if level==stage:
                    name=variant[row['service']][0] if mode=='V' else row['service']
                    plan.append(dict(row,service=name,mode='BA' if mode=='V' else mode))
    assert len(keys)<=194 and len(plan)<=713 and len({r['key'] for r in plan})==len(keys)
    put(Z/'input.json',plan)
    put(D/'sample.json',dict(at=now(),total=total,n=len(keys),paths=len(plan),files={str(p.relative_to(W).as_posix()):digest(p) for p in
        [V/'gold.json',V/'stats.json',V/'mapping.json',Z/'input.json',R/'sources.csv']},freeze=digest(D/'freeze.json')))
    print(total,len(keys),len(plan),[(t,stats[t]['method'],stats[t]['selected']) for t in original])
    assert all(stats[t]['method']==bounds[t] for t in original),'audit upper counts'
if __name__=='__main__':
    assert __debug__
    if sys.argv[1]=='schema':put(Z/'schema.json',schemas()[0])
    else:select()
