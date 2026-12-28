"""Fixed constants and local-only paths. No calibration function."""
from pathlib import Path
import sys,os,time,json,csv,hashlib,math,random,itertools
from collections import Counter,defaultdict
from statistics import mean
from datetime import datetime,timezone,timedelta
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here)]+[str(here.parent/n) for n in ('010','009','008','007','006','005')]
W=Path(os.environ.get('PC011','.')).resolve()
R=W/'public/reports/011'
D=W/'private'
Q=W/'source'
V=W/'vault'
Z=W/'run'
S=W/'sandbox'
M=Path('local/private/round002/model').resolve()
def prev(n):return W.parent/('PlanC-'+n+'-1506269539')
A,B,C,H,J,K=map(prev,('005','006','007','008','009','010'))
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_bytes())
def put(p,x):
    with p.open('xb') as f:f.write(json.dumps(x,ensure_ascii=False,allow_nan=False,indent=1).encode()+b'\n')
def dump(p,x):
    with p.open('xb') as f:f.write(json.dumps(x,sort_keys=True,allow_nan=False).encode())
def rows(p):return list(csv.DictReader(p.read_text(encoding='utf8').splitlines()))
def table(n,data):
    with (R/(n+'.csv')).open('x',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(data[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(data)
def now():return datetime.now(timezone(timedelta(hours=8))).isoformat()
def ratio(a,b):return a/b if b else 'NA'
tau,b,a,j,h,f=6.586847305297852,9.800541877746582,7.729240417480469,7.877897262573242,9.880081176757812,12.75204849243164
cuts=dict(tau=tau,b=b,a=a,j=j,h=h,f=f)
original={'Flights_3':['SearchOnewayFlight','number_checked_bags','flight_class'],
'Hotels_4':['SearchHotel','smoking_allowed','star_rating'],'Hotels_1':['SearchHotel','has_wifi','star_rating'],
'Restaurants_2':['FindRestaurants','price_range','has_seating_outdoors']}
variant={'Flights_3':['Flights_35','OneWayFlightSearch','checkin_baggage_count','class_of_flights'],
'Hotels_4':['Hotels_45','FindAccommodations','allows_smoking','accommodation_rating'],
'Hotels_1':['Hotels_15','HotelFindWithLocale','wifi_availability','accommodation_rating']}
primary=list(original)[:2]
bounds=dict(zip(original,[94,29,27,44]))
def rules(t):
    c=dict(G=(tau,tau),C=(tau,b),P=(a,b),J=(j,j),D=(tau,math.inf))
    if t in ['Flights_1',*variant]:
        flight=t in ('Flights_1','Flights_3')
        c.update(T=(tau,f if flight else h),X=(tau,h if flight else f),Ulow=(tau,h),Uhigh=(tau,f))
    return c
def keep(p,g,th):
    return {k:x for k,x in p.items() if g[k]>th['AB'.index(k)]}
def guarded(allowed,log):
    seen=set()
    def hook(event,args):
        if event!='open':return
        name,mode,flags=args
        if name not in allowed or mode!='r' or flags&(os.O_WRONLY|os.O_RDWR|os.O_TRUNC|os.O_CREAT):
            log.write('DENY\n')
            raise PermissionError('blocked')
        seen.add(name)
        log.write(allowed[name]+'\n')
    sys.addaudithook(hook)
    return seen
