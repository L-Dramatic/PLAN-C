"""Post-score public cross-check against 005. No private input or prior execution."""
from pathlib import Path
from collections import defaultdict,Counter
from fractions import Fraction
import csv,hashlib,json,itertools,sys
root=Path(__file__).resolve().parents[2]
def table(n,round='006'):
    with (root/'reports'/round/(n+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
def group(n,keys,round='006'):
    return {tuple(x[c] for c in keys.split()):x for x in table(n,round)}
def main():
    assert __debug__
    settings=json.loads((root/'reports/006/lock.json').read_bytes())
    def digest(n):return hashlib.sha256((root/n).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    assert digest('reports/005/FILES.csv')==settings['prior_manifest']
    for x in table('FILES','005'):assert digest(x['path'])==x['sha256']
    old=json.loads((root/'reports/005/lock.json').read_bytes())
    assert old['task_sha256']==settings['prior_task'] and old['freeze_sha256']==settings['prior_freeze']
    for n,h in old['frozen_code'].items():assert digest(n)==h
    summary=group('summary','scope arm')
    prev=group('summary','stratum arm','005')
    for (s,a),r in summary.items():
        if s!='all' or '.' in a:continue
        for k in 'correct keys n requested absent miss extra supplied wrong same_wrong'.split():
            assert r[k]==prev[s,a][k]
    ctrl=group('optima','scope group service arm')
    for (s,j,t,a),r in ctrl.items():
        if s=='all' and not a.startswith('mask'):assert prev['s_'+t,a]['correct']==r['correct']
    static=group('static','scope metric group service mask','005')
    for x in table('masks'):
        j,t,m=x['group'],x['service'],x['mask']
        if t!='all':assert x['left']==static['all','correct',j,t,m]['correct']
    for (s,a),r in summary.items():
        if s!='all' or '.' not in a:continue
        src,arm=a.split('.')
        keys=group('recognition','source')[src,]
        n=int(keys['n'])
        empty=int(keys['empty'])
        k={'N':1,'L4':0,'I':2}[src]
        extra=0 if (src,arm) in [('N','N-AB'),('I','I')] else 2 if arm=='I' else 1
        full=k*n+extra*(n-empty if arm=='Qs' else n)
        reduced=full if arm in ('Dmap','Ps') else k*n+extra*(n-empty)
        assert full==int(r['calls']) and reduced==int(r['skip'])
    layers=group('layers','layer')
    for field in ['n','pos','neg','ok','wrong','extra','filled','missing']:
        a,b,c,d=[int(layers[k,][field]) for k in ('all','value','miss','main')]
        assert min(d,b-d,c-d,a-b-c+d)>=0
    mentions=[x for x in table('mentions','005') if x['rule']=='L4' and x['user']=='0']
    for k,w in [('n','n'),('pos','given')]:
        assert sum(int(x[w]) for x in mentions)==int(layers['miss',][k])
    r=prev['all','I']
    for k,v in [('extra','extra'),('missing','miss'),('wrong','wrong'),('filled','supplied')]:
        assert layers['all',][k]==r[v]
    assert int(layers['value',]['n'])==int(r['supplied'])+int(r['extra'])
    for file in ['pairs','oracle_pairs']:
        pair=group(file,'scope a b')
        for (s,a,b),x in pair.items():
            if (s,b,a) in pair:
                y=pair[s,b,a]
                assert x['left']==y['right'] and x['right']==y['left'] and x['equal']==y['equal']
    aud=group('auc','layer score scope')
    assert len(aud)==len(layers)*3*11
    for (s,k,h),x in aud.items():
        if not h.startswith('only_'):continue
        for name in 'n dialogs pos comparable c_dialogs c_pos c_neg fields domains win tie loss pairs'.split():
            assert int(x[name])+int(aud[s,k,h.replace('only_','drop_')][name])==int(aud[s,k,'all'][name])
        if layers[s,]['valid']==layers[s,]['equal_gap'] and k=='m':
            assert {**x,'score':'gap'}==aud[s,'gap',h]
    print('005 linkage, controls, masks, cost, four-way counts and deletions verified')
if __name__=='__main__':main()
