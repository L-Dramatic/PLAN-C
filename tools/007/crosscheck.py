"""Additional public consistency checks. Does not choose thresholds or score samples."""
from pathlib import Path
import sys,json
from collections import Counter
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from verify_public import table,r,root,sha,verify

def main():
    results=verify()
    lock=json.loads((r/'lock.json').read_bytes())
    for key,n in [('shared','005'),('shared006','006')]:
        for name,h in lock[key].items():assert sha(root/'tools'/n/name)==h
    assert sha(here/'audit_paths.py')==lock['supplemental_audit']
    assert sha(root/'reports/005/sources.csv')==sha(r/'sources.csv')
    assert len(table('sources'))==130
    assert all(x['nominal']-x['skippable']==x['needed'] for x in table('calls'))
    for x in table('old'):
        assert x['tp']+x['fn']==43 and x['fp']+x['tn']==63
    for x in table('positions'):
        assert sum(z['n'] for z in table('positions') if z['metric']==x['metric'])==448
    stats={x['condition']:x for x in table('boundary')}
    changes,=table('changes')
    assert changes['same_value']+changes['different_value']+changes['became_null']==stats['I']['positive']
    assert changes['same_value']+changes['different_value']+changes['became_string']==stats['X.I']['positive']
    answers={(x['scope'],x['arm']):x for x in table('summary')}
    deleted={x['arm']:x for x in table('deletion') if x['scope']=='all'}
    for x in table('flips'):
        if x['scope']=='same_value':
            assert x['n']==changes['same_value']
            continue
        for prefix,tag,col in [('','orig','left'),('X.','forced','right')]:
            a=prefix+x['score']
            y=answers['all',a]
            assert x[col]+x['both']==y['supplied']+y['extra']
            for flag in ('extra','ok','wrong'):assert x[tag+'_'+flag]==deleted[a]['removed_'+flag]
    for x in table('bootstrap'):
        by=[v for v in table('paired') if v['a']=='g' and v['b']==x['b'] and v['scope'].startswith('s_')]
        assert len(by)==7 and all(z['n']==32 for z in by)
        # Integer convolution of service-level marginal distributions.
        counts=Counter({0:1})
        for z in by:
            for _ in range(32):
                nxt=Counter()
                for j,w in counts.items():
                    for k,f in [(-1,z['right']),(0,z['both']+z['neither']),(1,z['left'])]:
                        if f:nxt[j+k]+=w*f
                counts=nxt
        assert sum(counts.values())==32**224
        assert sum(j*w for j,w in counts.items())==32**224*(results['all']['g']-results['all'][x['b']])
        hist=[v for v in table('bootstrap_hist') if v['b']==x['b']]
        assert all(v['net'] in counts for v in hist)
    print('shared locks, source, flips, costs, bootstrap marginals verified')
if __name__=='__main__':main()
