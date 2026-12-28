"""Publication step. No recomputation or selection of forecasts."""
from base12 import *
def main():
    assert __debug__
    lock=read(D/'freeze.json')
    assert code()==lock['code'] and time.time()<lock['clock']['end']
    dec=read(D/'decision.json')
    assert digest(D/'tables.json')==dec['tables'] and digest(D/'seal.json')==dec['seal']
    out=read(D/'tables.json')
    sizes_before={n:len(z) for n,z in out.items()}
    out['states']=[x for x in out['states'] if x['scope']=='main']
    one=[]
    for r in out['subsets']:
        if r['scope']=='main' and r['stratum']=='one':
            full=next(x for x in out['summary'] if x['scope']=='main' and x['arm']==r['arm'])
            low=max(0,full['nonempty_ok']-(full['nonempty']-r['n']))
            high=min(full['nonempty_ok'],r['n'])
            assert low<=r['correct']<=high
            one.append(dict(arm=r['arm'],n=r['n'],low=low,high=high))
    out['one_bounds']=one
    out['defaults']=[x for x in out['defaults'] if x['scope']=='main' and x['n']>=5]
    for n in ['subsets','paired']:
        out[n]=[x for x in out[n] if x['stratum']=='all' or
          x['scope']=='main' and x['stratum'] in ['nonempty','same_A','same_B','explicit'] and x['n']>=5]
    for n in ['ranking','single']:
        for r in out[n]:
            if not r['supported']:
                for k in list(r):
                    if k not in 'service field subset score n pos neg pairs supported no_candidate wrong_excluded different_excluded'.split():r[k]='NA'
    # Keep pooled within-field summaries. Suppress near-duplicate aggregates including small complements.
    shifts=[]
    for r in out['shift']:
        if r['label']!='all' or r['subset']=='same_raw':continue
        t,j=r['service'],r['field']
        total=sizes[t]
        same=next(x['n'] for x in out['shift'] if (x['service'],x['field'],x['subset'],x['label'])==(t,j,'same','all'))
        if r['n']<5 or 0<total-r['n']<5:continue
        if r['subset']=='both' and 0<r['n']-same<5:continue
        shifts.append(r)
    out['shift']=shifts
    for n,data in out.items():table(n,data)
    put(R/'lock.json',lock)
    assert digest(R/'lock.json')==digest(D/'freeze.json')
    put(R/'checks.json',dict(**dec,freeze=digest(D/'freeze.json'),blind=read(D/'seal.json'),
        independent=read(D/'independent1.txt'),tests=(D/'test_rules1.txt').read_text().strip(),
        logs=[digest(D/(w+'.log')) for w in ('forward','reverse')],
        old_programs=[len(lock['previous'][k]) for k in ['old_code','later']],
        before=sizes_before,public={n:len(z) for n,z in out.items()}))
    print(len(out),sum(map(len,out.values())))
if __name__=='__main__':main()
