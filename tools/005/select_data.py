"""005 local, streaming, before model work. Never deploy to inference."""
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
def select(w,single):
    src=w/'source'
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
    selected=[]
    gold={}
    folds=Counter()
    groups=Counter()
    pools=defaultdict(list)
    for k,rows in sorted(private.items()):
        r,g=rows[0]
        t=r['service']
        z=stats[t]
        if any(a['answer']!=g['answer'] or a['default']!=g['default'] for _,a in rows):
            z['duplicate_conflict']+=len(rows)
            continue
        z['duplicate']+=len(rows)-1
        z['pool']+=1
        z['filled_pool']+=bool(g['default'])
        shape=''.join(x for x,name in zip('AB',visible[t]['fields']) if name in g['answer']) or 'empty'
        z['pool_'+shape]+=1
        f=digest([t,visible[t]['method'],[[u,' '.join(v.casefold().split())] for u,v in r['turns']]])
        folds[f]+=1
        pools[t].append((k,f))
        if z['selected']<16:
            z['selected']+=1
            z['sel_'+shape]+=1
            z['filled_sel']+=bool(g['default'])
            groups[f]+=1
            selected.append(r)
            gold[k]=g
    domains=Counter()
    nonempty=Counter()
    for t,z in stats.items():
        domain=t.split('_')[0]
        domains[domain]+=z['selected']
        nonempty[domain]+=z['selected']-z['sel_empty']
        assert z['consistent']==z['pool']+z['duplicate']+z['duplicate_conflict']
        assert sum(z[k] for k in 'empty multi dontcare ambiguous unmapped not_list nonstring call_missing call_extra call_diff consistent'.split())==z['active']
    passed=len(selected)>=80 and sum(x>=8 for x in domains.values())>=4 and sum(nonempty.values())>=24 and sum(x>0 for x in nonempty.values())>=3 and len(selected)-sum(nonempty.values())>=16
    result=dict(single=single,total=total,stats=stats,domains=domains,nonempty=nonempty,pool_fold_excess=sum(folds.values())-len(folds),
        selected_fold_excess=len(selected)-len(groups),passed=passed)
    for path,obj in [('run/input.json',selected),('run/schema.json',visible),('answers/gold.json',gold),('answers/pool.json',pools),('evidence/selection.json',result)]:
        with (w/path).open('x',encoding='utf8') as h:json.dump(obj,h,ensure_ascii=False)
    print(total,len(selected),domains,nonempty,passed)
if __name__=='__main__':
    assert sys.argv[2] in ['single','one_target']
    select(Path(sys.argv[1]),sys.argv[2]=='single')
