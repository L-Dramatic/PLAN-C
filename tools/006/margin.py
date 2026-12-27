"""Two independent prefix tests. All byte suffixes are completable via singletons."""
import json, math
from collections import defaultdict

EOS=151645

def index(v):
    rev={b:i for i,b in v.items()}
    assert len(rev)==len(v) and EOS not in v and b'' not in rev
    assert all(bytes([i]) in rev for i in range(256))
    starts=defaultdict(list)
    for t,b in v.items():starts[b[0]].append((t,b))
    return rev,starts

def by_slice(lang,path,v,rev):
    groups=[[s for s in lang if (next(iter(json.loads(s[1:-1]).values())) is None)==z]
            for z in (False,True)]
    b=b''
    for pos,x in enumerate(path[:-1]):
        steps=[{rev[s[len(b):i]] for s in ss if s.startswith(b)
                for i in range(len(b)+1,len(s)+1) if s[len(b):i] in rev} for ss in groups]
        V,Z=steps
        assert V and Z and x in V|Z
        if x not in V&Z:return pos,V,Z
        b+=v[x]
    raise ValueError('no split')

def by_trie(field,values,path,v,starts,rows):
    tree={}
    for val in [None,*values]:
        s=b' '+json.dumps({field:val}).encode()+b'}'
        node=tree
        for c in s:
            node=node.setdefault(c,{})
            node[-1]=node.get(-1,0)|(1 if val is None else 2)
    node=tree
    for i,t in enumerate(path[:-1]):
        tags={}
        for first in node:
            if first<0:continue
            for k,b in starts[first]:
                branch=node
                for c in b:
                    if c not in branch:break
                    branch=branch[c]
                else:tags[k]=branch[-1]
        if tags[t]!=3:
            z={k for k,n in tags.items() if n&1}
            u={k for k,n in tags.items() if n&2}
            raw=rows[tuple(path[:i])]
            assert tags.keys()==raw.keys()
            return i,u,z,max(raw,key=lambda k:(raw[k],-k)),max(map(raw.get,u))-max(map(raw.get,z))
        for c in v[t]:node=node[c]
    raise ValueError('no exclusive child')

def extract(field,values,lang,path,v,idx,rows):
    assert path[-1]==EOS and EOS not in path[:-1]
    s=b''.join(v[t] for t in path[:-1])
    assert s in lang
    i,V,Z=by_slice(lang,path,v,idx[0])
    raw=rows[tuple(path[:i])]
    assert V|Z==raw.keys() and all(map(math.isfinite,raw.values()))
    order=sorted(raw,key=lambda t:(-raw[t],t))
    x=order[0]
    assert x==path[i]
    a,b=[next(t for t in order if t in side) for side in (V,Z)]
    m=raw[a]-raw[b]
    assert (i,V,Z,x,m)==by_trie(field,values,path,v,idx[1],rows)
    gap=raw[x]-raw[order[1]]
    has=json.loads(s[1:-1])[field] is not None
    assert has==(x in V) and (m>=0 if has else m<=0)
    space=s.index(b': ')+1
    left=sum(len(v[t]) for t in path[:i])
    return dict(m=m,gap=gap,overlap=bool(V&Z),shared=(b if has else a) in V&Z,
                tie=m==0,top_tie=gap==0,cross=left<=space and left+len(v[x])>space+1,
                pos=i,nv=len(V),nz=len(Z),common=len(V&Z),has=has)

def diagnose(*args):
    try:return extract(*args)
    except (AssertionError,ValueError,KeyError,IndexError,StopIteration) as exc:
        return dict(error=type(exc).__name__)
