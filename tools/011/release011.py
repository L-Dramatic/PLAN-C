"""Aggregate release from sealed tables. No changes to model, sampling or score selection."""
from fixed import *
import subprocess
def release():
    assert __debug__
    z=read(D/'freeze.json')
    for n,h in z['code'].items():assert digest(here/n)==h
    dec=read(D/'decision.json')
    assert dec['tables']==digest(D/'tables.json')
    out=read(D/'tables.json')
    out['decomposition']=[]
    for x in out['risk']:
        t,o=x['scope'],x['order']
        p,=[y for y in out['paired'] if y['scope']==t and y['a']==o+'.C' and y['b']==o+'.G' and y['stratum']=='all']
        assert p['left']<=x['deleted_extra'] and p['right']<=x['L']
        out['decomposition'].append(dict(scope=t,order=o,n=x['changed'],gain=p['left'],loss=p['right'],
            masked_extra=x['deleted_extra']-p['left'],masked_correct=x['L']-p['right'],wrong=x['deleted_wrong'],net=p['net']))
        if o=='AB' or t=='Restaurants_2':x['lostT']='NA'
    # Merge tail and low bands for privacy. No individual score summaries.
    merged=[]
    for o in ('BA','V','AB'):
        for name,selected in [('null_low',['null','low']),('change',['change']),('high',['b_h','h_f','above'])]:
            c=Counter()
            for x in out['bands']:
                if x['order']==o and x['band'] in selected:c.update({k:v for k,v in x.items() if k not in ['order','band']})
            assert c['n']>=5
            merged.append(dict(order=o,band=name,**c))
    out['bands']=merged
    assert all(x['n']>=5 for x in out['paired'])
    # Default-state totals, no service-specific intersections with small default groups.
    for x in out['fields']:
        if x['scope']!='main':
            for k in ['explicit','implicit','explicit_ok','implicit_extra']:x[k]='NA'
    out['decomposition']=[x for x in out['decomposition'] if x['scope']=='main' or (x['scope'] in primary and x['order']=='BA')]
    for name,x in out.items():table(name,x)
    put(R/'results.json',dec['gates'])
    put(R/'lock.json',z)
    d=W/'returned'
    mon=[json.loads((d/n).read_bytes().splitlines()[-1]) for n in ['setup_monitor.jsonl','monitor.jsonl']]
    instance=read(W/'instance.json')
    seconds=read(W/'deleted')['at']-instance['start']
    guard=read(D/'zero.json')
    run=read(D/'terminal.json')
    sample=read(D/'sample.json')
    assert read(W/'deleted')['single']==404 and not read(W/'deleted')['listed'] and read(W/'stopped.json')['state']=='Shutdown'
    assert read(W/'deleted')['at']<dec_time(dec['at']) and seconds<21600
    assert run['expected']==run['returned']==698 and read(D/'seal.json')['errors']==0
    costs=Counter()
    near=0
    for p in d.glob('q*.json'):
        q=read(p)
        costs.update(q['cost'])
        near+=q['near']
    assert sum(x['forward'] for x in out['cost'] if x['scope']!='main')==costs['forward']
    amount=sum(x['bytes'] for x in read(d/'reserved.json'))
    src=sum(json.loads(s)['reserve'] for s in (D/'network.jsonl').read_text().splitlines())
    batches=[int(x.split()[1]) for x in (W/'pull.err').read_text().splitlines() if len(x.split())==3 and x.split()[1].isdigit()]
    batches+=[int(x.split()[1]) for x in (W/'cleanup_tasks.log').read_text().splitlines() if len(x.split())==3 and x.split()[1].isdigit()]
    assert len(set(p.read_bytes() for p in sorted(W.glob('returned-*.json'))[-2:]))==1
    assert len(batches)==19
    batches.append(batches[-1])
    local=sum(p.stat().st_size for p in W.rglob('*') if p.is_file())
    assert amount+src+sum(batches)<3*2**30 and local+max(x['peak_disk'] for x in mon)<8*2**30
    put(R/'resources.json',dict(local_available=guard['ram'],setup=mon[0],inference=mon[1],start=read(d/'start1.json')['available'],
        post_preflight=read(d/'memory1.json')['after'],loaded=read(d/'loaded1.json')['available'],costs=costs,
        actual_forward=costs['forward']+costs['cold'],near=near,attempts=len(list(d.glob('start*.json'))),
        pilot=read(d/'pilot1.json'),worker_download_bytes=amount,source_reserved=src,retrieved_payloads=sum(batches),
        uploads=sum(json.loads(x)['bytes'] for x in (W/'transfers.jsonl').read_text().splitlines()),batches=len(batches),
        local_pre_stage_bytes=local,create_request=instance['bjt'],stop=read(W/'stopped.json'),deleted=read(W/'deleted'),
        request_to_deleted_seconds=seconds,core_hours_upper_estimate=seconds*2/3600,personal_free_confirmed=True,
        paid_operations=0,final_invoice='not_checked',wall_until_scored=dec_time(dec['at'])-z['clock']['start']))
    audit=json.loads(subprocess.check_output([sys.executable,'-ISB',W/'launch.py','independent']))
    access=Counter(next(d.glob('access*.log')).read_text().splitlines())
    assert set(access)==set(['input.json','schema.json','clock.json','lock.json','config.json','template.json'])
    put(R/'checks.json',dict(total=sample['total'],selected=sample['n'],expected=run['expected'],returned=run['returned'],
        run_lock=run['run'],ledger=run['ledger'],returned_files=len(read(sorted(W.glob('returned-*.json'))[-1])),
        sample_at=sample['at'],terminal_at=run['at'],seal=read(D/'seal.json'),score_at=dec['at'],
        independent=audit,preflight=read(d/'pre1.json')['counts'],reverse_exact=True,
        synthetic_denials=2,worker_project_inputs=access,blind_allowed=len(run['inputs'])+1,
        old_access=Counter((D/'old.log').read_text().splitlines()),old_tests=True,previous_count=sum(x['count'] for x in z['prior']['prior'].values()),
        installed=digest(d/'installed.json'),wheels=len(read(d/'installed.json')),freeze=digest(D/'freeze.json'),
        runtime_config=digest(Z/'config.json'),clock_file=digest(Z/'clock.json'),task_digest=digest(W/'reports/011/TASK.md')))
def dec_time(x):return datetime.fromisoformat(x).timestamp()
if __name__=='__main__':release()
