"""Independent integer checks and gates. No study code or private data imported."""
from pathlib import Path
from collections import Counter
import csv,json,hashlib,math
root=Path(__file__).resolve().parents[2]
r=root/'reports/009'
def load(n):
    with (r/(n+'.csv')).open(encoding='utf8') as f:
        return [{k:int(x) if x.lstrip('-').isdigit() else x for k,x in row.items()} for row in csv.DictReader(f)]
def ind(n,keys):
    ls=load(n)
    d={tuple(x[k] for k in keys.split()):x for x in ls}
    assert len(d)==len(ls)
    return d
def near(v,a,b):
    assert (v=='NA' if not b else abs(float(v)-a/b)<1e-12)
def exact(blocks):
    d=Counter({0:1})
    for p in blocks:
        assert sum(p.values())==20
        for _ in range(20):
            m=Counter()
            for a,n in d.items():
                for b,c in p.items():m[a+b]+=n*c
            d=m
    total=20**(20*len(blocks))
    assert sum(d.values())==total
    def q(k):
        s=0
        for i,x in sorted(d.items()):
            s+=x
            if 40*s>=k*total:return i
    e=sum(i*n for i,n in d.items())
    assert e%total==0
    return [q(1),q(39)],e//total,d.keys()

def verify():
    assert __debug__
    if (r/'FILES.csv').exists():
        for x in load('FILES'):
            p=(root/x['path']).resolve()
            assert p.is_relative_to(root)
            b=p.read_bytes().replace(b'\r\n',b'\n')
            assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256']
    for n,h in json.loads((r/'lock.json').read_bytes())['code'].items():
        assert hashlib.sha256((root/'tools/009'/n).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h
    funnel=load('funnel')
    for k,v in dict(pool=1246,old=112,new=224,prior=336,selected=140).items():assert sum(x[k] for x in funnel)==v
    assert sorted(x['selected'] for x in funnel)==[0]+[20]*7
    for x in funnel:assert x['pool']==sum(x[k] for k in ['prior','overlap','cap9','repeat','selected'])
    for x in load('cuts'):
        assert float(x['threshold']).hex()==x['hex'] and x['errors']==x['fp']+x['fn']
        assert x['n']==sum(x[k] for k in ('tp','tn','fp','fn'))
    if not (r/'summary.csv').exists():return dict(status='not_measured')
    checks=json.loads((r/'checks.json').read_bytes())
    assert checks['fit_at']<=checks['sample_at']<=checks['at']<=checks['score_at']
    assert checks['ordered'] and checks['new_overlap']==[0,0,0]
    z=ind('summary','scope arm')
    pair=ind('paired','scope a b')
    services=sorted({s for s,a in z if s.startswith('s_')})
    dom=sorted({s[2:] for s,a in z if s.startswith('d_')})
    assert len(dom)==5 and len(services)==7 and z['all','BA.g']['n']==140 and z['reduced','BA.g']['n']==100
    for data in [z,pair,ind('oracle','scope arm')]:
        for (s,*keys),x in data.items():
            if s!='all':continue
            for k,v in x.items():
                if type(v)!=int:continue
                for hs in [services,['d_'+d for d in dom],['empty','nonempty'],['reduced','s_Homes_1','s_Hotels_2']]+[['d_'+d,'drop_'+d] for d in dom]:
                    assert v==sum(data[(h,*keys)][k] for h in hs)
    for x in [*z.values(),*load('oracle')]:
        assert x['correct']==x['keys']-x['same_wrong']==x['empty']-x['false_empty']+x['nonempty_ok']
        assert x['absent']+x['requested']==2*x['n'] and x['requested']==x['supplied']+x['missing']
        assert x['raw_extra']==x['extra']+x['removed_extra'] and x['raw_wrong']==x['wrong']+x['removed_wrong']
        assert x['raw_ok']==x['supplied']-x['wrong']+x['removed_ok']
        for a,b in zip('correct keys same_wrong false_empty nonempty_ok extra missing wrong removed_extra removed_ok removed_wrong kept_wrong'.split(),
                      'n n n empty nonempty absent requested supplied raw_extra raw_ok raw_wrong raw_wrong'.split()):
            near(x[a+'_rate'],x[a],x[b])
    for (h,a,b),x in pair.items():
        assert x['n']==x['both']+x['neither']+x['left']+x['right']
        assert x['both']+x['left']==z[h,a]['correct'] and x['both']+x['right']==z[h,b]['correct']
        assert x['net']==x['left']-x['right'] and x['both']<=x['equal']<=x['both']+x['neither']
        near(x['pp'],100*x['net'],x['n'])
    for x in load('macro'):
        a,b,k=x['a'],x['b'],x['metric']
        vals=[z['d_'+d,b][k+'_rate'] if a=='arm' else pair['d_'+d,a,b][k]/pair['d_'+d,a,b]['n'] for d in dom]
        good=[float(v) for v in vals if v!='NA']
        assert len(good)==x['domains']
        near(x['rate'],sum(good),len(good))
    for x in load('cost'):assert x['calls']==x['needed_calls']+x['skipped']
    def net(h,b):return pair[h,'BA.g',b]['net']
    pos={d:net('d_'+d,'L4.BA') for d in dom}
    drop={d:net('drop_'+d,'L4.BA') for d in dom}
    criteria=[net('all','L4.BA')>=7,net('nonempty','L4.BA')>0,net('all','I.g')>=-3,net('nonempty','I.g')>=-1,
              z['all','BA.g']['extra']<z['all','BA']['extra'],sum(v>0 for v in pos.values())>=3,min(drop.values())>0]
    baselines={}
    for k in ['BA.field','BA.avg','BA.pos','BA.joint']:
        v=[-net(s,k) for s in ['all','nonempty']]
        baselines[k]=dict(diff=v,matches=min(v)>=0,close=min(v)>=-2)
    calc=dict(main=all(criteria) if z['nonempty','BA.g']['n'] else None,criteria=criteria,domains=pos,drop=drop,
        reduced=net('reduced','L4.BA'),alert=net('reduced','L4.BA')<=0,baselines=baselines,
        correct={a:x['correct'] for (h,a),x in z.items() if h=='all'},mechanism=None)
    m=ind('mechanism','kind scope state')
    for x in m.values():
        for k in ['raw','g','field']:
            assert x['n']==sum(x[k+'_'+f] for f in ['both','left','right','neither'])
            assert x[k+'_net']==x[k+'_left']-x[k+'_right']
            near(x[k+'_delta'],x[k+'_net'],x['n'])
            for side in ['l','r']:
                assert x['n']==sum(x[k+'_'+side+'_'+f] for f in ['ok','extra','miss','wrong'])
        assert x['raw_flips']==x['gone']+x['persisted']+x['reversed']
        assert x['g_flips']==x['appeared']+x['persisted']+x['reversed']
        assert x['n']==x['stable']+x['raw_flips']+x['appeared']
    if checks['mechanism']:
        def val(scope,k='g_net'):
            return m.get(('intervention',scope,'absent'),{}).get(k,0)
        assert val('all','n')==z['all','BA']['absent']
        dirs={o:val(o) for o in ['AB','BA']}
        ds={d:val('d_'+d) for d in dom}
        assert val('all')==sum(dirs.values())==sum(ds.values())
        calc['mechanism']=dict(Dg=val('all'),D0=val('all','raw_net'),directions=dirs,domains=ds,
           passes=val('all')>=5 and min(dirs.values())>0 and sum(v>0 for v in ds.values())>=3)
        upper=ind('upper','order')
        for x in load('repair'):
            assert x['rescue']<=upper[x['order'],]['upper']
            assert x['rescue']-x['harm']==x['net']==x['after']-x['base']
    intervals={}
    for x in load('bootstrap'):
        k=x['test']
        by={}
        for v in load('increments'):
            if v['test']==k:by.setdefault(v['service'],{})[v['value']]=v['count']
        assert len(by)==(5 if k=='reduced' else 7)
        q,expected,support=exact(by.values())
        if k in ('Dg','D0'):assert expected==calc['mechanism'][k]
        else:
            b=k if k!='reduced' else 'L4.BA'
            for h,block in by.items():
                y=pair['s_'+h,'BA.g',b]
                assert y['right']==block.get(-1,0) and y['left']==block.get(1,0)
            assert expected==net('all' if k!='reduced' else k,b)
        values=sorted(v['value'] for v in load('histogram') if v['test']==k for _ in range(v['count']))
        assert len(values)==10000 and set(values)<=support and [x['low'],x['high']]==[values[249],values[9749]]
        intervals[k]=dict(exact=q,sampled=[values[249],values[9749]],net=expected)
    calc['intervals']=intervals
    return calc
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True,indent=2))
