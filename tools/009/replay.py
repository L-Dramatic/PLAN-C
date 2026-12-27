"""No labels. Validate and seal the return before scoring."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths import *
from protocol import GROUPS

def rebuild(q,row,layout,template,fit,v,rev):
    t=q['service']
    fields=list(layout[t]['fields'])
    assert fields==fit['keys'][t]
    u=dict(service=t,domain=t.split('_')[0],fields=fields,lex=lex(q,layout,'USER',True),cost={},actual=row['cost'])
    assert u['lex']==lexical(q['turns'],layout[t]['fields'])
    independent=dict(p={},score={},cross=0,length=0)
    for j in ['IA','IB','N']:
        group=row['groups'][j]
        _,key,s=prepare(q,layout,j,template)
        ss=dict(zip(GROUPS[j],languages(key,s,j),strict=True))
        cache={}
        history={}
        paths=group['paths']
        expected=[j] if j!='N' else ['BA','AB','BA_alt','AB_alt']
        assert list(paths)==expected
        costs=Counter(prompts=1,prompt_tokens=row['prompt'][j][-1],near_calls=0,near_tokens=0)
        n=costs['prompt_tokens']
        last=None
        for name in expected:
            order=name[1] if name in ('IA','IB') else name.split('_')[0]
            z=paths[name]
            alt=name.endswith('_alt')
            base=paths[order] if alt else None
            val=decode(ss[order],s,z,v,rev,cache,row['first'],base)
            steps=len(z['path'])
            for i in range(steps):
                h=tuple(z['path'][:i])
                if h in history:costs['shared_steps']+=1
                else:
                    if last is None:count=n+i
                    else:
                        shared=0
                        for a,b in zip(last,h):
                            if a!=b:break
                            shared+=1
                        count=i-min(shared,i-1)
                    last=h
                    history[h]=1
                    costs.update(forward=1,tokens=count)
            costs.update(paths=1,generated=steps,nominal_input=n,near_calls=len(z['near']),
                         near_tokens=sum(n+int(a) for a in z['near']))
            if row['first']:costs.update(cold_paths=1,cold_tokens=n+steps-1,cold_positions=steps)
            u['cost'][name]=dict(calls=1,inputs=n,generated=steps)
            if j=='N':
                u[name]=val
            else:
                independent['p'].update(val['p'])
                independent['score'].update(val['score'])
                independent['cross']+=val['cross']
                independent['length']+=steps
        assert costs==Counter(group['cost']) and len(history)==len(cache)
    assert sum((Counter(g['cost']) for g in row['groups'].values()),Counter())==Counter(row['cost'])
    u['I']=independent
    u['cost']['I']=dict(Counter(u['cost']['IA'])+Counter(u['cost']['IB']))
    u['out']=policy(u,fit)
    u['mechanism']=all(u[n]['valid'] for n in ['BA','AB','BA_alt','AB_alt'])
    if u['mechanism']:u['repair']={n:repair(u,n,fit['g']) for n in ['AB','BA']}
    return u

def process(w,tok,ledger,reverse,fp):
    d=w/'private'
    run=w/'run'
    r=w/'returned'
    allowed={d/n for n in ['fitted.json','fit_lock.json','input_lock.json','input.json']}|{tok,ledger}
    allowed|={run/(n+'.json') for n in ['input','schema','lock','template','config']}
    allowed|={r/f'q{i:03}.json' for i in range(140)}
    allowed.add(r/'pre1.json')
    seen=guard(allowed)
    assert digest(tok)==read(run/'config.json')['files']['tokenizer.json']
    assert digest(d/'fitted.json')==read(d/'fit_lock.json')['digest']
    for n,h in read(d/'input_lock.json').items():assert digest(w/n)==h
    hdr=read(ledger)
    for p in allowed:
        if p.parent==r:assert digest(p)==hdr[p.name]
    fit=read(d/'fitted.json')
    v=vocabulary(tok)
    rev=index(v)
    rows=read(d/'input.json')
    tmp=read(run/'input.json')
    layout=read(run/'schema.json')
    template=read(run/'template.json')
    pre=read(r/'pre1.json')
    lock=digest(run/'lock.json')
    assert len(rows)==len(tmp)==len(pre['prompts'])==140
    assert sorted({x['key'] for x in rows})==[x['key'] for x in rows]
    units={}
    first={}
    for i,x in enumerate(rows):first.setdefault(x['service'],i)
    for i in (reversed(range(140)) if reverse else range(140)):
        q=rows[i]
        assert q==dict(tmp[i],key=q['key'])
        z=read(r/f'q{i:03}.json')
        assert z['key']==tmp[i]['key'] and z['first']==(i==first[q['service']]) and z['lock']==lock
        assert z['prompt']==pre['prompts'][i] and len({x[1] for x in z['prompt'].values()})==3
        units[q['key']]=rebuild(q,z,layout,template,fit,v,rev)
    assert seen==allowed
    fp.write(json.dumps(units,sort_keys=True,allow_nan=False).encode())
    print(len(units),len(seen),sum(x['mechanism'] for x in units.values()))

if __name__=='__main__':
    assert __debug__
    w,tok,ledger,out=map(lambda p:Path(p).resolve(),sys.argv[1:5])
    assert out.parent==w/'private'
    with out.open('xb') as f:process(w,tok,ledger,sys.argv[5]=='reverse',f)
