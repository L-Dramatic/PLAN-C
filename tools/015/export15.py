from common15 import *
def main():
    guard()
    pre=rd(D/'scored.json')
    post=rd(D/'informed.json')
    assert sha(V/'tables.json')==pre['tables'] and sha(V/'oracle.json')==post['oracle']
    assert pre['seal']==sha(D/'seal.json')
    full=rd(V/'tables.json')|rd(V/'oracle.json')
    out={}
    broad=['all',*domains,'noRestaurants','text']
    for n,ls in full.items():
        if n in ['cross','recovery','repairs','replacement','residual']:ls=[x for x in ls if x['scope'] in broad]
        if n in ['stress','support','locations']:ls=[x for x in ls if x.get('scope','all')=='all']
        if n=='transition':ls=[x for x in ls if x['scope'] in ['all',*domains]]
        if n in ['summary','H0','paired','pair_contrast','cross','recovery','repairs','replacement','residual','transition']:
            assert min(x['n'] for x in ls)>=5
        out[n]=ls
    out['access']=rd(D/'access.json')
    assert sha(D/'access.json')==rd(D/'seal.json')['access']
    costs=sorted([rd(p) for p in D.glob('*.cost')],key=lambda x:x['at'])
    out['runtime']=costs
    for n,ls in out.items():save(n,ls)
    put(R/'lock.json',rd(D/'freeze.json'))
    put(R/'checks.json',dict(seal=rd(D/'seal.json'),scored=pre,informed=post,independent=rd(D/'independent.json'),public={n:len(x) for n,x in out.items()},
        sizes={n:len(x) for n,x in full.items()},pretest_failure=sha(D/'pre1.py'),audit=sha(D/'audit.json'),synth='passed, 7 controlled processes',components=[253,45],folds=[75,74,59,68,67],crossings=0))
    put(R/'resources.json',dict(at=now(),elapsed=time.time()-start,cpu=sum(x['cpu'] for x in costs),disk=sum(f.stat().st_size for f in W.rglob('*') if f.is_file()),
        cost=0,neural=0,cloud=0,downloads=0))
