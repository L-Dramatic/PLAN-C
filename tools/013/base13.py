"""Common definitions. Only local standard library, no model imports."""
import sys,os,time,json,hashlib,csv,re,itertools,math
from pathlib import Path
from datetime import datetime,timezone,timedelta
from collections import Counter,defaultdict
from statistics import mean
T=Path(__file__).resolve().parent
W=Path(os.environ.get('PC013','.')).resolve()
D=W/'private'
V=W/'vault'
S=W/'sandbox'
R=W/'public/reports/013'
def prev(n):return W.parent/('PlanC-'+n+'-1506269539')
A,C,J,K,L,N=map(prev,['005','007','009','010','011','012'])
P=L/'private'
O=N/'private'
src=A/'source'
def read(p):return json.loads(p.read_bytes())
def compact(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def put(p,x):
    with p.open('xb') as h:h.write(json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()+b'\n')
def rows(p):return list(csv.DictReader(p.read_text(encoding='utf8').splitlines()))
def table(n,x):
    with (R/(n+'.csv')).open('x',encoding='utf8',newline='') as h:
        w=csv.DictWriter(h,fieldnames=list(x[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(x)
def now():return datetime.now(timezone(timedelta(hours=8))).isoformat()
def rate(a,b):return a/b if b else 'NA'
base='74fba64f545269769439e917e2fb5612c0f2f566'
old='560fb62bfd3c7f48047054fd18635317c6b3a795'
flight,hotel,ref='Flights_3','Hotels_4','Hotels_1'
prior=[flight,hotel,ref]
arms='BA.C BA.LV V.raw V.C V.S V.F V.LN V.LV V.R V.M V.E V.O'.split()
plain=['E','U','L']
pairs=[('V.F','V.'+x) for x in ['S','C','LV','R','M']]+[('V.LV','V.C')]+[(x,o+'.LV') for x in ['U','L'] for o in ['V','BA']]
plain_pairs=list(itertools.combinations(plain,2))
ranges={'all':['bool','digit','text'],'nonbool':['digit','text'],'text':['text']}
def domain(s):return s.rsplit('_',1)[0]
def hashes(t,m,turns):
    norm=[[s,' '.join(u.casefold().split())] for s,u in turns]
    return tuple(sha(compact(x)) for x in ([t,m,turns],[t,m,norm],norm))
def reserve(k):return int(sha(('PLAN-C-013|'+k).encode()),16)%5==0
def default(d,vs):
    if d is None:return None,'absent'
    if not isinstance(d,str):return None,'nonstring'
    x=d.strip().casefold()
    if not x:return None,'blank'
    if x=='dontcare':return None,'dontcare'
    v=[s for s in vs if s.strip().casefold()==x]
    if len(v)!=1:return None,'ambiguous' if v else 'nonenum'
    return v[0],'concrete'
def field(vs,d):
    assert vs and all(type(v)==str and v.strip() for v in vs)
    assert len(set(x.strip().casefold() for x in vs))==len(vs)
    kind='bool' if set(vs)=={'True','False'} else 'digit' if all(re.fullmatch('[0-9]+',v) for v in vs) else 'text'
    a,c=default(d,vs)
    return dict(values=vs,default=d,d=a,reason=c,kind=kind)
def groups(row,j=None):
    s,m=row['s'],row['m']
    out=['total','service/'+s,'method/'+s+'/'+m,'domain/'+domain(s),'width/'+str(len(row['fields']))]
    if j!=None:
        x=row['fields'][j]
        out+=['field/'+s+'/'+m+'/'+j,'type/'+x['kind'],'default/'+x['reason'],'type_default/'+x['kind']+'/'+x['reason']]
    return out
names='base13 control13 select13 lexical13 score13 support13 independent13 test_rules release13 verify_public'.split()
def scripts():return {n+'.py':digest(T/(n+'.py')) for n in names}
def gate():
    z=read(D/'freeze.json')
    assert __debug__ and z['scripts']==scripts() and time.time()<z['stop']
    return z
def guard(allowed,log):
    def hook(event,args):
        if event!='open':return
        path,mode,flags=args
        if path not in allowed or mode!='r' or flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC):
            log.write('DENY\n')
            raise PermissionError('outside permitted lexical inputs')
        log.write(allowed[path]+'\n')
    sys.addaudithook(hook)
