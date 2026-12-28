"""Public, standard-library verification. No access to original data or model."""
from pathlib import Path
import hashlib,math,json,csv
from fractions import Fraction
from collections import defaultdict
from statistics import mean
root=Path(__file__).resolve().parents[2]
r=root/'reports/011'
def rows(n):
    with (r/(n+'.csv')).open(encoding='utf8') as f:
        return [{j:int(v) if v.lstrip('-').isdigit() and j!='batch' else v for j,v in x.items()} for x in csv.DictReader(f)]
def index(n,keys):
    ls=rows(n)
    d={tuple(x[j] for j in keys.split()):x for x in ls}
    assert len(d)==len(ls)
    return d
def read(n):return json.loads((r/(n+'.json')).read_bytes())
def eq(a,b):
    if a=='NA' or b=='NA':assert a==b
    else:assert abs(float(a)-float(b))<1e-10,(a,b)
def ratio(x,n):return x/n if n else 'NA'
def main():
    assert __debug__
    if (r/'FILES.csv').exists():
        for z in rows('FILES'):
            p=root/z['path']
            raw=p.read_bytes().replace(b'\r\n',b'\n')
            assert len(raw)==z['bytes'] and hashlib.sha256(raw).hexdigest()==z['sha256']
            if z['rows']!='NA':assert len(rows(p.stem))==z['rows']
    lock=read('lock')
    for name,d in lock['code'].items():
        assert hashlib.sha256((root/'tools/011'/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==d
    for key,v in lock['thresholds'].items():assert v.hex()==lock['prior']['thresholds'][key]
    for z,ref in zip([x for x in rows('historical') if x['service']=='all'],[(64,52,61,60,9),(40,33,37,37,4)],strict=True):
        assert tuple(z[j] for j in 'n G C P win'.split())==ref and z['n']==z['equal'] and z['loss']==z['add_missing']==0
    assert len(rows('sources'))==22
    primary=['Flights_3','Hotels_4']
    sizes={}
    for z in rows('funnel'):
        t=z['service']
        assert z['method']==lock['upper'][t]
        assert z['consistent']==z['prior']+z['repeat']+z['selected']
        assert z['single']>=z['first']>=z['unique_call']>=z['method']>=z['user']>=z['active']>=z['consistent']
        sizes[t]=z['selected']
    sizes['main']=sum(sizes[t] for t in primary)
    checks=read('checks')
    assert sizes['main']*5+2*sizes['Hotels_1']+sizes['Restaurants_2']==checks['expected']<=713
    assert sum(sizes.values())-sizes['main']==checks['selected']<=194
    z=index('summary','scope arm')
    risk=index('risk','scope order')
    pairs=index('paired','scope stratum a b')
    def delta(t,x,y,k='correct'):return z[t,x][k]-z[t,y][k]
    for (t,x),v in z.items():
        n=sizes[t]
        assert v['n']==v['empty']+v['nonempty']==n and v['correct']==v['keys']-v['same_wrong']
        assert v['nonempty_ok']+v['empty']-v['false_empty']==v['correct']
        assert v['requested']+v['absent']==2*n and v['supplied']+v['missing']==v['requested']
        assert v['upper']==v['correct']+v['filter_loss']==n-v['unreachable']==z[t,x.split('.')[0]+'.O']['correct']
        assert v['filter_loss']>=0
        for k,d in dict(correct='n',keys='n',same_wrong='n',false_empty='empty',nonempty_ok='nonempty',extra='absent',missing='requested',wrong='supplied').items():
            eq(v[k+'_rate'],ratio(v[k],v[d]))
        if t=='main':
            for k in list(v)[2:]:
                if not k.endswith('_rate'):assert sum(z[s,x][k] for s in primary)==v[k]
    for (t,g,x,y),v in pairs.items():
        n=v['n']
        assert n==sum(v[q] for q in ['both','left','right','neither'])
        assert v['both']<=v['equal']<=v['both']+v['neither'] and v['different']==n-v['equal']
        assert v['left']-v['right']==v['net']
        eq(v['pp'],ratio(100*v['net'],n))
        for arm,d in [(x,'left'),(y,'right')]:
            q=z[t,arm]
            assert n==q['n' if g=='all' else g]
            assert v['both']+v[d]==dict(all=q['correct'],empty=q['empty']-q['false_empty'],nonempty=q['nonempty_ok'])[g]
    for (t,o),v in risk.items():
        G,C=o+'.G',o+'.C'
        assert v['need']+v['absent']==v['n']==sizes[t]
        assert v['net']==delta(t,C,G)==pairs[t,'all',C,G]['net']
        assert v['changed']==v['deleted_wrong']+v['L']+v['deleted_extra']==pairs[t,'all',C,G]['different']
        assert v['changed']==delta(t,C,G,'missing')+delta(t,G,C,'extra')
        assert v['deleted_extra']==delta(t,G,C,'extra') and v['deleted_wrong']==delta(t,G,C,'wrong')
        assert 0<=v['L']<=v['R']<=v['need'] and v['net']<=v['deleted_extra']
        eq(v['loss_rate'],ratio(v['L'],v['R']))
        eq(v['zero_upper'],1-.05**(1/v['R']) if v['R'] and not v['L'] else 'NA')
        if t=='main':
            for k in 'need absent R L extra changed net deleted_extra deleted_wrong lostT'.split():
                if k=='lostT' and o=='AB':assert v[k]=='NA' and all(risk[s,o][k]=='NA' for s in primary)
                else:assert sum(risk[s,o][k] for s in primary)==v[k]
        if (t,o+'.Uhigh') in z:
            for x,y in zip(['G','C','Ulow','Uhigh'],['C','Ulow','Uhigh','D']):
                assert delta(t,o+'.'+x,o+'.'+y,'extra')>=0 and delta(t,o+'.'+y,o+'.'+x,'missing')>=0
    fields=index('fields','scope arm field')
    for (t,arm),x in z.items():
        for k in ('extra','missing','supplied','wrong','absent'):
            assert sum(fields[t,arm,j][k] for j in 'AB')==x[k]
    for (t,o),x in risk.items():
        before=fields[t,o+'.G','B']
        assert x['R']==before['supplied']-before['wrong'] and x['need']==before['need']
        assert x['L']==x['R']-(fields[t,o+'.C','B']['supplied']-fields[t,o+'.C','B']['wrong'])
        if x['lostT']!='NA':
            assert x['lostT']==x['R']-(fields[t,o+'.T','B']['supplied']-fields[t,o+'.T','B']['wrong'])
    for x in rows('bands'):
        if x['band']=='change':
            v=risk['main',x['order']]
            assert x['n']==v['changed'] and x['A_absent']-x['A_ok']==v['net']
            assert x['ok']==v['L'] and x['wrong']==v['deleted_wrong']
        assert x['n']==sum(x[k] for k in ['absent','ok','wrong','missing'])
    for x in rows('switch'):
        t,o=x['scope'],x['variant']
        assert x['n']==x['raw_same']+x['appear']+x['vanish']+x['different']
        assert x['decision']>=x['filter_flip']
        for name in ('G','C','O','raw'):assert x[name+'_gain']-x[name+'_loss']==delta(t,o+'.'+name,'BA.'+name)
        assert x['delta_diff']==risk[t,o]['net']-risk[t,'BA']['net']
    for x in rows('decomposition'):
        assert x['gain']-x['loss']==x['net']==risk[x['scope'],x['order']]['net']
        assert x['gain']==pairs[x['scope'],'all',x['order']+'.C',x['order']+'.G']['left']
    hist=defaultdict(list)
    for x in rows('histogram'):hist[x['left_arm'],x['right_arm']].extend([x['value']]*x['count'])
    for x in rows('bootstrap'):
        u,v=x['left_arm'],x['right_arm']
        a=sorted(hist[u,v])
        assert len(a)==10000==x['reps'] and a[249]==x['lo'] and a[9749]==x['hi']
        assert x['net']==delta('main',u,v)
        eq(x['equal_pp'],100*mean(delta(t,u,v)/sizes[t] for t in primary))
    answer={}
    for o in ['BA','V']:
        if ('main',o) not in risk:
            answer[o]='incomplete'
            continue
        block=[risk[t,o] for t in primary]
        enough=all(v['n']>=15 and v['need']>=3 and v['absent']>=5 and v['R']>=3 for v in block) and risk['main',o]['R']>=10
        passed=all(v['net']>0 and v['L']==0 for v in block) and all(delta(t,o+'.C',o+'.G','nonempty_ok')>=0 for t in primary)
        if o=='BA':passed&=risk['main',o]['net']>=max(3,math.ceil(Fraction(sizes['main'],25)))
        answer[o]='insufficient' if not enough else 'pass' if passed else 'fail'
    answer['T']=answer['BA']
    if answer['BA'] in ['pass','fail']:
        ok=True
        for n in ['C','X','Ulow','Uhigh']:
            x=pairs['main','all','BA.T','BA.'+n]
            ok&=x['different']>0 and x['net']>=2 and delta('main','BA.T','BA.'+n,'nonempty_ok')>=0
        ok&=all(delta(t,'BA.T','BA.C')>=0 and not risk[t,'BA']['lostT'] for t in primary)
        answer['T']='pass' if ok else 'fail'
    assert all(answer[k]==read('results')[k] for k in answer)
    print(json.dumps(dict(gates=answer,dialogs=sizes,counts={o:[v['R'],v['L'],v['net']] for (t,o),v in risk.items() if t=='main'},
        summary=len(z),paired=len(pairs),bootstrap=len(hist),historical=104),sort_keys=True,indent=2))
if __name__=='__main__':main()
