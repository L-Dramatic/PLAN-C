import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common15 import *
def prepare():
    from audit15 import prepare
    prepare()
def freeze():
    from worker15 import p
    assert time.time()<start+9300
    assert sha(W/'reports/015/TASK.md')=='3d19f99078a5032d1351dc44c56d093977f6e77d89b100cfad56033e22d30f02'
    assert rd(D/'test_1.cost')['exit']==0 or any(rd(f)['exit']==0 for f in D.glob('test_*.cost'))
    z=dict(at=now(),start=start,stop=start+9300,end=start+10800,cores=2,MiB=512,python=sys.version,platform=sys.platform,
      task=sha(W/'reports/015/TASK.md'),code=scripts(),history=rd(D/'audit.json'),inputs=sha(D/'inputs.json'),records=sha(V/'records.json'),
      pairs=sha(B/'pairs.json'),folds=sig({k:u['fold'] for k,u in rd(V/'records.json').items()}),aliases=sig(p.words()),
      arms=arms,comparisons=cmp,labels='strict train, strict and collapsed Standard for evaluation',views=['T','U'],
      procedure='replay old, validate, forward, reverse, exact seal, score and oracle, independent audit, aggregate release',
      failure='preserve attempts and locks, stop on mismatch, no rescore after scoring error',
      rules=dict(J='no exact and both fill',excl='remove same winning alias anywhere then refit 014',R='min 2, nonempty absolute majority',G='no exact, min 2 unanimous nonempty 1..3 within turn, support then length then consensus'),
      gates=dict(J=[312,320,22,29],restaurant=[315,320,24,29],R=[7,5,0,0],sensitive='less than half',G=[5,1,1,0,0],history=[5,5,0,1],coverage=[30,289,296],cost=[307,312,16]))
    put(D/'freeze.json',z)
def test():
    import test_rules
    test_rules.main()
def run():
    from worker15 import join
    z=guard()
    data=rd(V/'records.json')
    jobs=rd(D/'inputs.json')
    logs=[]
    for way in ('forward','reverse'):
        rev=way=='reverse'
        bundle={}
        for n in sorted(jobs,reverse=rev):
            assert time.time()<z['stop']
            v=n[0]
            src=S/(n+'.json')
            assert sha(src)==jobs[n]
            dst=V/(n+way+'.json')
            log=D/(n+way+'.log')
            call(n+way,[T/'worker15.py',v,way,src,dst,log,D/'blocked'],1)
            assert log.read_text().splitlines()==['DENY','input']
            if rev:assert dst.read_bytes()==(V/(n+'forward.json')).read_bytes()
            x=rd(src)
            b=rd(dst)
            assert b['results'].keys()==x['test'].keys()
            logs.append(dict(job=n,way=way,train=len(x['train']),test=len(x['test']),source=sha(src),training=sig(x['train']),queries=sig(x['test']),learned=sig(b['tables']),output=sha(dst),access=sha(log)))
            for k,r in b['results'].items():
                u=data[k]
                o=u['pred']
                assert u['fold']==int(n[1]) and o['A-'+v]==r['A']
                h=bundle.setdefault(k,{'pred':{}})
                h[v]=r
                h['pred'].update({'R-'+v:r['R'],'G-'+v:r['G']})
                if v=='U':
                    assert r['exact']==u['M'] and r['replay']['value']==o['K-U']
                    a=o['A-U']
                    j=join(a,o['K-U'],not u['M'])
                    e=join(a,r.get('after',{}).get('value'),not u['M'])
                    h['pred'].update({'J':j,'J-rest':j if dom(u)=='Restaurants' else a,'J-excl':e})
                    assert (a==None)==(j==None)==(e==None)
        assert bundle.keys()==data.keys()
        for k,r in bundle.items():
            assert set(r['pred'])==set(new) and set(r['pred'].values())<=set([None,*data[k]['values']])
        put(V/(way+'.json'),bundle)
    assert sha(V/'forward.json')==sha(V/'reverse.json')
    put(V/'outputs.json',rd(V/'forward.json'))
    put(D/'access.json',logs)
    put(D/'seal.json',dict(at=now(),freeze=sha(D/'freeze.json'),outputs=sha(V/'outputs.json'),access=sha(D/'access.json'),queries=len(bundle),workers=len(logs),equal=len(jobs)))
if __name__=='__main__':
    assert __debug__
    name=sys.argv[1]
    if name in ('prepare','test','freeze','run'):globals()[name]()
    else:__import__(name).main()
