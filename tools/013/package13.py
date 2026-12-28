"""Post-freeze packaging correction. All source tables and frozen scripts remain intact."""
from base13 import *
import shutil
def main():
    root=W/'safe'
    dest=root/'reports/013'
    dest.mkdir(parents=True)
    shutil.copytree(T,root/'tools/013')
    assert scripts()==read(D/'freeze.json')['scripts']
    assert digest(V/'tables.json')==read(D/'decision.json')['tables']
    meta=read(R/'checks.json')
    original=read(V/'tables.json')
    tables={n:rows(R/(n+'.csv')) for n in meta['public']}
    tables['summary']=[x for x in tables['summary'] if x['mode'] not in ('A','B') or x['scope']=='service/Flights_3']
    limited={r['service'] for r in original['methods'] if 0<r['explore']<5}
    for x in tables['methods']:
        if x['service'] in limited:
            for k in ['explore','complete','fields','valid']:x[k]='NA'
    tables['field_bounds']=[x for x in tables['field_bounds'] if x['scope'].split('/')[1] not in limited]
    for n in ['summary','fields','paired']:
        for x in original[n]:
            if x['pool']=='train' and x['scope'].startswith('method/') and x['scope'].split('/')[1] not in limited and x['n']>=5:
                tables[n].append(x)
    tables['evidence']=[x for x in tables['evidence'] if x['scope']=='total' or
        x['scope'].startswith(('type/','default/')) and all(int(z['n'])==0 or int(z['n'])>=5 for z in tables['evidence']
        if z['scope']==x['scope'] and z['state']==x['state'])]
    for x in tables['annotations']:
        if 0<int(x['system'])<5:x['system']='NA'
    # No dialogue- or value-level cell release. Retain total unlinked hit counts.
    by=defaultdict(Counter)
    for x in original['by_field']:
        if x['mode']=='raw':
            z=next(r for r in original['catalog'] if all(r[k]==x[k] for k in ['service','method','field']))
            by[x['scope'],x['kind'],z['kind']].update(minimum=x['minimum'],pairs=x['pairs'])
    tables['type_pairs']=[dict(scope=s,kind=h,field_type=t,**c) for (s,h,t),c in sorted(by.items())]
    for n,ls in tables.items():
        with (dest/(n+'.csv')).open('x',encoding='utf8',newline='') as h:
            w=csv.DictWriter(h,fieldnames=list(ls[0]),lineterminator='\n')
            w.writeheader()
            w.writerows(ls)
    meta['public']={n:len(ls) for n,ls in tables.items()}
    meta['export_revision']=2
    meta['original_checks']=digest(R/'checks.json')
    put(dest/'checks.json',meta)
    shutil.copyfile(R/'lock.json',dest/'lock.json')
if __name__=='__main__':main()
