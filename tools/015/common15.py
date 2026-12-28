import csv,sys,os,math,time,subprocess,json,hashlib,itertools
from collections import Counter,defaultdict
from pathlib import Path
from datetime import datetime,timedelta,timezone
T=Path(__file__).resolve().parent
W=Path(os.environ.get('PC015','.')).resolve()
D,V,S,R=[W/n for n in ['private','vault','sandbox','safe/reports/015']]
Y=W.parent/'PlanC-014-1506269539'
P,B=Y/'private',Y/'vault'
Q=Path('reports/014')
base='33779776a5d5a42c7f8afad3d5166cbeae30a7d5'
prev='c55d700014e364e75b966420d7aba6ea65e68802'
start=1798475888
domains=['Restaurants','RentalCars','Music']
old='E L A-T A-U K-T K-U'.split()
new='J J-rest J-excl R-T R-U G-T G-U'.split()
arms=old+new
cmp=[s.split('/') for s in 'J/A-U J/K-U J-excl/J J-excl/A-U R-U/A-U R-T/A-T R-U/R-T G-U/R-U G-T/R-T G-U/G-T G-U/A-U G-U/J'.split()]
def now():return datetime.now(timezone(timedelta(hours=8))).isoformat()
def rd(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def enc(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sig(x):return hashlib.sha256(enc(x)).hexdigest()
def put(p,x):
    with p.open('xb') as f:f.write(enc(x)+b'\n')
def rows(p):return list(csv.DictReader(p.read_text(encoding='utf8').splitlines()))
def save(n,x):
    with (R/(n+'.csv')).open('x',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(x[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(x)
def dom(u):return u['s'].rsplit('_',1)[0]
def scripts():return {p.name:sha(p) for p in sorted(T.glob('*.py'))}
def guard():
    z=rd(D/'freeze.json')
    assert __debug__ and z['code']==scripts() and time.time()<start+9300
    assert z['inputs']==sha(D/'inputs.json') and z['records']==sha(V/'records.json') and z['pairs']==sha(B/'pairs.json')
    return z
def assets():
    guard()
    z=rd(D/'seal.json')
    assert z['freeze']==sha(D/'freeze.json') and sha(V/'outputs.json')==z['outputs']
    return rd(V/'records.json'),rd(B/'pairs.json'),rd(V/'outputs.json')
def rate(x,n):return x/n if n else 'NA'
def call(name,cmd,attempt,stdin=None):
    t=time.perf_counter()
    p=subprocess.Popen([sys.executable,'-ISB','-X','utf8',*cmd],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    out,err=p.communicate()
    import ctypes
    xs=[ctypes.c_int64() for _ in range(4)]
    assert ctypes.windll.kernel32.GetProcessTimes(ctypes.c_void_p(int(p._handle)),*[ctypes.byref(x) for x in xs])
    stem=D/(name+'_'+str(attempt))
    put(stem.with_suffix('.cost'),dict(at=now(),name=name,attempt=attempt,exit=p.returncode,cpu=(xs[2].value+xs[3].value)/1e7,wall=time.perf_counter()-t))
    for suf,b in [('.out',out),('.err',err)]:
        with stem.with_suffix(suf).open('xb') as f:f.write(b)
    if p.returncode:raise RuntimeError(name,attempt)
    return out
if __name__=='__main__':
    name=sys.argv[1]
    assert __debug__ and name.isidentifier()
    call(name,[T/'driver15.py',name],len(list(D.glob(name+'_*.cost')))+1)
    print(name,'ok')
