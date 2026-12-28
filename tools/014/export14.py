"""Release aggregate counts only. Never export keys, neighbor identities or vocabularies."""
from shared14 import *
def main():
    lock=read(D/'freeze.json')
    assert scripts()==lock['code'] and time.time()<lock['end']
    dec=read(D/'decision.json')
    assert dec['tables']==digest(V/'tables.json') and dec['seal']==digest(D/'seal.json')
    out=read(V/'tables.json')
    full={n:len(x) for n,x in out.items()}
    sizes={r['scope']:r['n'] for r in out['views']}
    keep={s for s,n in sizes.items() if n>=5}
    for layer in [('single','multi'),('hit','nohit'),('empty','explicit','other')]:
        if any(0<sizes.get(k,0)<5 for k in layer):keep.difference_update(layer)
    for n in ['summary','recovery','aliases','views','paired','H0','pair_contrast','collisions','cues']:
        out[n]=[x for x in out[n] if x['scope'] in keep and x['n']>=5]
    # Only the main controlled cohort for linked cue overlaps and system template concentration.
    out['cues']=[x for x in out['cues'] if x['scope'] in ['all',*domains,'text']]
    out['system']=[x for x in out['system'] if x['scope']=='all' and x['n']>=5]
    for n in ('folds','neighbors'):
        out[n]=[x for x in out[n] if x['scope']=='all']
    out['fields']=read(D/'counts.json')
    out['z_totals']=read(D/'z_totals.json')
    out['access']=[dict(name=name,**x) for name,x in read(D/'forward.json').items()]
    out['runtime']=read(D/'runtime.json')
    for n,ls in out.items():
        if ls:table(n,ls)
    put(R/'lock.json',lock)
    assert digest(R/'lock.json')==digest(D/'freeze.json')
    selection=read(D/'selection.json')
    tests=sorted(D.glob('test_rules*.txt'))[-1].read_text().strip()
    put(R/'checks.json',dict(freeze=digest(D/'freeze.json'),selected=selection['at'],view_count=selection['views_checked'],
        text_same=selection['text_equal'],crossings=selection['component_crossings'],seal=read(D/'seal.json'),decision=dec,
        tests=tests,independent=read(D/'independent.json'),full=full,public={n:len(ls) for n,ls in out.items() if ls}))
    stages=sorted([read(p) for p in D.glob('*.cost')],key=lambda x:x['start'])
    jobs=read(D/'runtime.json')
    put(R/'resources.json',dict(at=now(),wall=time.time()-lock['start'],processes=stages,parent_cpu=sum(x['cpu'] for x in stages),
        worker_cpu=sum(x['cpu'] for x in jobs),worker_wall=sum(x['wall'] for x in jobs),
        supervised_jobs=sum(x['name'].startswith('knn') for x in jobs),disk_before_git=sum(p.stat().st_size for p in W.rglob('*') if p.is_file()),
        neural_forward=0,cloud=0,cost=0,downloads=0))
if __name__=='__main__':main()
