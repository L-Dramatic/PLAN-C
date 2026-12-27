"""Compare suffix-slice enumeration with byte trie and per-field reachability."""
from common import *
from rebuild import reconstruct
from boundary import replay,contrast,offset

def language(q,layout,template,j):
    _,keys,s=prepare(q,layout,j,template)
    langs=languages(keys,s,j)
    lang=langs[-1]
    fields=[keys[x] for x in ('BA' if j=='N' else j[1])]
    candidates={w:parse(w[1:-1],s) for w in lang}
    assert all(list(o)==fields and w==b' '+json.dumps(o).encode()+b'}' for w,o in candidates.items())
    return candidates,fields,s,langs

def trie(words,fields):
    root={}
    for word,obj in words.items():
        node=root
        for c in word:
            node=node.setdefault(c,{})
            tag=node.setdefault(-1,{k:0 for k in fields})
            for k in fields:tag[k]|=1 if obj[k] is None else 2
        node[-2]=True
    return root

def walk(words,fields,path,raw,v,rev,forced=None,trace=None,union=None):
    assert path[-1]==EOS and EOS not in path[:-1] and len(raw)==len(path)
    node=trie(words,fields)
    n=0
    score={}
    b=b''
    info={}
    removed=0
    for i,(t,tab) in enumerate(zip(path,raw,strict=True)):
        assert len(b)==n
        vals={int(k):x for k,x in tab.items()}
        assert len(vals)==len(tab) and all(math.isfinite(x) for x in vals.values())
        def slices(strings):
            ids=set()
            for word in strings:
                if not word.startswith(b):continue
                if word==b:ids.add(EOS)
                stop=forced if forced is not None and n<forced else len(word)
                for j in range(n+1,stop+1):
                    z=rev.get(word[n:j])
                    if z is not None:ids.add(z)
            return ids
        legal=slices(words)
        assert vals.keys()==(slices(union) if union else legal)
        removed+=len(vals)-len(legal)
        # Independently enumerate outgoing ordinary tokens by descending actual bytes.
        stack=[(node,b'')]
        tags={}
        if -2 in node:tags[EOS]=node[-1]
        while stack:
            cur,w=stack.pop()
            for c,child in cur.items():
                if c<0:continue
                z=w+bytes([c])
                if forced is not None and n<forced<n+len(z):continue
                if z in rev:tags[rev[z]]=child[-1]
                stack.append((child,z))
        assert tags.keys()==legal and legal
        order=sorted(legal,key=lambda a:(-vals[a],a))
        assert order[0]==t==max(tags,key=lambda u:(vals[u],-u))
        gap=vals[t]-vals[order[1]] if len(order)>1 else None
        if trace is not None:
            sig,size,delta=trace[i][1:]
            assert size==len(legal) and gap==delta and sig==sha(json.dumps(sorted(legal)).encode())
        for k in fields:
            V=slices(w for w,o in words.items() if o[k] is not None)
            Z=slices(w for w,o in words.items() if o[k] is None)
            assert V|Z==legal
            assert V=={u for u in tags if tags[u][k]&2} and Z=={u for u in tags if tags[u][k]&1}
            if k in score:
                assert bool(V)!=bool(Z) and score[k]['has']==bool(V)
                continue
            assert V and Z
            if t in V&Z:continue
            assert gap is not None and t!=EOS
            has=t in V
            a,z=[next(x for x in order if x in side) for side in (V,Z)]
            m=vals[a]-vals[z]
            assert m==max(vals[x] for x in tags if tags[x][k]&2)-max(vals[x] for x in tags if tags[x][k]&1)
            assert gap==vals[t]-max(vals[x] for x in tags if x!=t)
            assert m>=0 if has else m<=0
            score[k]=dict(i=i,p=n,g=gap,s=gap if has else -gap,m=m,has=has,
                overlap=bool(V&Z),shared=(z if has else a) in V&Z,tie=gap==0,mtie=m==0)
            info[k]=(b,V,Z,{x:vals[x] for x in legal})
        if t!=EOS:
            for c in v[t]:node=node[c]
            b+=v[t]
            n+=len(v[t])
    assert b in words and set(score)==set(fields)
    obj={k:y for k,y in words[b].items() if y is not None}
    assert all(score[k]['has']==(k in obj) for k in fields)
    return obj,score,info,removed

def mass(tab,groups):
    top=max(tab.values())
    ex={k:math.exp(x-top) for k,x in tab.items()}
    total=math.fsum(ex.values())
    a=[math.fsum(ex[k] for k in ss)/total for ss in groups]
    # A second route normalizes log-sum-exp for each disjoint class.
    def lse(ss):
        m=max(tab[k] for k in ss)
        return m+math.log(sum(math.exp(tab[k]-m) for k in sorted(ss)))
    b=[math.exp(lse(ss)-lse(tab)) for ss in groups]
    assert abs(sum(a)-1)<1e-12 and abs(sum(b)-1)<1e-12
    assert all(abs(x-y)<1e-12 for x,y in zip(a,b))
    return a,b

def local(original,forced,o,x,base,alt,d,rev,tau):
    b,V,Z,tab=original
    after,U,Y,sub=forced
    space=rev[b' ']
    changes=contrast(base,alt)
    tests=dict(byte=len(b)==d-1,first=changes['first']==o['i'],winner=changes['split']==o['i'],
        unique=set(map(int,alt['rows'][o['i']]))=={space},step=x['i']==o['i']+1,
        prefix=after==b+b' ',partition=V&Z=={space} and bool(V-Z) and bool(Z-V),disjoint=not U&Y)
    if not all(tests.values()):return dict(tests=tests)
    (a,z,w),(a2,z2,w2)=mass(tab,[V-Z,Z-V,V&Z])
    (r,q),(r2,q2)=mass(sub,[U,Y])
    p=a+w*r
    assert abs(p+z+w*q-1)<=1e-12 and abs(p-(a2+w2*r2))<=1e-12
    assert abs(z+w*q-(z2+w2*q2))<=1e-12
    keep=o['has'] and o['g']>tau
    e=math.exp(-o['g'])
    return dict(tests=tests,a=a,z=z,w=w,r=r,p=p,delta=p-r,
        bound=not keep or w<=e/(1+e)+1e-12,limit=not keep or w<0.001377)

def unit(q,rec,layout,template,ref,v,rev,tau,old):
    t=q['service']
    fields=list(layout[t]['fields'])
    assert len(fields)==2 and rec['key']==q['key']
    l4=lex(q,layout,'USER',True)
    assert l4==lexical(q['turns'],layout[t]['fields'])
    p={'N':{},'I':{}}
    scores={'N':{},'I':{}}
    if not old:p['X'],scores['X']={},{}
    cost=defaultdict(Counter)
    diag={}
    assert set(rec['groups'])==({'P','Q','N','IA','IB'} if old else {'N','IA','IB'})
    for j in ['N','IA','IB']:
        words,keys,s,langs=language(q,layout,template,j)
        part=rec['groups'][j]
        length=rec['prompt'][j][2]
        if old:
            assert part['prompt']==rec['prompt'][j]
            assert reconstruct(q,part,layout,v,rev,j,template)==ref['groups'][j]
            path=part['paths'][-1]
            tab={tuple(h):z for h,z,_ in part['rows']}
            paths={j:dict(path=path,rows=[tab[tuple(path[:i])] for i in range(len(path))])}
        else:
            paths=part['paths']
            assert set(paths)==({'N-BA'} if j=='N' else {j,'BA_I_'+j[1]})
        both={}
        for name,z in paths.items():
            path=z['path']
            tag='N' if j=='N' else 'X' if name.startswith('BA_I_') else 'I'
            bound=offset(words) if tag=='X' else None
            obj,score,hist,removed=walk(words,keys,path,z['rows'],v,rev,bound,
                part['traces'][-1] if old else None,set.union(*langs) if old and j=='N' else None)
            if tag=='N':discarded=removed
            cost[tag].update(calls=1,inputs=length,generated=len(path))
            assert not p[tag].keys()&obj.keys()
            p[tag].update(obj)
            scores[tag].update(score)
            if not old:
                raw,f=replay(set(words),path,z['rows'],v,rev,tag=='X',tag!='N')
                assert normalized(raw,s)==obj
                assert len(z['cold'])==len(path)*int(rec['first'])
                if tag!='N':
                    k=keys[0]
                    stored=ref['scores']['I' if tag=='I' else 'X.I'][k]
                    assert f==stored and (f['g'],f['m'],f['signed'],f['i'],f['p'])==tuple(score[k][n] for n in ['g','m','s','i','p'])
                    both[tag]=(hist[k],score[k],z)
        if not old and j!='N':
            (before,o,base),(after,x,alt)=both['I'],both['X']
            diag[keys[0]]=local(before,after,o,x,base,alt,offset(words),rev,tau)
    prev=ref['pred']
    assert p['N']==prev['N-BA'] and p['I']==prev['I']
    if old:assert ref['flags']['USER4']==l4
    else:
        assert p['X']==prev['X.I'] and ref['L4']==l4 and ref['fields']==fields
        for tag,pre in [('I',''),('X','X.')]:
            assert cut(p[tag],scores[tag],'g',tau)==prev[pre+'g']
            assert cut(p[tag],scores[tag],'m',tau)==prev[pre+'m']
            assert {k:y for k,y in p[tag].items() if k in l4}==prev[pre+'L4.I']
    return dict(t=t,d=t.split('_')[0],fields=fields,p=p,score=scores,cost=cost,l4=l4,diag=diag,discarded=discarded)
