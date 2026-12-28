"""Label-free playback. All predictions, including lexical controls, precede scoring."""
from base12 import *
from blind011 import replay,index,vocabulary,policies,second
from recover import walk
from protocol import prepare,languages,GROUPS
from core import parse
from controls import lex
from paths import spans
digits=dict(zip('zero one two three four five'.split(),'012345'))
def norm(s):return re.sub(r'\b(?:zero|one|two|three|four|five)\b',lambda m:digits[m[0]],s.lower())
def match(x,users):
    def split(s):return re.findall('[a-z]+|[0-9]+',norm(s))
    w=split(x)
    return bool(w) and any(line[i:i+len(w)]==w for line in map(split,users) for i in range(len(line)))
def flags(users):
    line=' '.join(users).casefold()
    return {name:bool(re.search(r'\b(?:'+p+r')\b',line)) for name,p in
        dict(zero='0|zero',digit='0',word='zero',bags='bags?|baggage|luggage|suitcases?').items()}
def mask(p,allowed):return {j:x for j,x in p.items() if j in allowed}
def lexical(q,layout,service,normalize=False):
    turns=[(a,norm(x) if normalize else x) for a,x in q['turns'] if a=='USER']
    vals=lex(dict(service=service,turns=turns),layout,'USER',True)
    return [j for j,k in zip('AB',layout[service]['fields']) if k in vals]
def role(V,Z,t):
    assert t in V|Z
    return 'shared' if t in V&Z else 'string' if t in V else 'null'
def detail(q,r,v,rev,layout,template,z):
    mode=q['mode']
    group='N' if mode in ['BA','AB'] else mode
    order=mode if group=='N' else mode[1]
    _,keys,spec=prepare(q,layout,group,template)
    ss=languages(keys,spec,group)[GROUPS[group].index(order)]
    words={w:parse(w[1:-1],spec) for w in ss}
    obj,sc,info,removed=walk(words,[keys[j] for j in order],r['path'],r['rows'],v,rev)
    assert not removed
    span=spans(words[b''.join(v[i] for i in r['path'][:-1])])
    fields={}
    for j in order:
        k=keys[j]
        d=sc[k]
        assert d['i']==z['pos'][j] and d['g']==z['g'][j] and obj.get(k)==z['p'].get(j)
        prefix,V,Z,tab=info[k]
        x,y,*_=sorted(tab,key=lambda a:(-tab[a],a))
        l,h=span[k]
        a,c=len(prefix),len(prefix)+len(v[x])
        assert a<=l<c and x==r['path'][d['i']] and x not in V&Z
        assert tab[x]-tab[y]==d['g'] and d['s']==(1 if j in z['p'] else -1)*z['g'][j]
        fields[j]=dict(d,nv=len(V),nz=len(Z),common=len(V&Z),top=role(V,Z,x),runner=role(V,Z,y),
            start=a<l,end=c>h,x=x,y=y,legal=[sorted(V),sorted(Z)])
    return fields
def transfer(cur,others):
    if not others:return None
    def avg(v):return math.fsum(v)/len(v)
    def scores(o,js):return [u[o]['sc'][j]['s'] for u in others for j in js]
    result={}
    for arm,sets in [('S',['AB']),('F',['A','B'])]:
        ds={}
        for js in sets:
            v,a=scores('V',js),scores('BA',js)
            d=avg([x-y for x,y in zip(v,a)])
            for j in js:ds[j]=dict(d=d,separate=avg(v)-avg(a))
        result[arm]=dict(offset=ds,p={j:x for j,x in cur['p'].items() if cur['sc'][j]['s']>T0[j]+ds[j]['d']})
    return result
def play(way):
    z=gate()
    reverse=way=='reverse'
    assert way in ['forward','reverse'] and digest(D/'allow.json')==z['allow']
    names=read(D/'allow.json')
    del names['forward' if reverse else 'reverse']
    allowed={str(S/n):n+' '+h for n,h in names.items()}
    with (D/(way+'.json')).open('xb') as fp,(D/(way+'.log')).open('x') as log:
        seen=guarded(allowed,log)
        for n,h in names.items():assert digest(S/n)==h
        v=vocabulary(S/'vocab')
        rev=index(v)
        plan,layout,template,ks=[read(S/n) for n in ['input','schema','template','keys']]
        old=read(S/way)['units']
        data={}
        total=Counter()
        assert len(plan)==698
        for i in sorted(range(len(plan)),reverse=reverse):
            q=plan[i]
            r=read(S/f'q{i:03}')
            assert q['key']==r['key'] and r['lock']==z['previous']['run']
            u=old[q['key']]
            k=ks[q['key']]
            t=u['service']
            o=q['mode'] if t==q['service'] else 'V'
            users=[x for a,x in q['turns'] if a=='USER']
            row=data.setdefault(k,dict(t=t,flags=flags(users),paths={}))
            assert o not in row['paths'] and row['flags']==flags(users)
            path=replay(q,r,v,rev,layout,template,reverse)
            total.update(path['cost'])
            p=path['p']
            preds=(second if reverse else policies)(t,o,p,path['g'],lexical(q,layout,q['service']),lexical(q,layout,t))
            assert dict(path,pred=preds)==u['paths'][o]
            sc=detail(q,r,v,rev,layout,template,path)
            if o in ['BA','V'] and t in variant:
                preds['LN']=mask(p,lexical(q,layout,q['service'],True))
                preds['LV']={j:x for j,x in p.items() if match(x,users)}
                if t==F:preds['ZL']=mask(p,(['A'] if row['flags']['zero'] else [])+['B']*('B' in preds['L4']))
            row['paths'][o]=dict(path,sc=sc,pred=preds)
        assert total==z['previous']['cost']
        for temp,k in ks.items():
            paths=data[k]['paths']
            if 'IA' in paths:
                a,c=paths['IA'],paths['IB']
                p=a['p']|c['p']
                g=a['g']|c['g']
                paths['I']=dict(p=p,g=g,pred=policies(data[k]['t'],'I',p,g,[],[]),
                    cost={j:a['cost'][j]+c['cost'][j] for j in a['cost']})
                assert paths['I']==old[temp]['paths']['I']
            assert paths.keys()==old[temp]['paths'].keys()
        for t in variant:
            folds=fold(k for k,u in data.items() if u['t']==t)
            for k in sorted(folds,reverse=reverse):
                x=data[k]
                x['fold']=folds[k]
                paths=x['paths']
                v5=paths['V']
                others=[data[w]['paths'] for w in sorted(folds) if folds[w]!=folds[k]]
                shift=transfer(v5,others)
                x['shift']={m:d['offset'] for m,d in shift.items()}
                orig=paths['BA']['pred']['C']
                v5['pred'].update(R=orig,M=mask(v5['p'],orig),**{m:d['p'] for m,d in shift.items()})
        assert seen==allowed.keys()
        fp.write(json.dumps(data,sort_keys=True,allow_nan=False).encode())
        print(len(data),len(plan),len(seen),total)
if __name__=='__main__':
    assert __debug__
    play(sys.argv[1])
