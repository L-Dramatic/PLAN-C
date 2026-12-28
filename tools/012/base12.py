"""Only repository code and local, sealed evidence. Python standard library."""
import sys,os,hashlib,json,csv,math,re,random,time,itertools
from collections import defaultdict,Counter
from statistics import mean,median
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here)]+[str(here.parent/n) for n in ['011','010','009','008','007','006','005']]
from fixed import sha,read,digest,put,dump,guarded,now,rows,ratio,original,variant,primary,cuts,tau,b,f
from evaluate import compare,errors,rates
W=Path(os.environ.get('PC012','.')).resolve()
D=W/'private'
R=W/'public/reports/012'
S=W/'sandbox'
L=W.parent/'PlanC-011-1506269539'
P=L/'private'
RR=Path('reports/011')
tokenizer=Path('local/private/round002/model/tokenizer.json').resolve()
sizes=dict(zip(original,[91,29,27,44]))
F,H=primary
ref='Hotels_1'
rest='Restaurants_2'
base='6e824b88d35c50474a6f47c3a1778c8fde164d20'
T0={'A':tau,'B':b}
frozen=['base12.py','control12.py','blind12.py','stats12.py','rank12.py','scoring12.py','test_rules.py']
def table(n,data):
    with (R/(n+'.csv')).open('x',encoding='utf8',newline='') as file:
        w=csv.DictWriter(file,list(data[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(data)
def code():return {n:digest(here/n) for n in frozen}
def gate():
    lock=read(D/'freeze.json')
    assert lock['code']==code() and time.time()<lock['clock']['stop']
    return lock
def fold(keys):return {k:i%2 for i,k in enumerate(sorted(keys))}
def batches(data):
    return {t:[data[k] for k in sorted(data) if data[k]['t']==t] for t in sizes}
def subgroups(data):
    d=batches(data)
    d['main']=d[F]+d[H]
    return d
