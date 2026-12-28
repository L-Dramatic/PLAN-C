from fixed import *
import subprocess
def verify():
    z=read(Path('reports/010/lock.json'))
    assert digest(K/'private/freeze.json')==z['freeze']
    assert digest(K/'private/seal.json')==z['scored']['seal']
    assert digest(K/'private/cuts.json')==z['old']['cuts']
    assert digest(K/'private/old_seal.json')==z['blind']['old']
    assert len(z['code'])==6 and len(z['appended'])==3
    for n,v in {**z['code'],**z['appended']}.items():assert sha((Path('tools/010')/n).read_bytes().replace(b'\r\n',b'\n'))==v
    assert read(D/'audit.json')==read(Path('reports/010/public_audit.json'))
    def git(*args):return subprocess.check_output(['git',*args])
    prior=z['previous']
    prior['010']=dict(task='ba548ae0ff824766f48b09f1842f6b319ab40336d3f14a55752b5111a38cfb37',manifest='98cbaf920066461c13561d513be956b2be6fd43d9ad5a15ed159b295048a8038',commit='65fa24aa9ab459b7bc5e725d27914ba67139fdf4',count=39)
    last=None
    for n,info in prior.items():
        path=f'reports/{n}/FILES.csv'
        assert digest(prev(n)/'reports'/n/'TASK.md')==info['task']
        if last:git('merge-base','--is-ancestor',last,info['commit'])
        last=info['commit']
        assert sha(git('show',last+':'+path))==info['manifest']
        assert not git('diff','--name-only',last,'HEAD','--','reports/'+n,'tools/'+n)
        files=rows(Path(path))
        assert len(files)==info['count']
        for x in files:
            assert sha(Path(x['path']).read_bytes().replace(b'\r\n',b'\n'))==x['sha256']
    assert git('rev-list','-4','HEAD').decode().split()==['68bce445c02904f9527fa69e7f3d8d54422701a5',last,z['base'],prior['009']['commit']]
    assert digest(H/'private/seal.json')==read(Path('reports/008/checks.json'))['pre_score_seal']
    assert digest(H/'private/calibration.json')==read(H/'private/seal.json')['files']['private/calibration.json']
    assert digest(J/'private/seal.json')==read(Path('reports/009/checks.json'))['seal']
    assert digest(J/'private/fitted.json')==read(J/'private/seal.json')['files']['private/fitted.json']
    old=read(J/'private/fitted.json')
    earlier=read(H/'private/calibration.json')
    k=read(K/'private/cuts.json')
    assert k['F']['BA']==old['field'] and k['J']['BA']==j and z['tau']==earlier['tau']==old['g']==tau
    for name,x in [('A',a),('B',b),('joint',j)]:
        assert old[name]==x==earlier[name]['threshold']
        for file,col in [('008/thresholds','position'),('009/cuts','group')]:
            assert any(y[col]==name and y['hex']==x.hex()==float(y['threshold']).hex() for y in rows(Path('reports/'+file+'.csv')))
    for t,x in [('Flights_1',f),('Hotels_1',h)]:
        assert old['field'][t][old['keys'][t][1]]==x
        assert any(y['group']=='field' and y['hex']==x.hex() for y in rows(Path('reports/009/cuts.csv')))
        assert any(y['order']=='BA' and y['field']=='B' and y['service']==t and y['cut']==x.hex() for y in rows(Path('reports/010/support.csv')))
    for n in ('007','009'):
        for way in ('forward','reverse'):
            assert digest(K/'private'/f'{n}-{way}-1.json')==z['blind']['predictions'][n]
    config=read(J/'run/config.json')
    assert digest(J/'run/config.json')==read(J/'private/seal.json')['files']['run/config.json']
    assert config['revision']==z['revision'] and digest(J/'run/template.json')==z['template_file']
    for n,v in config['files'].items():assert digest(M/n)==v
    put(D/'prior.json',dict(prior=prior,checked=now(),thresholds={k:v.hex() for k,v in cuts.items()},blind=z['blind']['predictions']))
def blind():
    inputs={str(K/'private'/f'{n}-forward-1.json'):n for n in ['007','009']}
    expected=read(D/'prior.json')['blind']
    with (D/'old.log').open('x') as log,(D/'old.json').open('xb') as fp:
        seen=guarded(inputs,log)
        res={}
        for name,n in inputs.items():
            assert digest(Path(name))==expected[n]
            res[n]={}
            for key,u in read(Path(name)).items():
                t=u['service']
                if t not in ('Hotels_1','Flights_1'):continue
                r=u['BA']
                p={i:r['p'][v] for i,v in zip('AB',u['fields']) if v in r['p']}
                g={i:r['score'][v]['g'] for i,v in zip('AB',u['fields'])}
                pred={m:keep(p,g,th) for m,th in rules(t).items() if m in 'GCTP'}
                res[n][key]=dict(service=t,pred=pred,fields=u['fields'],equal=pred['T']==pred['C'])
        assert seen==inputs.keys()
        fp.write(json.dumps(res,sort_keys=True).encode())
def score():
    assert read(D/'history_seal.json')['digest']==digest(D/'old.json')
    report=[]
    for n,items in read(D/'old.json').items():
        p=prev(n)/'private/gold.json'
        assert digest(p)==read(K/'private/freeze.json')['source'][n]['labels']
        gold=read(p)
        for t in ['Flights_1','Hotels_1','all']:
            z=Counter()
            for k,u in items.items():
                if t!='all' and u['service']!=t:continue
                y=gold[k]['answer']
                y={i:y[v] for i,v in zip('AB',u['fields']) if v in y}
                res=u['pred']
                z.update({m:int(val==y) for m,val in res.items()})
                z.update(n=1,equal=int(u['equal']),win=int(res['C']==y!=res['G']),loss=int(res['G']==y!=res['C']),
                    add_missing=len((y.keys()&res['G'].keys())-res['C'].keys()))
            report.append(dict(batch=n,service=t,**z))
    table('historical',report)
    for row,ref in zip(report[2::3],[(64,52,61,60,9),(40,33,37,37,4)],strict=True):
        assert tuple(row[k] for k in ('n','G','C','P','win'))==ref and row['n']==row['equal'] and not row['loss']+row['add_missing']
    put(D/'passed.json',dict(at=now(),historical=digest(R/'historical.csv')))
if __name__=='__main__':
    assert __debug__
    {'verify':verify,'blind':blind,'seal':lambda:put(D/'history_seal.json',dict(at=now(),digest=digest(D/'old.json'))),'score':score}[sys.argv[1]]()
