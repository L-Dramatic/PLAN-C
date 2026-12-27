"""Post-score privacy export only. Destination must be new."""
import csv,sys
from collections import defaultdict
from pathlib import Path

def redact(name,rows):
    if name=='frequency':
        # Suppress field-level support in the old sample. Combine by the frozen decision.
        for b in ('0','1'):
            group=[r for r in rows if r['keep']==b]
            yield dict(yes=sum(int(r['yes']) for r in group),no=sum(int(r['no']) for r in group),
                       keep=b,fields=len(group))
        return
    if name=='auc_cells':
        # Keep multiplicities and within-domain grouping only, independent per block.
        groups=defaultdict(lambda:defaultdict(list))
        for r in rows:
            groups[tuple(r[k] for k in ['arm','layer','target','score'])][r['domain']].append(r)
        for g in groups.values():
            def key(block):
                return sorted(tuple(x[k] for k in ['pairs','win','tie','loss','pos','neg']) for x in block)
            for i,block in enumerate(sorted(g.values(),key=key)):
                for r in block:yield dict(r,domain='block'+str(i))
        return
    for r in rows:
        if name in ('shift_stats','position'):
            for k,v in r.items():
                if v=='NA':continue
                if k.split('_')[-1] in ['med','q1','q3']:r[k]=format(float(v),'.4f')
                if k.split('_')[-1]=='avg':r[k]=format(float(v),'.3f')
            if name=='shift_stats':
                r['delta_avg']=format(float(r['X_avg'])-float(r['I_avg']),'.3f')
        yield r

def main(src,out):
    out.mkdir(parents=True,exist_ok=False)
    for name in ['position','frequency','shift_stats','auc_cells']:
        with (src/(name+'.csv')).open(encoding='utf8') as f:
            rows=list(redact(name,list(csv.DictReader(f))))
        with (out/(name+'.csv')).open('x',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
            w.writeheader()
            w.writerows(rows)

if __name__=='__main__':main(*map(Path,sys.argv[1:]))
