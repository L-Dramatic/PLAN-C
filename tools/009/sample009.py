"""009 local, streaming, before model work. Never deploy to inference."""
from pathlib import Path
import hashlib,json,sys,itertools
from collections import Counter,defaultdict
TARGETS={
'Buses_2':('FindBus','fare_type','group_size'),
'Flights_1':('SearchOnewayFlight','refundable','seating_class'),
'Homes_1':('FindApartment','furnished','pets_allowed'),
'Hotels_1':('SearchHotel','has_wifi','star_rating'),
'Hotels_2':('SearchHouse','has_laundry_service','number_of_adults'),
'Hotels_3':('SearchHotel','number_of_rooms','pets_welcome'),
'Restaurants_1':('FindRestaurants','price_range','has_live_music'),
'Travel_1':('FindAttractions','free_entry','good_for_kids')}
def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def canon(x,values):
    if not isinstance(x,str):raise ValueError('nonstring')
    s=x.strip().casefold()
    if s=='dontcare':raise ValueError('dontcare')
    hits=[v for v in values if v.casefold().strip()==s]
    if not hits:raise ValueError('unmapped')
    if len(hits)!=1:raise ValueError('ambiguous')
    return hits[0]
def projection(state,params,spec,defaults):
    out={}
    added=[]
    for k,p in spec.items():
        if k in state:
            vals=state[k]
            if not isinstance(vals,list):raise ValueError('not_list')
            if len(vals)==0:raise ValueError('empty')
            if len(vals)>1:raise ValueError('multi')
            out[k]=canon(vals[0],p['enum'])
    for k,p in spec.items():
        if k not in params:
            if k in out:raise ValueError('call_missing')
        elif k not in out:
            if not isinstance(params[k],str) or params[k].strip().casefold()!=defaults[k].strip().casefold():
                raise ValueError('call_extra')
            added.append(k)
        else:
            try:v=canon(params[k],p['enum'])
            except ValueError:raise ValueError('call_diff')
            if v!=out[k]:raise ValueError('call_diff')
    return out,added
def select(w,previous,seven):
    single=True
    src=previous/'source'
    def read(n):return json.loads((src/n).read_bytes())
    manifest=read('manifest.json')
    assert len(manifest)==130
    for n,size,blob,h in manifest:
        b=(src/n).read_bytes()
        assert size==len(b) and hashlib.sha256(b).hexdigest()==h
    schema={s['service_name']:s for s in read('train/schema.json')}
    defs={}
    visible={}
    for t,(method,a,b) in TARGETS.items():
        service=schema[t]
        intent,=[x for x in service['intents'] if x['name']==method]
        defs[t]=intent['optional_slots']
        fields={}
        for k in [a,b]:
            x,=[x for x in service['slots'] if x['name']==k]
            assert k in defs[t] and x['is_categorical'] and all(isinstance(v,str) for v in x['possible_values'])
            fields[k]=dict(type='string',enum=x['possible_values'],description=x['description'])
        visible[t]=dict(method=method,fields=fields)
    stats={s:Counter() for s in TARGETS}
    private=defaultdict(list)
    total=0
    for num in range(1,128):
        for ix,d in enumerate(read(f'train/dialogues_{num:03}.json')):
            total+=1
            services=d['services']
            match=set(services)&TARGETS.keys()
            for t in match:stats[t]['contains']+=1
            if len(match)!=1 or (single and len(services)!=1):continue
            t,=match
            z=stats[t]
            z['scope']+=1
            turns=d['turns']
            for j,y in enumerate(turns):
                if y['speaker']!='SYSTEM':continue
                calls=[f for f in y['frames'] if f.get('service_call')]
                if calls:break
            else:continue
            z['first']+=1
            if len(calls)!=1:continue
            z['unique_call']+=1
            method=TARGETS[t][0]
            call=calls[0]['service_call']
            if calls[0]['service']!=t or call['method']!=method:continue
            z['method']+=1
            if not j or turns[j-1]['speaker']!='USER':continue
            z['user']+=1
            frames=[f for f in turns[j-1]['frames'] if f['service']==t]
            if len(frames)!=1 or frames[0]['state']['active_intent']!=method:continue
            z['active']+=1
            try:
                answer,default=projection(frames[0]['state']['slot_values'],call['parameters'],visible[t]['fields'],defs[t])
            except ValueError as exc:
                z[str(exc)]+=1
                continue
            z['consistent']+=1
            z['filled_raw']+=bool(default)
            turns_in=[[r['speaker'],r['utterance']] for r in turns[:j]]
            key=digest([t,method,turns_in])
            private[key].append((dict(key=key,service=t,turns=turns_in),
                dict(answer=answer,default=default,source=[num,ix,j])))
    assert single and visible==json.loads((previous/'run/schema.json').read_bytes())
    assert (w/'private/fitted.json').exists()
    eligible={}
    old={}
    for k,items in sorted(private.items()):
        r,g=items[0]
        t=r['service']
        z=stats[t]
        if any(a['answer']!=g['answer'] or a['default']!=g['default'] for _,a in items):
            z['duplicate_conflict']+=len(items)
            continue
        z['duplicate']+=len(items)-1
        z['pool']+=1
        fold=digest([t,visible[t]['method'],[[u,' '.join(v.casefold().split())] for u,v in r['turns']]])
        eligible[k]=(r,g,fold)
        if z['pool']<=16:old[k]=(r,g,fold)
    assert len(eligible)==1246 and len(old)==112 and not stats['Travel_1']['pool']
    assert [r for r,_,_ in old.values()]==json.loads((previous/'run/input.json').read_bytes())
    assert (w/'private/fit_lock.json').is_file()
    oldsrc={tuple(g['source'][:2]) for _,g,_ in old.values()}
    oldfold={f for _,_,f in old.values()}
    selected={}
    used=set()
    for k in sorted(eligible,key=priority):
        r,g,f=eligible[k]
        z=stats[r['service']]
        if k in old:z['old']+=1
        elif tuple(g['source'][:2]) in oldsrc:z['source_old']+=1
        elif f in oldfold:z['fold_old']+=1
        elif z['new']==32:z['cap']+=1
        elif not distinct(used,f):z['same_fold']+=1
        else:
            selected[k]=r,g
            z['new']+=1
    assert len(selected)==len(used)==len({tuple(g['source'][:2]) for r,g in selected.values()})==224
    assert not selected.keys()&old.keys() and not used&oldfold
    assert all(stats[t]['new']==32 for t in visible if t!='Travel_1')
    result=[selected[k][0] for k in sorted(selected)]
    assert result==json.loads((seven/'run/input.json').read_bytes())
    prev=set(old)|set(selected)
    assert len(prev)==336
    sources={tuple(eligible[k][1]['source'][:2]) for k in prev}
    folds={eligible[k][2] for k in prev}
    assert len(sources)==len(folds)==336
    taken=set()
    used=set()
    new={}
    for k in sorted(eligible,key=lambda k:(hashlib.sha256(('PLAN-C-009|'+k).encode('ascii')).hexdigest(),k)):
        r,g,f=eligible[k]
        z=stats[r['service']]
        loc=tuple(g['source'][:2])
        if k in prev:z['prior']+=1
        elif loc in sources or f in folds:z['overlap']+=1
        elif z['selected']==20:z['cap9']+=1
        elif loc in taken or f in used:z['repeat']+=1
        else:
            taken.add(loc)
            used.add(f)
            new[k]=r,g
            z['selected']+=1
    assert len(new)==len(used)==len(taken)==140 and not (new.keys()&prev or used&folds or taken&sources)
    assert all(z['selected']==20 for t,z in stats.items() if t!='Travel_1')
    result=[new[k][0] for k in sorted(new)]
    gold={k:new[k][1] for k in sorted(new)}
    import secrets
    ids={k:secrets.token_hex(16) for k in sorted(new)}
    assert len(set(ids.values()))==140
    local=result
    result=[dict(r,key=ids[r['key']]) for r in local]
    import csv
    fields='contains scope first unique_call method user active consistent duplicate duplicate_conflict pool old source_old fold_old same_fold cap new prior overlap cap9 repeat selected'.split()
    with (w/'public/reports/009/funnel.csv').open('x',newline='') as h:
        wr=csv.writer(h,lineterminator='\n')
        wr.writerow(['service',*fields])
        for t,z in sorted(stats.items()):wr.writerow([t,*[z[x] for x in fields]])
    stamp={}
    for p,x in [('run/input.json',result),('run/schema.json',{t:v for t,v in visible.items() if t!='Travel_1'}),
                ('private/input.json',local),('private/gold.json',gold)]:
        b=json.dumps(x,ensure_ascii=False).encode()
        with (w/p).open('xb') as h:h.write(b)
        stamp[p]=hashlib.sha256(b).hexdigest()
    with (w/'private/sample.json').open('x') as h:json.dump(stamp,h)
    print(len(result),len(eligible),len(used))

def priority(k):
    return hashlib.sha256(('PLAN-C-007|'+k).encode('ascii')).hexdigest(),k

def distinct(seen,f):
    if f in seen:return False
    seen.add(f)
    return True

if __name__=='__main__':
    assert __debug__
    select(*map(Path,sys.argv[1:]))
