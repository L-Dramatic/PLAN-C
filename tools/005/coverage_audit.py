"""Independent public reconstruction from marginal sums and coverage classes."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify_public import verify,rows
def main():
    out=verify()
    sums={}
    for r in rows('coverage'):
        j,k,sw,t=[r[x] for x in ['group','metric','swap','service']]
        tag='/'.join(['all',k,j,sw])
        z=sums.setdefault(tag,[0]*6)
        for i,name in enumerate('c0_none c0_mixed c0_all c1_none c1_mixed c1_all'.split()):
            z[i]+=int(r[name])
        q,=[d for d in rows('diagnostics') if (d['scope'],d['group'],d['metric'],d['swap'],d['service'])==('all',j,k,sw,t)]
        a,b,c,d,e,f=[int(r[x]) for x in 'c0_none c0_mixed c0_all c1_none c1_mixed c1_all'.split()]
        assert [a,b+c,d,e+f,b+e,c+f]==[int(q[x]) for x in ['neither','W','reverse','both','mixed','always']]
    for k,(a,b,c,d,e,f) in sums.items():
        z=out['diagnostics'][k]
        assert z['n']==a+b+c+d+e+f and z['O']==b+c+e+f and z['W']==b+c
        print(k,z['O'],z['F'],z['H'],z['B'],z['G'],z['W'])
    for name in ['summary','lexical']:
        table={(r['stratum'],r['arm']):r for r in rows(name)}
        for (h,k),r in table.items():
            if h!='all':continue
            for col in r.keys()-{'stratum','arm'}:
                for prefix in ['L4_','shape_','d_','s_']:
                    assert sum(int(v[col]) for (s,a),v in table.items() if a==k and s.startswith(prefix))==int(r[col])
                assert table['no_default',k][col]==r[col]
    print('public crosschecks passed')
if __name__=='__main__':main()
