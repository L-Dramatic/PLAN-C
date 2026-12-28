from run14 import *
def run():
    lock=check()
    patch=read(D/'repair.json')
    assert patch['scripts']=={n:digest(T/n) for n in ('resume14.py','adapter14.py')}
    assert digest(D/'inputs.json')==patch['inputs']
    listing=read(D/'inputs.json')
    costs=[]
    merged={}
    for way in ('forward','reverse'):
        branch={}
        for name in sorted(listing,reverse=way=='reverse'):
            assert time.time()<lock['stop']
            z=listing[name]
            src=S/(name+'.json')
            assert z['source']==digest(src)
            dst=V/(name+'_'+way+'.json')
            log=D/(name+'_'+way+'.log')
            ticket=D/(name+'_'+way+'.runtime')
            if ticket.exists():
                cost=read(ticket)
                assert cost['exit']==0 and way=='forward' and name in patch['prior']
                assert digest(dst)==patch['prior'][name]
                status=cost['exit']
            else:
                t=time.perf_counter()
                proc=subprocess.Popen([sys.executable,'-ISB','-X','utf8',T/('adapter14.py' if z['kind']=='rule' else 'predict14.py'),z['kind'],way,src,dst,log])
                status=proc.wait()
                cost=dict(name=name,way=way,wall=time.perf_counter()-t,exit=status)
                if os.name=='nt':
                    import ctypes
                    ts=[ctypes.c_int64() for i in range(4)]
                    assert ctypes.windll.kernel32.GetProcessTimes(ctypes.c_void_p(int(proc._handle)),*[ctypes.byref(x) for x in ts])
                    cost['cpu']=(ts[-1].value+ts[-2].value)/1e7
                put(D/(name+'_'+way+'.runtime'),cost)
            costs.append(cost)
            assert status==0 and log.read_text().splitlines()==['input']
            result=read(dst)
            x=read(src)
            tr=x.get('train',{})
            te=x.get('test',x)
            assert result['results'].keys()==te.keys()
            if way=='reverse':assert dst.read_bytes()==(V/(name+'_forward.json')).read_bytes()
            branch[name]=dict(input=z['source'],training=sha(compact(tr)),test=sha(compact(te)),output=digest(dst),access=digest(log),
                n_train=len(tr),n_test=len(te),weights=sha(compact(result['weights'])))
        put(D/(way+'.json'),branch)
        merged[way]=branch
    assert merged['forward']==merged['reverse'] and digest(D/'forward.json')==digest(D/'reverse.json')
    put(D/'runtime.json',costs)
    put(D/'seal.json',dict(at=now(),selection=digest(D/'selection.json'),inputs=digest(D/'inputs.json'),forecast=digest(D/'forward.json'),
        repair=digest(D/'repair.json'),workers=len(costs),equal=len(listing),training=True))
    print(len(costs))

def setup():
    import tempfile
    check()
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)
        put(f/'in',dict(k=dict(users=['affordable'],values=['inexpensive','moderate'])))
        subprocess.run([sys.executable,'-ISB',T/'adapter14.py','rule','forward',f/'in',f/'out',f/'log'],check=True)
        assert read(f/'out')['results']['k']['A']=='inexpensive'
    name='rule_T_None_forward'
    assert (V/(name+'.json')).stat().st_size==0 and read(D/(name+'.runtime'))['exit']==1
    for p in (V/(name+'.json'),D/(name+'.log'),D/(name+'.runtime')):
        p.rename(p.with_name('failed1_'+p.name))
    prior={n:digest(V/(n+'_forward.json')) for n,x in read(D/'inputs.json').items() if x['kind']!='rule'}
    assert len(prior)==25
    put(D/'repair.json',dict(at=now(),attempt=2,reason='bind values to vs only',freeze=digest(D/'freeze.json'),
        inputs=digest(D/'inputs.json'),prior=prior,scripts={n:digest(T/n) for n in ('resume14.py','adapter14.py')}))
if __name__=='__main__':globals()[sys.argv[1]]()
