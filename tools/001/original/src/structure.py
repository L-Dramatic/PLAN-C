from pathlib import Path
import json,csv,hashlib,sys,time
from collections import Counter
from codec import Codec,spelling
from tree import Trie,switch,mixture,common,name_shared,alternate
import verify

L=Path('local/private')
R=Path('reports/001')

def run(tag):
    enc=json.loads((R/'encoding.json').read_bytes())
    data=(L/(tag+'-paths.json')).read_bytes()
    assert hashlib.sha256(data).hexdigest()==enc[tag]['sha256']
    paths=json.loads(data)
    codec=Codec(tag)
    results=[]; logs=[]; cases=[]; full=[]
    for q in map(json.loads,(L/'development.jsonl').read_bytes().splitlines()):
        key=q['id']
        choices=[t['name'] for t in q['function']]
        formats=paths[key]
        base=[];aug=[];starts=[]
        for f in (0,1):
            starts.append(spelling(choices[0],f)[1])
            base.append([(tuple(path),a) for a,(path,_) in enumerate(formats[f])])
            aug.append(base[f]+[(tuple(alt),a) for a,(_,alts) in enumerate(formats[f]) for alt,j in alts])
        record=dict(id=key,family=q["family"],view=tag,tools=len(choices))
        modes=dict(compact=base[0],space=base[1],union=base[0]+base[1],eq0=aug[0],eq1=aug[1])
        trees={k:Trie(v) for k,v in modes.items()}
        primary={};audit={}
        for k,t in trees.items():
            assert t.reach[()]==set(range(len(choices))) and len(t.map)==len(modes[k])
            assert t.reach==Trie(modes[k][::-1]+modes[k]).reach
            perm=Trie([(path,len(choices)-1-a) for path,a in modes[k]])
            assert perm.depths==t.depths and all(perm.reach[h]=={len(choices)-1-a for a in v} for h,v in t.reach.items())
            record.update({k+'_'+field:val for field,val in t.summary().items()})
            record[k+'_surfaces']=len(choices)*(2 if k=='union' else 1)
            primary[k]=[len(t.reach),len(t.map)]
            audit[k]=verify.validate(t,modes[k])
        x,y,z=trees['compact'],trees['space'],trees['union']
        first,main,nodes=switch(x,y,z,codec.decode_prefix,starts)
        assert len(nodes)<=1 and bool(nodes)==verify.direct(*base,starts,codec.engine)
        record['mixture_error']=mixture(x,y,z,nodes[0]) if nodes else 'NA'
        after=[len(z.reach[common(p,q)])==1 for (p,a),(q,b) in zip(*base) if a==b and p!=q]
        assert len(after)==len(choices)
        second=[];events=[];sample={}
        for f,t in enumerate((x,y)):
            samefmt=name_shared(t,codec,starts[f])
            assert samefmt==verify.classify(base[f],base[f],starts[f],codec.engine)[0]
            second.append(samefmt)
            stats,example=alternate(trees['eq'+str(f)],t,codec,starts[f])
            _,pre,child=verify.classify(aug[f],base[f],starts[f],codec.engine)
            assert pre==stats['pre_shared'] and child==stats['child_shared']
            assert stats['witness']==(pre or child)
            events.append(stats)
            if example:sample[f]=example
            record['second'+str(f)]=int(samefmt)
            record['eq'+str(f)+'_witness']=int(stats['witness'])
        record.update(first=int(first),second=int(any(second)),third=int(any(after)),only_post=int(all(after)),
                      main=int(main),direct=int(bool(nodes)),format_remaining=int(main and not nodes),
                      eq_available=int(any(len(aug[f])>len(base[f]) for f in (0,1))))
        for k in events[0]:record['eq_'+k]=int(any(e[k] for e in events))
        record['remaining']=int(record['format_remaining'] or record['eq_witness'])
        record['main_and_second']=int(main and any(second))
        record['first_and_second']=int(first and any(second))
        record['first_and_third']=int(first and any(after))
        record['second_and_third']=int(any(second) and any(after))
        record['all_three']=int(first and any(second) and any(after))
        record['second_and_eq']=int(any(second) and record['eq_witness'])
        record['main_and_eq']=int(main and record['eq_witness'])
        results.append(record)
        logs.append(dict(id=key,counts=audit,reach_equal=True,leaves_equal=True,depth_equal=True,
                         main_direct_agree=True,equivalence_agree=True))
        full.append(dict(id=key,counts=primary,steps={k:list(t.depths.values()) for k,t in trees.items()}))
        cases.append(dict(id=key,main=main,direct=bool(nodes),format_node=nodes,witness=sample,
                          reason='informative' if sample else ('only-envelope' if record['eq_early'] else 'post-or-absent')))
    with (R/('structure.csv' if tag=='q3' else 'structure-q25.csv')).open('x',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,results[0].keys());w.writeheader();w.writerows(results)
    for name,obj in [('traversal_A',full),('traversal_B',logs),('counterexamples',cases)]:
        (R/(name+('' if tag=='q3' else '-q25')+'.json')).write_text(json.dumps(obj,indent=1),encoding='utf8')
    print(tag,len(results),len(logs),sum(sum(v[0] for v in row['counts'].values()) for row in logs))

if __name__=='__main__':
    run('q3')
    if json.loads((R/'encoding.json').read_bytes())['views']>1:run('q25')
