"""Read only explicitly allowed prior evidence. No inference dependency."""
import sys, json, hashlib, os, time, math
from pathlib import Path
from collections import Counter
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'005')]
from rules import strategies, lexical, P,Q,C
from margin import diagnose,index,EOS
import rebuild as prior

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def guard(allowed):
    seen=set()
    def check(ev,args):
        if ev=='open':
            p,mode,flags=args
            assert not flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC)
            path=Path(p).resolve()
            if path not in allowed:raise PermissionError('outside evidence whitelist')
            seen.add(path)
        if ev in ('socket.connect','subprocess.Popen','os.system'):raise PermissionError(ev)
    sys.addaudithook(check)
    return seen

def summarize(q,fields,old,r,template,schema,v,idx,hist,stats):
    p=old['pred']
    l4=lexical(q['turns'],fields)
    assert l4==old['flags']['USER4']
    keys,out=strategies(fields,p,l4)
    groups={}
    margins={}
    paths={}
    for j,part in r['groups'].items():
        assert part['prompt']==r['prompt'][j]
        groups[j]=prior.reconstruct(q,part,schema,v,idx[0],j,template)
        _,names,spec=prior.prepare(q,schema,j,template)
        langs=prior.languages(names,spec,j)
        rows={tuple(h):{int(k):x for k,x in raw.items()} for h,raw,_ in part['rows']}
        for path,trace,lang in zip(part['paths'],part['traces'],langs,strict=True):
            stats['paths']+=1
            b=b''
            for i,(sig,d,n,gap) in enumerate(trace):
                h=tuple(path[:i])
                label=(part['prompt'][1],h)
                assert hist.setdefault(label,sig)==sig
                raw=rows[h]
                legal=[t for t in raw if (b in lang if t==EOS else any(s.startswith(b+v[t]) for s in lang))]
                best=sorted(legal,key=lambda k:(-raw[k],k))
                assert n==len(best) and path[i]==best[0]
                assert gap==(None if n==1 else raw[best[0]]-raw[best[1]])
                if path[i]!=EOS:b+=v[path[i]]
                stats['steps']+=1
        if j in ('P','Q'):
            pp=part['paths']
            paths[j]=[pp.index(x) for x in pp]
            stats['masks']+=len(groups[j]['selected'])
        if j in ('IA','IB'):
            k=names[j[1]]
            z=diagnose(k,fields[k]['enum'],langs[0],part['paths'][0],v,idx,rows)
            if 'error' not in z:
                assert z['has']==(k in p['I'])
                assert z['gap']==part['traces'][0][z['pos']][3]
            z['votes']=sum(k in p[t] for t in ['N-AB','N-BA'])
            z['miss']=k not in l4
            margins[k]=z
    assert old==dict(groups=groups,**prior.controls(q,schema,groups))
    return dict(service=q['service'],fields=list(fields),keys=keys,out=out,p=p,
        paths=paths,sel={j:groups[j]['selected'] for j in 'PQ'},margins=margins)

def generate(root,tok,lock,reverse=False):
    files=lock['inputs']
    allowed={root/n for n in files}|{tok}
    seen=guard(allowed)
    for n,h in files.items():assert digest(root/n)==h
    assert digest(tok)==lock['tokenizer']
    load=lambda n:json.loads((root/n).read_bytes())
    assert load('sealed.json')['digest']==files['predictions.json']
    cfg=load('run/config.json')
    assert cfg['files']['tokenizer.json']==lock['tokenizer']
    v=prior.vocabulary(tok)
    idx=index(v)
    assert prior.GROUPS['P']==P and prior.GROUPS['Q']==Q and prior.C==C
    schema=load('run/schema.json')
    template=load('run/template.json')
    rows=load('run/input.json')
    data=load('predictions.json')
    pre=load('evidence/preflight.json')
    assert list(data)==sorted(data)==[q['key'] for q in rows]
    assert len(rows)==len(data)==112
    stats=Counter()
    hist={}
    result={}
    first={}
    for i,q in enumerate(rows):first.setdefault(q['service'],i)
    for i in (reversed(range(len(rows))) if reverse else range(len(rows))):
        q=rows[i]
        t=q['service']
        b=json.dumps([t,schema[t]['method'],q['turns']],ensure_ascii=False,separators=(',',':')).encode()
        key=prior.sha(b)
        assert key==q['key']
        assert set(q)=={'service','key','turns'} and q['turns'][-1][0]=='USER'
        rec=load(f'returned/q{i:03}.json')
        assert rec['key']==key and rec['lock']==files['run/lock.json']
        assert rec['prompt']==pre['prompts'][i] and rec['first']==(first[t]==i)
        assert set(rec['groups'])==set(prior.GROUPS)
        result[key]=summarize(q,schema[t]['fields'],data[key],rec,template,schema,v,idx,hist,stats)
    assert len(set(hist.values()))==len(hist)
    assert seen==allowed
    stats.update(histories=len(hist),opened=len(seen),vocab=len(v),singletons=256)
    return dict(units=result,checks=stats)

if __name__=='__main__':
    assert __debug__
    root,tok,lock,out=map(lambda n:Path(n).resolve(),sys.argv[1:5])
    assert tok.name=='tokenizer.json' and not out.exists() and root not in out.parents
    with out.open('xb') as stream:
        data=generate(root,tok,json.loads(lock.read_bytes()),len(sys.argv)>5)
        stream.write(json.dumps(data,sort_keys=True,allow_nan=False).encode())
        print(data['checks'])
