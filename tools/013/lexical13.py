"""Standalone blind text processor. No scoring imports."""
import sys,re,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base13 import D,S,guard,compact,sha
digits=dict(zip('zero one two three four five'.split(),'012345'))
def norm(s):return re.sub(r'\b(?:zero|one|two|three|four|five)\b',lambda m:digits[m[0]],s.lower())
def split(s):return re.findall('[a-z]+|[0-9]+',norm(s))
def extract(users,values):
    hits={}
    for v in values:
        w=split(v)
        if not w:continue
        for i,u in enumerate(users):
            z=split(u)
            for end in range(len(w),len(z)+1):
                if z[end-len(w):end]==w:hits[v]=(i,end,len(w))
    M=sorted(hits)
    top=[v for v,q in hits.items() if q==max(hits.values())]
    return dict(M=M,U=M[0] if len(M)==1 else None,L=top[0] if len(top)==1 else None)
def template(users):return sha(compact([['#' if v.isdigit() else v for v in split(u)] for u in users]))
def forecast(x):
    assert x.keys()=={'users','values'}
    return dict(template=template(x['users']),slots=[extract(x['users'],vs) for vs in x['values']])
def run(way):
    assert __debug__ and way in ('forward','reverse')
    p=S/'allowed.json'
    with (D/(way+'.json')).open('xb') as h,(D/(way+'.log')).open('x') as log:
        guard({str(p):'permitted'},log)
        inputs=json.loads(p.read_bytes())
        out={k:forecast(inputs[k]) for k in sorted(inputs,reverse=way=='reverse')}
        h.write(json.dumps(out,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()+b'\n')
        print(len(out))
if __name__=='__main__':run(sys.argv[1])
