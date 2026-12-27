"""Disclosure control on completed aggregates only. Never modify the source tables."""
from pathlib import Path
import csv,sys
def publish(src,dest):
    for name in ['cuts','mechanism']:
        with (src/(name+'.csv')).open(encoding='utf8') as fp:
            rows=list(csv.DictReader(fp))
        safe=[]
        for row in rows:
            if int(row['n'])<5:continue
            if name=='mechanism':
                h=row['scope']
                state=row['state']
                if h.startswith(('f_','s_','d_')):
                    if row['kind']=='order' and state!='all':continue
                    if row['kind']=='intervention':
                        if h.startswith('f_'):continue
                        if h.startswith(('s_','d_')) and state!='absent':continue
                if h.startswith('front_') and state=='present':continue
            safe.append(row)
        with (dest/(name+'.csv')).open('w',encoding='utf8',newline='') as fp:
            wr=csv.DictWriter(fp,list(rows[0]),lineterminator='\n')
            wr.writeheader()
            wr.writerows(safe)
if __name__=='__main__':
    src,dst=map(Path,sys.argv[1:])
    assert src.resolve()!=dst.resolve()
    publish(src,dst)
