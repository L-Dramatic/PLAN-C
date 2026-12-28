"""014 offline protocol and shared identifiers."""
import csv,hashlib,sys,json,os,math,time,re,itertools
from collections import Counter,defaultdict
from datetime import datetime,timezone,timedelta
from pathlib import Path
from statistics import mean
T=Path(__file__).resolve().parent
W=Path(os.environ.get('PC014','.')).resolve()
V=W/'vault'
D=W/'private'
S=W/'sandbox'
R=W/'public/reports/014'
Y=W.parent/'PlanC-013-1506269539'
P=Y/'private'
old=Path('reports/013')
base='382be491dc7db696b2d40627c643d5e2be27600b'
prev='67d0027af98d665fd57a1a0c374ed685156d58ed'
start=1798470887
routes={'Restaurants_1':['FindRestaurants','price_range'],'RentalCars_1':['GetCarsAvailable','type'],
        'RentalCars_2':['GetCarsAvailable','car_type'],'Music_1':['LookupSong','year']}
domains=['Restaurants','RentalCars','Music']
views=['T','Uall','P','FULL']
knn=dict(zip(views,['K-T','K-U','K-P','K-FULL']))
arms=['E','U','L','L-T','A-T','A-U','Mode','ModeH',*knn.values()]
contrasts=[('A-U','L'),('A-U','A-T'),('K-U','K-T'),('K-P','K-T'),('K-U','A-U')]+[('K-FULL',x) for x in ('K-U','K-T','A-U','L','Mode','ModeH')]
modes=['strict','equiv']
names='shared14 predict14 control14 run14 score14 independent14 test_rules export14 verify_public'.split()
def scripts():return {n+'.py':digest(T/(n+'.py')) for n in names}
def read(p):return json.loads(p.read_bytes())
def compact(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def put(p,x):
    with p.open('xb') as h:h.write(json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(',',':')).encode()+b'\n')
def rows(p):return list(csv.DictReader(p.read_text(encoding='utf8').splitlines()))
def table(n,x):
    with (R/(n+'.csv')).open('x',encoding='utf8',newline='') as h:
        w=csv.DictWriter(h,list(x[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(x)
def now():return datetime.now(timezone(timedelta(hours=8))).isoformat()
def rate(x,n):return x/n if n else 'NA'
def gate():
    lock=read(D/'freeze.json')
    assert __debug__ and scripts()==lock['code'] and time.time()<lock['stop']
    return lock
def folded(turns):return [[a,' '.join(t.casefold().split())] for a,t in turns]
def project(turns):
    assert [x[0] for x in turns]==['USER','SYSTEM']*(len(turns)//2)+['USER']
    return dict(T=turns[-1:],Uall=turns[::2],P=turns[-2:],FULL=turns)
def domain(s):return s.rsplit('_',1)[0]
def label(v,d,mode):return None if mode=='equiv' and v==d else v
def scopes(u):
    dom=domain(u['s'])
    z=['all',u['s'],dom,'hit' if u['M'] else 'nohit','single' if len(u['turns'])==1 else 'multi',
       'empty' if u['y']==None else 'explicit' if u['y']==u['d'] else 'other']
    if dom!='Restaurants':z.append('noRestaurants')
    if dom!='Music':z.append('text')
    if u['side']:z+=['H0',u['side']]
    return z
def groups(data):
    z=defaultdict(list)
    for k,x in data.items():
        for g in scopes(x):z[g].append(k)
    return z
def pairsets(data,pairs):
    z=defaultdict(list)
    for a,b in pairs:
        d=domain(data[a]['s'])
        for name in ['all',d,data[a]['s']]+(['text'] if d!='Music' else [])+(['noRestaurants'] if d!='Restaurants' else []):
            z[name].append((a,b))
    return z
