"""Sequential driver. Each child inherits no source records or open data files."""
from shared14 import *
import subprocess
def payload(data,kind,view,fold):
    if kind=='rule':
        return {k:dict(users=[t for a,t in project(u['turns'])[view] if a=='USER'],values=u['values']) for k,u in data.items()}
    tr,te={},{}
    for k,u in data.items():
        x=len(u['turns'])>1 if kind=='mode' else project(u['turns'])[view]
        r=dict(route=u['s'],x=x)
        if u['fold']==fold:te[k]=r
        else:tr[k]=dict(r,label=u['y'])
    return dict(train=tr,test=te)
def plans():
    for v in ['T','Uall']:yield 'rule',v,None
    for i in range(5):
        yield 'mode','history',i
        for v in views:yield 'knn',v,i
def check():
    lock=gate()
    z=read(D/'selection.json')
    assert z['freeze']==digest(D/'freeze.json') and z['data']==digest(V/'data.json') and z['pairs']==digest(V/'pairs.json')
    return lock
def prepare():
    check()
    data=read(V/'data.json')
    listing={}
    for kind,v,i in plans():
        name=kind+'_'+v+'_'+str(i)
        x=payload(data,kind,v,i)
        file=S/(name+'.json')
        put(file,x)
        listing[name]=dict(kind=kind,view=v,fold=i,source=digest(file))
    put(D/'inputs.json',listing)
def run():
    lock=check()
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
            t=time.perf_counter()
            proc=subprocess.Popen([sys.executable,'-ISB','-X','utf8',T/'predict14.py',z['kind'],way,src,dst,log])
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
        workers=len(costs),equal=len(listing),training=True))
    print(len(costs))
def load():
    check()
    z=read(D/'seal.json')
    assert digest(D/'selection.json')==z['selection'] and z['forecast']==digest(D/'forward.json')==digest(D/'reverse.json')
    assert digest(D/'inputs.json')==z['inputs']
    data=read(V/'data.json')
    pairs=read(V/'pairs.json')
    for u in data.values():u.update(pred={'E':None},rules={},neighbors={})
    listing=read(D/'inputs.json')
    for name,r in read(D/'forward.json').items():
        x=listing[name]
        p=V/(name+'_forward.json')
        assert digest(p)==r['output']
        v=x['view']
        for k,item in read(p)['results'].items():
            u=data[k]
            pr=u['pred']
            if x['kind']=='rule':
                u['rules'][v]=item
                if v=='Uall':
                    assert item['M']==u['M'] and all(item[a]==u['old'][a] for a in 'UL')
                    pr.update(U=item['U'],L=item['L'])
                    pr['A-U']=item['A']
                else:pr.update({'L-T':item['L'],'A-T':item['A']})
            else:
                assert u['fold']==x['fold']
                if x['kind']=='mode':
                    pr.update(Mode=item['Mode'],ModeH=item['ModeH'])
                    u['fallback']=item['fallback']
                else:
                    pr[knn[v]]=item['value']
                    u['neighbors'][v]=item
    assert all(set(u['pred'])==set(arms) and set(u['pred'].values())<=set([None,*u['values']]) for u in data.values())
    return data,pairs
if __name__=='__main__':
    assert __debug__
    globals()[sys.argv[1]]()
