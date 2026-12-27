"""Only visible text and frozen paths. Costs include generated EOS."""
from protocol import *
def lex(row,layout,role,four):
    def words(s):return re.findall(r'[a-z]+|[0-9]+',s.lower())
    def hit(a,b):
        return a==b or (four and a.isalpha() and b.isalpha() and min(len(a),len(b))>=4 and
                        (a.startswith(b) or b.startswith(a)))
    def phrase(needle):
        w=words(needle)
        if not w:return False
        for who,u in row['turns']:
            if who!=role:continue
            z=words(u)
            for i in range(len(z)-len(w)+1):
                if all(hit(a,b) for a,b in zip(w,z[i:])):return True
        return False
    return [k for k,p in layout[row['service']]['fields'].items() if any(phrase(x) for x in [k,*p['enum']])]
def names(j):
    return [j+'-'+o for o in GROUPS[j]]+([j+'-U'] if j in ('P','Q') else [])
C=['E','P-U','Q-U','P-RAB','Q-AB','V','P-L0','P-L4','Q-L0','Q-L4','D','Dn','N-AB','N-BA','I','P-N']
def controls(q,layout,groups):
    pred={'E':{}}
    costs={'E':[0,0,0]}
    singles={}
    for j,x in groups.items():
        for k,y,n in zip(names(j),x['objs'],x['lengths'],strict=True):
            if j.startswith('I'):singles[j]=y
            else:pred[k]=y
            costs[k]=[1,x['input'],n]
    def combine(name,y,which):
        pred[name]=y
        costs[name]=list(map(sum,zip(*(costs[k] for k in which))))
    combine('I',dict(**singles['IA'],**singles['IB']),['IA-A','IB-B'])
    combine('V',groups['P']['objs'][vote(groups['P']['objs'])],names('P')[:6])
    flags={r+str(n):lex(q,layout,r,n==4) for r in ('USER','SYSTEM') for n in (0,4)}
    for j in ('P','Q'):
        for n in (0,4):
            y={k:v for k,v in pred[j+'-U'].items() if k in flags['USER'+str(n)]}
            combine(j+'-L'+str(n),y,[j+'-U'])
    a,b=layout[q['service']]['fields']
    for name,keys in [('D',flags['USER4']),('Dn',pred['N-AB'])]:
        pick=['P-ABR','P-RBA','P-RAB','P-U'][int(a in keys)+2*int(b in keys)]
        combine(name,pred[pick],[pick]+(['N-AB'] if name=='Dn' else []))
    combine('P-N',{k:v for k,v in pred['P-U'].items() if k in pred['N-AB']},['P-U','N-AB'])
    assert set(C)<=pred.keys() and len(C)==len(set(C))==16
    return dict(pred=pred,cost=costs,flags=flags)
