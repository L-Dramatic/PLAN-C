"""Reconstruct decisions using only public counts and Python standard library."""
import csv,json,hashlib,sys,math
from pathlib import Path
R=Path(__file__).resolve().parents[2]/'reports/015'
def digest(p):return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
def parse(x):
    try:return int(x)
    except ValueError:
        try:return float(x)
        except ValueError:return x
def rows(n):
    with (R/(n+'.csv')).open(encoding='utf8') as f:return [{k:parse(v) for k,v in r.items()} for r in csv.DictReader(f)]
def read(n):return json.loads((R/(n+'.json')).read_bytes())
def verify():
    assert __debug__
    if (R/'FILES.csv').exists():
        for x in rows('FILES'):assert digest(R.parents[1]/x['path'])==x['sha256']
    lock=read('lock')
    check=read('checks')
    assert check['seal']['freeze']==digest(R/'lock.json')
    for n,h in lock['code'].items():assert digest(Path(__file__).parent/n)==h
    assert lock['at']<check['seal']['at']<check['scored']['at']<check['informed']['at']<check['independent']['at']
    for n,c in check['public'].items():assert len(rows(n))==c
    access=rows('access')
    assert len(access)==20 and all(len({r[k] for r in access if r['job']==j})==1 for j in {r['job'] for r in access} for k in ['training','queries','learned','output','access'])
    s,h=[{(r['scope'],r['mode'],r['arm']):r for r in rows(n)} for n in ['summary','H0']]
    ds=['Restaurants','RentalCars','Music']
    for (g,m,a),r in s.items():
        assert r['n']==r['tp']+r['tn']+r['fp']+r['fn']==r['correct']+r['missing']+r['extra']+r['wrong']
        assert r['writes']==r['tp']+r['extra'] and r['filled_ok']==r['correct']-r['tn']
        assert r['accuracy']==r['correct']/r['n'] and r['loss3']==r['loss1']+2*r['wrong']
        if g=='all':
            for k in ['n','correct','extra','missing','wrong','tp','tn','fp','fn','explicit_ok','other_ok']:
                assert sum(s[d,m,a][k] for d in ds)==r[k]==s['hit',m,a][k]+s['nohit',m,a][k]
                assert r[k]-s[ds[0],m,a][k]==s['noRestaurants',m,a][k]
    for (g,m,a),r in h.items():
        assert r['n']==r['both']+r['pos_only']+r['neg_only']+r['neither']
        assert r['both']+r['pos_only']==r['positive'] and r['both']+r['neg_only']==r['negative']
        if g=='all':assert sum(h[d,m,a]['both'] for d in ds)==r['both']
    for n,tab,key in [('paired',s,'correct'),('pair_contrast',h,'both')]:
        for r in rows(n):
            g,m=r['scope'],r['mode']
            assert r['both']+r['left']==tab[g,m,r['a']][key] and r['both']+r['right']==tab[g,m,r['b']][key]
            assert r['n']==sum(r[k] for k in ['left','right','both','neither'])
            assert r['net']==r['left']-r['right'] and abs(r['pp']-100*r['net']/r['n'])<1e-10
    for r in rows('transition'):
        for x in ['correct','missing','wrong','extra']:
            assert sum(r[x+'_'+y] for y in ['correct','missing','wrong','extra'])==s[r['scope'],'strict','A-U'][x]
            assert sum(r[y+'_'+x] for y in ['correct','missing','wrong','extra'])==s[r['scope'],'strict',r['arm']][x]
    rec={(r['scope'],r['arm']):r for r in rows('recovery')}
    for (g,a),r in rec.items():
        assert r['T']-r['FP']==r['net'] and r['T']+r['wrong']+r['missing']==r['required']
        assert h[g,'strict',a]['positive']==r['T']
        if g=='all':assert r['net']+r['explicit_ok']+r['empty']==s['nohit','strict',a]['correct']
    def val(a,m='strict',g='all'):return s[g,m,a]['correct']
    def pair(a):return h['all','strict',a]['both']
    def eq(a):return val(a,'equiv')
    def gain(a,b):return [val(a)-val(b),pair(a)-pair(b),eq(a)-eq(b),val(a,g='noRestaurants')-val(b,g='noRestaurants')]
    def pick(n,**kw):
        result,=[r for r in rows(n) if all(r[k]==v for k,v in kw.items())]
        return result
    for a,b in [('J','A-U'),('J-excl','A-U'),('R-U','A-U'),('R-T','A-T')]:
        assert all(s['all','strict',a][k]==s['all','strict',b][k] for k in ['tp','fp','fn','tn'])
    cross=pick('cross',scope='Restaurants')
    rr=rec['Restaurants','A-U']
    kk=rec['Restaurants','K-U']
    low=kk['T']-rr['missing']
    high=kk['T']
    assert low==8 and high==13 and cross['correct_correct']==kk['wrong']==0
    intervals={}
    spill=sum(min(rec[d,'K-U']['wrong'],rec[d,'A-U']['T']) for d in ds[1:])
    assert pick('legacy',scope='all',unit='positive')['both']==sum(rec[d,'K-U']['T'] for d in ds[1:])
    assert rec['all','A-U']['missing']+rec['all','A-U']['explicit']-rec['all','A-U']['explicit_ok']==s['all','strict','A-U']['missing']
    default_risk=s['explicit','strict','K-U']['wrong']
    for a,x,y in [('J-rest',0,0),('J',spill+default_risk,spill)]:
        l,u=val('A-U')+low-x,val('A-U')+high
        p,q=pair('A-U')+low-y,pair('A-U')+high
        intervals[a]=dict(strict=[l,u],H0=[p,q],inside=l<=val(a)<=u and p<=pair(a)<=q)
    o=pick('oracle',scope='all')
    b=pick('oracle',scope='H0')
    assert all(x['mapping']==x['fixed']+x['best'] for x in [o,b])
    assert o['union']==val('A-U')+pick('legacy',scope='all',unit='dialog')['left']
    assert b['union']==h['all','strict','A-U']['positive']+pick('legacy',scope='all',unit='positive')['left']
    assert pick('union')['pair_best']==pair('A-U')+pick('legacy',scope='all',unit='pair')['left']
    assert o['presence']==s['all','strict','A-U']['tp']+s['all','strict','A-U']['tn']
    rfix=pick('repairs',scope='all',arm='R-U')['wrong_correct']
    rg=gain('R-U','A-U')
    def rf(g):return [pick('repairs',scope=g,arm='G-U')['missing_correct'],rec[g,'G-U']['FP']-rec[g,'R-U']['FP']]
    r,f=rf('all')
    nr,nf=rf('noRestaurants')
    gg=gain('G-U','R-U')
    coverage={}
    hist={}
    for a in ['R-T','R-U','G-T','G-U']:
        line=pair(a)>=30 and val(a)>288 and eq(a)>=296
        cost=val(a)>=307 and eq(a)>=312 and rec['all',a]['net']>=16
        coverage[a]=dict(line=line,cost=cost,both=line and cost)
        if a.endswith('U'):
            z=gain(a,a[0]+'-T')
            hist[a]=dict(gain=z,passed=z[0]>=5 and z[1]>=5 and z[2]>=0 and z[3]>0)
    return dict(scores={a:[val(a),eq(a),pair(a)] for a in lock['arms']},intervals=intervals,
      R=dict(fixed=rfix,gain=rg,passed=rfix>=7 and rg[1]>=5 and min(rg[0],rg[2])>=0),
      G=dict(r=r,f=f,outside=[nr,nf],concentrated=nr<=nf,gain=gg,passed=r>=5 and r>f and gg[1]>0 and min(gg[0],gg[2])>=0),
      sensitive=2*(pair('J-excl')-pair('A-U'))<pair('J')-pair('A-U'),coverage=coverage,history=hist,
      oracle_checks=[o['candidate']<=310,o['equiv']<=315,b['candidate']==16,o['presence']==324,b['presence']==30,o['union']==326,b['union']==29,pick('union')['pair_best']==28],
      residual={d:pick('residual',scope=d)['unrecovered'] for d in ['all',*ds,'text']})
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True))
