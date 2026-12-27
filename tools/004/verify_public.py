"""Independent aggregate replay with only the standard library."""
from pathlib import Path
import json,csv,hashlib
ROOT=Path(__file__).resolve().parents[2]
R=ROOT/'reports/004'
def rows(n):
    with (R/(n+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
def main():
    if (R/'FILES.csv').exists():
        for row in rows('FILES'):
            p=ROOT/row['path']
            raw=p.read_bytes().replace(b'\r\n',b'\n')
            assert p.resolve().is_relative_to(ROOT) and len(raw)==int(row['bytes'])
            assert hashlib.sha256(raw).hexdigest()==row['sha256']
    data=rows('patterns')
    summary={(r['tool'],r['arm']):r for r in rows('summary')}
    static={(r['tool'],r['metric']):r for r in rows('static')}
    arms='RAB RBA ARB ABR BRA BAR U display vote literal'.split()
    assert len(static)==16 and len(summary)==90
    result={}
    for kind,col in [('correct','exact'),('keys','keys')]:
        hs=[]
        O=F=always=0
        for b in range(1,9):
            block='T'+str(b)
            counts=[0]*63
            o=every=n=0
            for r in data:
                if r['tool']!=block:continue
                bits=list(map(int,r[col]))
                permutation=list(map(int,r['priority']))
                eq=list(map(int,r['equal']))
                assert sorted(permutation)==list(range(6)) and len(bits)==len(eq)==6
                assert all(bits[x]==bits[i] and eq[x]==x and x<=i for i,x in enumerate(eq))
                weight=int(r['count'])
                assert weight>0 and set(bits)<={0,1}
                o+=weight*max(bits)
                every+=weight*min(bits)
                n+=weight
                for m in range(1,64):
                    active=[j for j in range(6) if m&(1<<j)]
                    pick=min(active,key=permutation.index)
                    counts[m-1]+=bits[pick]*weight
            assert n==14
            f=max(counts)
            s=static[block,kind]
            assert counts==[int(s['m'+str(j)]) for j in range(1,64)]
            for field,v in dict(O=o,F=f,H=o-f,always=every,never=n-o,mixed=o-every,
                                ties=counts.count(f),mask=counts.index(f)+1).items():
                assert int(s[field])==v
            for m,k in zip([1,2,4,8,16,32,63],arms):
                assert counts[m-1]==int(summary[block,k][kind])
            hs.append(o-f)
            O+=o
            F+=f
            always+=every
        result[kind]=dict(O=O,F=F,H=O-F,H_rate=(O-F)/112,by_tool=hs,positive=sum(h>0 for h in hs),
            drop_largest=O-F-max(hs),always=always,never=112-O,mixed=O-always)
    for a in arms:
        s=summary['all',a]
        for k in s.keys()-{'arm','tool'}:
            assert int(s[k])==sum(int(summary['T'+str(i),a][k]) for i in range(1,9))
        assert int(s['correct'])+int(s['same_keys_wrong'])==int(s['keys'])
        assert int(s['correct'])-int(summary['all','U']['correct'])==int(s['rescue'])-int(s['harm'])
        assert int(s['keys'])>=112-int(s['omit'])-int(s['extra'])
        p=[x for x in rows('pairs') if x['arm']==a]
        assert len(p)==4
        for k in ['n','equal','both','left','right','neither']:
            assert int(p[-1][k])==sum(int(r[k]) for r in p[:-1])
        assert all(int(r['n'])==sum(int(r[k]) for k in ('both','left','right','neither')) for r in p)
    for r in rows('reach'):
        b,l,h,e=[int(r[k]) for k in ['both','fixed_only','u_only','neither']]
        assert b+l+h+e==112 and b+h==int(summary['all','U']['correct'])
        assert int(r['lost'])==h+e and int(r['shared_prefix_success'])<=int(r['also_u_correct'])<=min(h,int(r['u_reachable']))
        if r['arm']!='any':assert b+l==int(summary['all',r['arm']]['correct'])
    result['scores']={a:int(summary['all',a]['correct']) for a in arms}
    result['gap']={a:result['correct']['O']-result['scores'][a] for a in ['vote','literal']}
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
