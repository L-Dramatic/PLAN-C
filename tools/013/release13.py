"""Release aggregates only. No endpoint values or text hashes."""
from base13 import *
def safe(n):return n>=5
def release():
    lock=read(D/'freeze.json')
    assert scripts()==lock['scripts'] and time.time()<lock['end']
    independent=read(D/'independent.json')
    dec=read(D/'decision.json')
    assert independent['differences']==0 and digest(V/'tables.json')==dec['tables']
    a=read(V/'tables.json')
    export={}
    for n in ['catalog','recovery','funnel','support','overlap','expectations','macro']:export[n]=a[n]
    for n in ['summary','paired','fields']:
        public=[]
        for x in a[n]:
            g=x['scope']
            if not safe(x['n']):continue
            if n=='paired' and (g.startswith('stratum/') or x['mode'] in ['A','B']):continue
            if x['pool']=='train' and g.startswith(('method/','field/','type_default/')):continue
            if x['pool']=='old' and n=='fields' and g not in ['main','main/A','main/B','service/Hotels_1/A','service/Hotels_1/B']:continue
            if x['pool']=='old' and n=='summary' and g.startswith('stratum/') and x['mode']=='equiv':continue
            public.append(x)
        export[n]=public
    export['transition']=[r for r in a['transition'] if r['scope']=='main']
    export['old_defaults']=[r for r in a['old_defaults'] if r['scope'] in ['main','service/Hotels_1']]
    export['domains']=[x for x in a['domains'] if safe(x['pairs'])]
    export['bounds']=[r for r in a['bounds'] if safe(r['valid']) and not r['scope'].startswith(('field/','method/','type_default/'))]
    export['evidence']=[r for r in a['evidence'] if r['scope'] in ('total','type/bool','type/digit','type/text','default/concrete','default/dontcare')]
    export['annotations']=[r for r in a['annotations'] if r['scope']=='total' and safe(r['n'])]
    export['quality']=[r for r in a['quality'] if r['scope']=='total']
    # Per-slot disclosures restricted to denominator and irreducible error, no z or label cells.
    export['field_bounds']=[{k:r[k] for k in ['scope','valid','strict','equiv','groups_strict']} for r in a['bounds']
        if r['scope'].startswith('field/') and safe(r['valid'])]
    export['methods']=[r if safe(r['explore']) or r['explore']==0 else {k:v if k in ('service','method','width') else 'NA' for k,v in r.items()} for r in a['methods']]
    for n,ls in export.items():
        if ls:table(n,ls)
    put(R/'lock.json',lock)
    assert digest(R/'lock.json')==digest(D/'freeze.json')
    z=read(D/'selection.json')
    put(R/'checks.json',dict(freeze=digest(D/'freeze.json'),at=z['at'],input_digest=z['hashes']['sandbox/allowed.json'],
        receipt=read(D/'seal.json'),decision=dec,independent=independent,tests=(D/'test_rules2.txt').read_text().strip(),
        public={n:len(x) for n,x in export.items() if x},full={n:len(x) for n,x in a.items()}))
    print(sum(map(len,export.values())))
if __name__=='__main__':release()
