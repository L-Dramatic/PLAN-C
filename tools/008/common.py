"""Shared standard-library routines. No models or runners."""
import sys,json,hashlib,csv,math
from pathlib import Path
from collections import Counter,defaultdict
from statistics import mean,median
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/d) for d in ['005','006','007']]
from core import parse,sha,read
from protocol import prepare,languages,normalized
from controls import lex
from rebuild import vocabulary
from boundary import index,EOS
from rules import lexical
from generate import guard

def digest(p):return sha(p.read_bytes())
def put(p,x):
    with p.open('xb') as h:h.write(json.dumps(x,sort_keys=True,allow_nan=False).encode())
def table(r,name,data):
    with (r/(name+'.csv')).open('x',newline='',encoding='utf8') as h:
        wr=csv.DictWriter(h,list(data[0]),lineterminator='\n')
        wr.writeheader()
        wr.writerows(data)
def ratio(x,n):return x/n if n else 'NA'
def qtile(vals,q):
    v=sorted(vals)
    a=(len(v)-1)*q
    i=int(a)
    return v[i]+(a-i)*(v[math.ceil(a)]-v[i])
def describe(v):
    if not v:return dict.fromkeys('avg q1 med q3'.split(),'NA')
    return dict(avg=mean(v),q1=qtile(v,.25),med=qtile(v,.5),q3=qtile(v,.75))
def fold_ids(units):
    groups=defaultdict(list)
    for i,z in units.items():groups[z['t']].append(i)
    assert len(groups)==7 and all(len(v)==32 for v in groups.values())
    return {k:j%2 for ids in groups.values() for j,k in enumerate(sorted(ids))}
def cut(p,s,score,tau):
    return {k:v for k,v in p.items() if s[k][score]>(tau[k] if isinstance(tau,dict) else tau)}
def policies(u,fit):
    t=u['t']
    a,b=u['fields']
    N=u['p']['N']
    I=u['p']['I']
    s=u['score']['N']
    keep=lambda y:{k:v for k,v in y.items() if k in u['l4']}
    return {'E':{},'N':N,'I':I,'L4.N':keep(N),'L4.I':keep(I),
        'I.g':cut(I,u['score']['I'],'g',fit['tau']),
        'N.g':cut(N,s,'g',fit['tau']),'N.m':cut(N,s,'m',fit['tau']),
        'joint':cut(N,s,'g',fit['joint']['threshold']),
        'position':cut(N,s,'g',{a:fit['A']['threshold'],b:fit['B']['threshold']}),
        'frequency':{k:v for k,v in N.items() if fit['freq'][t][k]}}
