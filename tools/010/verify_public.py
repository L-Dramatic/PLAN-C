"""Independent public aggregate audit. Run from any directory without private inputs."""
import csv,json,math,hashlib
from pathlib import Path
from collections import defaultdict
from statistics import mean
R=Path(__file__).resolve().parents[2]/'reports/010'
def rows(n):
    with (R/(n+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
def num(x,j):return int(x[j])
def eq(a,b):assert math.isclose(float(a),float(b),abs_tol=1e-12),(a,b)
def main():
    assert __debug__
    if (R/'FILES.csv').is_file():
        for x in rows('FILES'):
            p=R.parents[1]/x['path']
            assert hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256'] and int(x['bytes'])==p.stat().st_size
            if x['rows']!='NA':assert len(rows(p.stem))==int(x['rows'])
    for x in rows('overlap'):assert all(int(x[k])==0 for k in ('source','folded','exact'))
    for x in rows('old'):
        assert x['required']==x['covered'] and int(x['missing_logits'])==0
        assert [num(x,j) for j in 'n correct supplied wrong extra missing removed'.split()]==(
            [112,57,42,7,69,2,432] if x['order']=='AB' else [112,40,43,2,105,1,400])
    support=rows('support')
    for o in ('AB','BA'):
        block=[x for x in support if x['order']==o]
        for j in ['positive','negative','n']:assert sum(int(x[j]) for x in block[1:])==int(block[0][j])
        for x in block[1:]:
            assert int(x['fit'])==(min(int(x[j]) for j in ['positive','negative'])>=2)
            assert int(x['common'])==all(int(y['fit']) for y in support if (x['service'],x['field'])==(y['service'],y['field']))
            assert (x['prefer']=='S')==(int(x['front_strings'])>8)
    z={(x['batch'],x['scope'],x['arm']):x for x in rows('summary')}
    p={(x['batch'],x['scope'],x['a'],x['b']):x for x in rows('paired')}
    def val(a,key='correct',n='009',h='all'):return int(z[n,h,a][key])
    parts=[h for n,h,a in z if h.startswith('s_') and n=='009' and a=='E']
    dom=[h for n,h,a in z if h.startswith('d_') and n=='009' and a=='E']
    assert len(parts)==7 and len(dom)==5
    sets=[parts,dom,['empty','nonempty'],['reduced','s_Homes_1','s_Hotels_2'],['posthoc','s_Buses_2','s_Hotels_2']]+[[h,'drop_'+h[2:]] for h in dom]
    for (n,h,a),x in z.items():
        assert val(a,'keys',n,h)==val(a,'correct',n,h)+val(a,'same_wrong',n,h)
        assert val(a,'supplied',n,h)+val(a,'missing',n,h)==val(a,'requested',n,h)
        if h=='all':
            for k in list(x)[3:]:
                if k.endswith('_rate'):continue
                for ls in sets:assert sum(val(a,k,n,t) for t in ls)==int(x[k])
    for (n,h,a,b),x in p.items():
        both,left,right,neither,equal,net=[num(x,j) for j in ['both','left','right','neither','equal','net']]
        assert both<=equal<=both+neither and left-right==net
        assert both+left+right+neither==int(x['n']) and both+left==val(a,'correct',n,h) and both+right==val(b,'correct',n,h)
        eq(x['pp'],net*100/int(x['n']))
        if h=='all':
            for k in ['both','left','right','neither','equal','net']:
                assert sum(int(p[n,t,a,b][k]) for t in parts)==int(x[k])
    matrix={}
    for x in rows('matrix'):
        n,o=x['batch'],x['use']
        a='.'.join(x[k] for k in ['mode','fit','use'])
        assert int(x['C'])==val(a,n=n)==val('O.'+o,n=n)-int(x['gap'])
        matrix[n+'_'+a]=int(x['C'])
    assert all(val(a)==v for a,v in [('AB.g',109),('L4.AB',116),('O.AB',131),('F.BA.BA',129),('F.BA.AB',103)])
    for b,lo,hi,rlo,rhi in [('L4.BA',13,17,1,5),('I.g',6,11,0,5)]:
        r=p['009','all','F.BA.BA',b]
        assert lo<=int(r['left'])<=hi and rlo<=int(r['right'])<=rhi
    for name,keys in [('bootstrap',['batch','a','b']),('shuffle',['rule','order','metric'])]:
        hist=defaultdict(list)
        key=lambda x:tuple(x[j] for j in keys)
        for x in rows(name+'_hist'):hist[key(x)].extend([int(x['value'])]*int(x['count']))
        for x in rows(name):
            vs=sorted(hist[key(x)])
            assert len(vs)==int(x['reps'])==10000
            for j,v in [('avg',mean(vs)),('lo',vs[249]),('hi',vs[9749])]:eq(x[j],v/int(x['scale']))
    e={(x['rule'],x['order'],x['scope']):x for x in rows('effect')}
    gates={}
    for (m,o,h),x in e.items():
        if h.startswith('s_'):
            assert num(x,'n')==20
            for key,t,d in [('H20','Td','d'),('Hobj20','Twd','wd')]:
                assert 20*num(x,t)-num(x,'T')*num(x,d)==num(x,key)
                if num(x,'constant'):assert num(x,key)==0
        else:
            ls=[j for j in parts if (h=='all' or (h.startswith('d_') and j.startswith('s_'+h[2:]+'_')) or
                (h.startswith('drop_') and not j.startswith('s_'+h[5:]+'_')) or
                (h=='reduced' and j not in ['s_Homes_1','s_Hotels_2']) or
                (h=='posthoc' and j not in ['s_Buses_2','s_Hotels_2']))]
            for j in list(x)[3:]:eq(x[j],sum(float(e[m,o,i][j]) for i in ls))
        eq(x['H'],num(x,'H20')/20)
        eq(x['Hobj'],num(x,'Hobj20')/20)
        eq(x['expected'],num(x,'Z')+num(x,'Td')-float(x['H']))
        eq(x['expected_obj'],num(x,'wZ')+num(x,'Twd')-float(x['Hobj']))
        if h=='all':
            pos=sum(num(e[m,o,i],'Hobj20')>0 for i in dom)
            used=sum(num(e[m,o,i],'active')>0 for i in dom)
            least=min(num(e[m,o,'drop_'+i[2:]],'Hobj20') for i in dom)
            gates[m+'_'+o]=dict(positive=pos,active_domains=used,min_deleted=least/20,
                pass_screen=used>2 and pos>=3 and least>0 and min(num(x,'H20'),num(x,'Hobj20'))>0)
    b={(x['rule'],x['order']):x for x in rows('branch') if x['stratum']=='all'}
    for (m,o),x in b.items():
        assert sum(num(x,k) for k in 'both onlyS onlyZ neither'.split())==140
        assert num(x,'upper')==num(x,'object')+num(x,'rescue')==num(x,'best')-num(x,'blocked')
        if m!='same':
            g=e[m,o,'all']
            assert num(x,'natural')==num(g,'Z')+num(g,'Td')
            assert num(x,'object')==num(g,'wZ')+num(g,'Twd')==val(o+'.g' if m=='g' else 'F.BA.'+o)
    for m,vs in [('g',[41,14,25,16]),('F',[42,11,27,16])]:
        assert [sum(num(b[m,o],k) for o in ['AB','BA']) for k in ['risk','exposed','help','saved']]==vs
    assert [sum(num(b['g',o],k) for o in ['AB','BA']) for k in 'both onlyS onlyZ neither different'.split()]==[13,66,0,201,0]
    for o,delta,repair,ug,uf in [('BA',10,-7,129,132),('AB',-8,5,125,120)]:
        assert num(e['g',o,'all'],'Td')==delta and val('repair.'+o)-val(o+'.g')==repair
        assert num(b['g',o],'upper')<=ug and num(b['F',o],'upper')<=uf
    assert [sum(num(e['g',o,'all'],k) for o in ['AB','BA']) for k in ['constant','mode_agree']]==[6,262]
    for x in rows('ranking'):
        keys=[a+b for a in 'WLT' for b in 'WLT']
        assert sum(num(x,k) for k in keys)==num(x,'pairs')
        if x['pairs']!='0':
            for i,j in enumerate('SZ'):
                eq(x['auc'+j],sum({'W':1,'L':0,'T':.5}[k[i]]*num(x,k) for k in keys)/num(x,'pairs'))
    NE='nonempty_ok'
    explain=val('F.AB.AB')-val('F.BA.AB')>=6 and val('F.AB.AB',NE)>=val('F.BA.AB',NE)
    stable=all(val('F.BA.BA',k,'007')>=val('BA.g',k,'007') for k in ['correct',NE])
    center=all(val('center.BA')>=val(a+'BA')+2 and val('center.BA',NE)>=val(a+'BA',NE) and
        val('center.AB')>=val(a+'AB') for a in ['F.BA.','mean.'])
    print(json.dumps(dict(matrix=matrix,association=gates,explains_AB_loss=explain,stable_007=stable,
        additional_branch=center,pair_rows=len(p),summary_rows=len(z)),sort_keys=True,indent=2))
if __name__=='__main__':main()
