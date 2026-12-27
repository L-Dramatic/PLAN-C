"""Additional post-freeze aggregate consistency checks. No study imports."""
import csv,json,hashlib
from pathlib import Path
from collections import Counter
root=Path(__file__).resolve().parents[2]
r=root/'reports/009'
def rows(n):
    with (r/(n+'.csv')).open(encoding='utf8') as f:return [{k:int(v) if v.lstrip('-').isdigit() else v for k,v in x.items()} for x in csv.DictReader(f)]
def run():
    assert __debug__
    lock=json.loads((r/'lock.json').read_bytes())
    for n,h in lock['worker'].items():
        name=Path(n).name
        stage='009' if name in ('branch.py','run.py') else '007' if name=='boundary.py' else '005'
        data=(root/'tools'/stage/name).read_bytes().replace(b'\r\n',b'\n')
        assert hashlib.sha256(data).hexdigest()==h
    for n,h in lock['prior'].items():
        assert hashlib.sha256((root/'reports'/n.zfill(3)/'FILES.csv').read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h
    old={x['arm']:x for x in rows('old')}
    assert old['BA']['correct']==40 and old['BA']['supplied']==old['I']['supplied']==43
    assert old['BA']['extra']==105
    for x in rows('cuts'):
        if x['group'] in ('avg','joint'):
            assert x['tp']+x['fn']==43 and x['fp']+x['tn']==105
    s={(x['scope'],x['arm']):x for x in rows('summary')}
    m={(x['kind'],x['scope'],x['state']):x for x in rows('mechanism')}
    assert len(s)==420
    def filled(k):
        v=s['all',k]
        return v['extra']+v['supplied']
    for x in rows('changes'):
        assert x['opened']-x['closed']==filled(x['arm'])-filled(x['base'])
    for x in rows('decision_checks'):
        assert x['n']==280 and x['strings']==filled(x['arm'])
    def total(kind,sub,mode,side,stat):
        return m[kind,sub,'all'][mode+'_'+side+'_'+stat]
    for stat in ['extra','miss','wrong']:
        for mode in ['raw','g','field']:
            for name in ['AB','BA']:
                a,b=name
                arm=name+('' if mode=='raw' else '.'+mode)
                assert total('order',a,mode,'l',stat)+total('order',b,mode,'r',stat)==s['all',arm]['missing' if stat=='miss' else stat]
    for (kind,h,state),z in m.items():
        if h!='all':continue
        groups=[['A','B'],['focus','others'],['d_'+d for d in ['Buses','Flights','Homes','Hotels','Restaurants']]]
        if kind=='intervention':groups.extend([['AB','BA'],['front_ok','front_error'],['front_given','front_absent']])
        for subset in groups:
            if not all((kind,k,state) in m for k in subset):continue
            for k,v in z.items():
                if type(v)==int:assert sum(m[kind,label,state][k] for label in subset)==v
    for x in rows('paired'):
        if x['a']=='BA.g':
            assert x['both']+x['left']==s[x['scope'],'BA.g']['correct']
    for x in rows('repair'):
        assert x['base']==s['all',x['order']+'.g']['correct'] and x['calls']==x['trigger']
    print('worker, history, old fits, changes, mechanism marginals and repairs verified')
if __name__=='__main__':run()
