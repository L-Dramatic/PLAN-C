"""Exact byte continuation checks. No gold, no threshold and no model calls."""
from collections import defaultdict
import json,math,hashlib
EOS=151645
def offset(ss):
    d,={s.index(b': ')+2 for s in ss}
    assert all(s[d:d+1] in (b'"',b'n') for s in ss)
    return d

def filter_ids(raw,v,p,d):
    return {t for t in raw if t==EOS or d is None or not p<d<p+len(v[t])}

def index(v):
    rev={b:i for i,b in v.items()}
    assert len(rev)==len(v) and EOS not in v and b'' not in rev
    assert all(bytes([k]) in rev for k in range(256))
    return rev

def options(ss,b,rev,d):
    # Independent slices: upper endpoint truncated at d.
    out=set()
    for s in ss:
        if not s.startswith(b):continue
        if b==s:out.add(EOS)
        stop=d if d is not None and len(b)<d else len(s)
        for i in range(len(b)+1,stop+1):
            if s[len(b):i] in rev:out.add(rev[s[len(b):i]])
    return out

def proof(ss,rev,d):
    for s in ss:
        # Every accepted string has a singleton path, including both sides of d.
        assert d is None or 0<d<len(s)
        assert b''.join(bytes([c]) for c in s if bytes([c]) in rev)==s
    return len(ss)

def winners(tab):
    assert tab and all(math.isfinite(x) for x in tab.values())
    p=sorted(tab,key=lambda x:(-tab[x],x))
    return p[0],None if len(p)==1 else tab[p[0]]-tab[p[1]]

def replay(ss,path,rows,v,rev,forced=False,single=True,trace=None):
    assert path[-1]==EOS and EOS not in path[:-1] and len(path)==len(rows)
    if single:
        d=offset(ss)
        V={s for s in ss if s[d]==34}
        Z=ss-V
        assert Z and V
    bound=d if forced else None
    b=b''
    g=None
    gaps=[]
    info={}
    for i,(t,row) in enumerate(zip(path,rows,strict=True)):
        tab={int(k):x for k,x in row.items()}
        legal=options(ss,b,rev,bound)
        assert legal==tab.keys()
        winner,gap=winners(tab)
        assert winner==t
        if trace is not None:
            sig,n,delta=trace[i][1:]
            assert n==len(tab) and gap==delta and sig==hashlib.sha256(json.dumps(sorted(tab)).encode()).hexdigest()
        if gap is not None:gaps.append(gap)
        if single and g is None:
            a=options(V,b,rev,bound)
            z=options(Z,b,rev,bound)
            assert a and z and a|z==legal
            if t not in a&z:
                g=gap
                assert g is not None
                best=lambda side:max(side,key=lambda k:(tab[k],-k))
                m=tab[best(a)]-tab[best(z)]
                positive=t in a
                signed=g if positive else -g
                assert m>=0 if positive else m<=0
                info=dict(i=i,p=len(b),d=d,has=positive,g=g,m=m,signed=signed,
                    shared=best(z if positive else a) in a&z,overlap=bool(a&z),
                    cross=len(b)<d<len(b)+len(v[t]),tie=g==0,m_tie=m==0)
        if t!=EOS:b+=v[t]
    assert b in ss
    if single:
        assert g is not None and gaps and (not forced or not info['cross'])
        info['b']=min(gaps)
        assert info['has']==(b[d]==34)
    return b,info

def contrast(a,b):
    # Histories remain identical only through the first different winner.
    n=0
    changes=[]
    split=None
    for i,(u,v) in enumerate(zip(a['path'],b['path'])):
        n+=1
        x,y=a['rows'][i],b['rows'][i]
        assert y.keys()<=x.keys() and all(x[k]==y[k] for k in y)
        if x.keys()!=y.keys():changes.append(i)
        if u!=v:
            split=i
            break
    assert split is not None or a['path']==b['path']
    return dict(histories=n,changes=len(changes),first=changes[0] if changes else None,split=split)
