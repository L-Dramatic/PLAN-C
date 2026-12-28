"""Disclosure review and run receipts. Does not change predictions or gates."""
from shared14 import *
import shutil
def main():
    assert __debug__
    lock=read(D/'freeze.json')
    assert scripts()==lock['code'] and time.time()<lock['end']
    fix=read(D/'repair.json')
    assert digest(D/'repair.json')==read(D/'seal.json')['repair']
    for n,h in fix['scripts'].items():assert digest(T/n)==h
    assert digest(V/'tables.json')==read(D/'decision.json')['tables']
    data=read(V/'data.json')
    out=read(V/'tables.json')
    sizes={x['scope']:x['n'] for x in out['views']}
    # One-turn cohort and Music differ by fewer than five records.
    assert 0<sizes['single']-sizes['Music']<5
    intervals=[]
    for x in out['summary']:
        if x['scope'] not in ['single','multi']:continue
        def total(g):return next(r['correct'] for r in out['summary'] if (r['scope'],r['mode'],r['arm'])==(g,x['mode'],x['arm']))
        a=total('Music')
        b=a+sizes['single']-sizes['Music']
        if x['scope']=='multi':a,b=total('all')-b,total('all')-a
        assert a<=x['correct']<=b
        intervals.append(dict(scope=x['scope'],mode=x['mode'],arm=x['arm'],n=x['n'],low=a,high=b))
    dest=W/'safe/reports/014'
    dest.mkdir(parents=True)
    shutil.copytree(T,W/'safe/tools/014')
    meta=read(R/'checks.json')
    for n in list(meta['public']):
        items=rows(R/(n+'.csv'))
        if 'scope' in items[0]:
            items=[x for x in items if x['scope'] not in ['single','multi']]
            if n=='views':
                items=[x for x in items if x['scope'] in ['all',*domains,'H0','positive','negative']]
        def save(n,x):
            with (dest/(n+'.csv')).open('x',encoding='utf8',newline='') as h:
                w=csv.DictWriter(h,list(x[0]),lineterminator='\n')
                w.writeheader()
                w.writerows(x)
            meta['public'][n]=len(x)
        save(n,items)
    save('turn_bounds',intervals)
    folds=[]
    for i in range(5):
        train=[u for u in data.values() if u['fold']!=i]
        test=[u for u in data.values() if u['fold']==i]
        labels={(u['s'],u['y']) for u in train}
        needed={(u['s'],u['y']) for u in test}
        c=Counter()
        for u in test:
            c['raw']+=int(any(v['turns'][-1]==u['turns'][-1] for v in train))
            c['norm']+=int(any(folded(v['turns'][-1:])==folded(u['turns'][-1:]) for v in train))
        folds.append(dict(fold=i,n=len(test),required_classes=len(needed),absent_classes=len(needed-labels),**c))
    save('crossfold',folds)
    meta['repair']=dict(at=fix['at'],attempt=fix['attempt'],reason=fix['reason'],scripts=fix['scripts'],reused=len(fix['prior']))
    meta['auxiliary']={'package14.py':digest(T/'package14.py')}
    put(dest/'checks.json',meta)
    shutil.copyfile(R/'lock.json',dest/'lock.json')
    r=read(R/'resources.json')
    r['failed_worker']=read(D/'failed1_rule_T_None_forward.runtime')
    r['processes']=sorted([read(p) for p in D.glob('*.cost')],key=lambda x:x['start'])
    r['parent_cpu']=sum(x['cpu'] for x in r['processes'])
    r['cpu_including_failed_worker']=r['parent_cpu']+r['worker_cpu']+r['failed_worker']['cpu']
    r['snapshot_at']=now()
    r['elapsed']=time.time()-lock['start']
    r['disk_snapshot']=sum(p.stat().st_size for p in W.rglob('*') if p.is_file())
    put(dest/'resources.json',r)
if __name__=='__main__':main()
