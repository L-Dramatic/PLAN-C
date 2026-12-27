"""Read-only second check, after protocol freeze, before labels. No selection."""
from pathlib import Path
import json,sys,hashlib,math
from collections import Counter
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'005'),str(here.parent/'006')]
from generate import guard
from rebuild import vocabulary
from rules import lexical
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def check(part,f,values,v,out,rev,forced):
    lang={(' '+json.dumps({f:x})+'}').encode():x for x in [None,*values]}
    d,={s.index(b': ')+2 for s in lang}
    tree={}
    for word,x in lang.items():
        for i in range(len(word)):
            node=tree.setdefault(word[:i],{})
            for j in range(i+1,len(word)+1):
                if forced and i<d<j:continue
                t=rev.get(word[i:j])
                if t is not None:node[t]=node.get(t,0)|(1 if x is None else 2)
        tree[word]={151645:1 if x is None else 2}
    assert all(node for node in tree.values())
    b=b''
    gaps=[]
    decisive=None
    for i,(t,z) in enumerate(zip(part['path'],part['rows'],strict=True)):
        tab={int(k):x for k,x in z.items()}
        node=tree[b]
        assert node.keys()==tab.keys()
        assert max(tab,key=lambda k:(tab[k],-k))==t
        if len(tab)>1:gaps.append(tab[t]-max(s for a,s in tab.items() if a!=t))
        if decisive is None and node[t]!=3:
            m=max(tab[k] for k in tab if node[k]&2)-max(tab[k] for k in tab if node[k]&1)
            decisive=(i,gaps[-1],m)
        if t==151645:assert i==len(part['path'])-1
        else:b+=v[t]
    assert decisive==(out['i'],out['g'],out['m']) and out['b']==min(gaps)
    assert out['has']==(lang[b] is not None)
    return lang[b]

def main(w,tok,pred):
    fit=w/'private/fitted.json'
    layout=w/'run/schema.json'
    data=w/'run/input.json'
    files={pred,tok,fit,layout,data}|{w/'returned'/f'q{i:03}.json' for i in range(224)}
    opened=guard(files)
    v=vocabulary(tok)
    rev={b:i for i,b in v.items()}
    cfg=read(fit)
    schema=read(layout)
    units=read(pred)
    counts=Counter()
    for i,q in enumerate(read(data)):
        u=units[q['key']]
        t=q['service']
        z=read(w/'returned'/f'q{i:03}.json')
        p=u['pred']
        assert lexical(q['turns'],schema[t]['fields'])==u['L4']
        for j,k in zip(('IA','IB'),schema[t]['fields'],strict=True):
            x=z['groups'][j]['paths']
            vals=schema[t]['fields'][k]['enum']
            for name,tag in [(j,''),('BA_I_'+j[1],'X.')]:
                s=u['scores'][tag+'I'][k]
                value=check(x[name],k,vals,v,s,rev,bool(tag))
                assert p[tag+'I'].get(k)==value
                for a in ['g','m','b']:
                    threshold=cfg['fits']['b' if a=='b' else 'g']['threshold']
                    assert p[tag+a].get(k)==(value if s[a]>threshold else None)
                counts['fields']+=1
        a,b=schema[t]['fields']
        path=z['groups']['N']['paths']['N-BA']['path']
        blob=b''.join(v[k] for k in path[:-1])
        obj=json.loads(blob[1:-1])
        assert list(obj)==[b,a] and p['N-BA']=={k:y for k,y in obj.items() if y is not None}
        counts['n_ba']+=1
    assert opened==files
    print(counts)
if __name__=='__main__':
    assert __debug__
    main(*(Path(p).resolve() for p in sys.argv[1:]))
