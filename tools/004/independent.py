from pathlib import Path
import json,itertools,re,collections,csv,time,hashlib
import sys,os
sys.path.insert(0,str(Path(__file__).parent))
from rebuild import vocabulary
D=Path(sys.argv[1])
vocab=vocabulary(Path(sys.argv[2])/'tokenizer.json')
start=time.monotonic()
def read(p):return json.loads((D/p).read_bytes())
task=(D/'reports/004/TASK.md').read_text(encoding='utf8')
tools=[list(map(str.strip,l.split('|')[1:-1])) for l in task.splitlines() if l.startswith('| ') and ' / ' in l]
gold=read('answers/gold.json')
pred=read('predictions.json')
orders=['RAB','RBA','ARB','ABR','BRA','BAR']
v=read('run/input.json')
detail=read("scored.json")['detail']
patterns=collections.Counter()
stats=collections.Counter()
for i,q in enumerate(v):
    f=q['tool']['function']
    t,=[a for a in tools if a[0]==f['name']]
    fields=[c.split(' / ') for c in t[2:]]
    d={k:fields['RAB'.index(k)][0] for k in t[1]}
    assert list(d.values())==list(f['parameters']['properties'])
    y=gold[q['key']]
    assert y['block']==tools.index(t)
    body=q['user'].split(' tool. ')[1].split('. Include only')[0]
    obj={}
    seq=''
    for clause in body.split('. '):
        (j,e),=[(j,e) for j,m in enumerate(fields) for e in (0,1) if clause==m[3+e][0].upper()+m[3+e][1:]]
        assert e==(y['pair'] ^ [0,y['block']&1,(y['block']>>1)&1][j])
        obj[fields[j][0]]=fields[j][1+e]
        seq+='RAB'[j]
    assert obj==y['answer'] and seq==y['seq']
    p=pred[q['key']]
    words=re.findall(r'\w+',body.lower())
    def ix(k):
        return min([words.index(e.lower()) for e in f['parameters']['properties'][d[k]]['enum'] if e.lower() in words]+[999])
    assert orders[p['literal']]==''.join(sorted(t[1],key=ix))
    def tag(a):return json.dumps(a,sort_keys=True)
    z=list(map(tag,p['objects']))
    votes=collections.Counter(z[:6])
    assert z[p['vote']]==max([z[6]]+z[:6],key=votes.get)
    assert set(p['objects'][6])==set(d.values())
    for j,a in enumerate(p['objects']):
        stats[j,'correct']+=int(a==obj)
        stats[j,'miss']+=len(obj.keys()-a.keys())
        stats[j,'add']+=len(a.keys()-obj.keys())
    # Earliest failing position is independently re-evaluated by serialized common-prefix length.
    paths=read('returned/q%03d.json'%i)['paths']
    for j,order in enumerate(orders):
        ref=lambda ks:' '+json.dumps({d[k]:obj[d[k]] for k in ks if d[k] in obj})+'}'
        def length(candidate):
            return len(os.path.commonprefix([candidate,actual]))
        actual=b''.join(vocab[x] for x in paths[j][:-1]).decode('ascii')
        found=detail[i][1][j]
        if found is None:
            assert actual==ref(order)
            continue
        offset=length(ref(order))
        sizes=list(itertools.accumulate(len(vocab[x]) for x in paths[j][:-1]))
        at=next(n for n,s in enumerate(sizes) if s>offset)
        assert at+1==found['step'] and sizes[at]==found['offset']
        assert found['live']==(max(length(ref(o)) for o in orders)>=sizes[at])
    patterns[tools.index(t),y['pair'],seq]+=1
assert len(patterns)==112 and max(patterns.values())==1
for j,arm in enumerate(orders+['U']):
    r,=[r for r in csv.DictReader((D/'public/reports/004/summary.csv').open()) if r['arm']==arm and r['tool']=='all']
    for k,n in [('correct','correct'),('miss','missed'),('add','added')]:assert stats[j,k]==int(r[n])
print('independent input, vote, literal and seven-arm denominators passed',time.monotonic()-start)
