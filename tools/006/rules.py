"""Pure functions over visible evidence. No answer, identifier or score-based routing."""
import re
from itertools import combinations

FIX=['P-U','Q-U','N-AB','N-BA','I']
ROUTES=['Dmap','Ps','Qs',*FIX]
KEYS=['L4','N','I']
OLD=['D','Dn','E','N-AB','N-BA','I','P-L4','Q-L4']
P=['RAB','RBA','ARB','ABR','BRA','BAR']
Q=['AB','BA']
C='E P-U Q-U P-RAB Q-AB V P-L0 P-L4 Q-L0 Q-L4 D Dn N-AB N-BA I P-N'.split()

def shape(fields,obj):
    return ''.join(c for c,k in zip('AB',fields,strict=True) if k in obj) or 'empty'

def lexical(turns,fields):
    words=lambda s:re.findall('[a-z]+|[0-9]+',s.lower())
    def match(x,y):
        a,b=sorted((x,y),key=len)
        return a==b or (a.isalpha() and b.isalpha() and len(a)>=4 and b.startswith(a))
    streams=[words(t) for who,t in turns if who=='USER']
    def contains(w):
        return bool(w) and any(all(map(match,w,z[i:i+len(w)])) for z in streams
                               for i in range(len(z)-len(w)+1))
    return [k for k,s in fields.items() if any(contains(words(x)) for x in [k,*s['enum']])]

def calls(src):
    return {'IA','IB'} if src=='I' else set() if src in ('L4','empty','oracle') else {src}

def route(fields,p,K,source):
    """(projection, nominal calls, calls after skipping unused output on empty K)."""
    z=['empty','A','B','AB'].index(shape(fields,K))
    origin=calls('N-AB' if source=='N' else source)
    for arm in ROUTES:
        if arm in ('Dmap','Ps'):
            s=['P-ABR','P-RBA','P-RAB' if arm=='Dmap' else 'P-ARB','P-U'][z]
            y=p[s]
        elif arm=='Qs' and z<2:
            s=['empty','Q-BA'][z]
            y={} if not z else p[s]
        else:
            s='Q-U' if arm=='Qs' else arm
            y={k:v for k,v in p[s].items() if k in K}
        base=origin|calls(s)
        need=origin if not z and arm in FIX else base
        yield arm,(y,len(base),len(need))

def strategies(fields,p,l4):
    keys={'L4':l4,'N':list(p['N-AB']),'I':list(p['I'])}
    outputs={f'{src}.{arm}':v for src,K in keys.items() for arm,v in route(fields,p,K,src)}
    for arm in OLD:
        n={'Dn':2,'I':2,'E':0}.get(arm,1)
        outputs[arm]=(p[arm],n,n)
    for a,b in [('L4.Dmap','D'),('N.Dmap','Dn'),('L4.P-U','P-L4'),('L4.Q-U','Q-L4'),
                ('N.N-AB','N-AB'),('I.I','I')]:
        assert outputs[a][0]==outputs[b][0]
    return keys,outputs

def representative(j,m):
    if j=='Q':return 0 if m&1 else 1
    if m&1:return 0
    if m&18:return 1
    return 2 if m&4 else 3
