from core import *
GROUPS={'P':ORD,'Q':['AB','BA'],'N':['AB','BA'],'IA':['A'],'IB':['B']}
def prepare(row,schema,group,template):
    service=row['service']
    m=schema[service]['method']
    orig=schema[service]['fields']
    keys=dict(zip('AB',orig,strict=True))
    nullable=group in ('N','IA','IB')
    props={}
    labels='AB' if len(group)==1 else group[1]
    if group=='P':
        keys['R']='intent'
        props['intent']=dict(type='string',enum=[m],description=template['intent'])
    for x in labels:
        k=keys[x]
        p=orig[k]
        props[k]=dict(type=['string','null'] if nullable else 'string',
                      enum=p['enum']+([None] if nullable else []),description=p['description'])
    required=list(props) if nullable else ['intent'] if group=='P' else []
    spec=dict(type='object',properties=props,required=required,additionalProperties=False)
    tool=dict(type='function',function=dict(name='record_constraints',description=template['function'],parameters=spec))
    head=template['head'].replace(' S / M ',f' {service} / {m} ').replace('MODE',template['null' if nullable else 'omit'])
    user=head+'\n'+'\n'.join(s+': '+u for s,u in row['turns'])
    assert len(head.splitlines())==3 and row['turns'][-1][0]=='USER'
    return dict(user=user,tool=tool),keys,spec
def serial(obj,keys,o):
    return (' '+json.dumps({keys[x]:obj[keys[x]] for x in o if keys[x] in obj})+'}').encode()
def languages(keys,s,group):
    skip=object()
    props=s['properties']
    objs=[{k:v for k,v in zip(props,values) if v is not skip}
          for values in itertools.product(*(p['enum']+([] if k in s['required'] else [skip]) for k,p in props.items()))]
    n=len(objs)
    arms=[{serial(a,keys,o) for a in objs} for o in GROUPS[group]]
    assert all(len(ss)==n for ss in arms)
    if group in ('P','Q'):
        arms.append(set.union(*arms))
        a,b=[len(props[keys[x]]['enum']) for x in 'AB']
        assert n==(1+a)*(1+b)
        assert len(arms[-1])==(1+2*a+2*b+6*a*b if group=='P' else 1+a+b+2*a*b)
    for ss in arms:
        assert len({tuple(sorted(parse(b[1:-1],s).items())) for b in ss})==n
    return arms
def normalized(b,s):
    assert b[:1]==b' ' and b[-1:]==b'}'
    a=parse(b[1:-1],s)
    a.pop('intent',None)
    return {k:v for k,v in a.items() if v is not None}
