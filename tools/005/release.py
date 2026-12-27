"""Supplementary publication and independent control checks after scoring."""
import json,sys,collections,re,csv,itertools
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import table
def release(w):
    out=w/'public/reports/005'
    def read(n):return json.loads((w/n).read_bytes())
    def records(n):return list(csv.DictReader((out/(n+'.csv')).open(encoding='utf8')))
    for n in ['summary','lexical']:
        p=w/(n+'-unaltered.csv')
        if not p.exists():p.write_bytes((out/(n+'.csv')).read_bytes())
        original=list(csv.DictReader(p.open(encoding='utf8')))
        groups=collections.defaultdict(list)
        for r in original:
            if r['stratum'] in ('shape_B','shape_AB'):groups[r['arm']].append(r)
        public=[r for r in original if r['stratum'] not in ('shape_B','shape_AB')]
        for k,pair in groups.items():
            assert len(pair)==2
            public.append(dict(stratum='shape_B_present',arm=k,**{
                col:sum(int(r[col]) for r in pair) for col in pair[0] if col not in ('stratum','arm')}))
        table(out,n,public)
    q=read('run/input.json')
    labels=read('answers/gold.json')
    pred=read('predictions.json')
    schema=read('run/schema.json')
    counts=collections.defaultdict(collections.Counter)
    for row in q:
        t=row['service']
        g=labels[row['key']]['answer']
        x=pred[row['key']]
        a,b=schema[t]['fields']
        o=x['pred']
        assert o['E']=={}
        votes=[o['P-'+j] for j in ['RAB','RBA','ARB','ABR','BRA','BAR']]
        assert max([o['P-U'],*votes],key=votes.count)==o['V']
        for role,four in itertools.product(['USER','SYSTEM'],[False,True]):
            def toks(s):return re.findall('[0-9]+|[a-z]+',s.lower())
            def same(a,b):
                return a==b or (four and not a.isdigit() and not b.isdigit() and min(len(a),len(b))>=4 and
                        (a==b[:len(a)] or b==a[:len(b)]))
            keys=set()
            for k,field in schema[t]['fields'].items():
                for phrase in map(toks,[k]+field['enum']):
                    for who,msg in row['turns']:
                        words=toks(msg)
                        if who==role and phrase and any(all(map(same,phrase,words[i:])) for i in range(len(words)+1-len(phrase))):
                            keys.add(k)
            assert set(x['flags'][role+('4' if four else '0')])==keys
            if role!='USER':continue
            for j in 'PQ':
                assert o[j+('-L4' if four else '-L0')]=={k:v for k,v in o[j+'-U'].items() if k in keys}
        for name,keys in [('D',x['flags']['USER4']),('Dn',o['N-AB'])]:
            expected='P-U' if len(keys)==2 else 'P-RBA' if a in keys else 'P-RAB' if b in keys else 'P-ABR'
            assert o[name]==o[expected]
        assert o['P-N']=={k:v for k,v in o['P-U'].items() if k in o['N-AB']}
        for j in 'PQ':
            for metric in ['correct','keys']:
                ok=lambda y: y==g if metric=='correct' else y.keys()==g.keys()
                hits=sum(map(ok,x['groups'][j]['objs'][:-1]))
                for swap in [0,1]:
                    arms='E P-U Q-U P-RAB Q-AB V P-L0 P-L4 Q-L0 Q-L4 D Dn N-AB N-BA I P-N'.split()
                    if swap:arms[4]='Q-BA'
                    good=any(ok(o[k]) for k in arms)
                    counts[j,metric,swap,t][int(good),hits]+=1
    output=[]
    for (j,k,swap,t),c in counts.items():
        d=6 if j=='P' else 2
        # Collapse intermediate counts, retaining all/none and coverage.
        rec=dict(group=j,metric=k,swap=swap,service=t)
        for b in (0,1):
            for label,ns in [('none',[0]),('mixed',range(1,d)),('all',[d])]:
                rec['c'+str(b)+'_'+label]=sum(c[b,n] for n in ns)
        output.append(rec)
        z,=[r for r in records('diagnostics') if (r['scope'],r['group'],r['metric'],int(r['swap']),r['service'])==('all',j,k,swap,t)]
        assert int(z['W'])==rec['c0_mixed']+rec['c0_all'] and int(z['reverse'])==rec['c1_none']
    table(out,'coverage',output)
    print('control and coverage crosscheck passed')
if __name__=='__main__':release(Path(sys.argv[1]))
