"""Second implementation: no trie imports. Recursively partition residual rows."""
from itertools import combinations
from collections import defaultdict

def partition(entries):
    agenda=[((),list(set(entries)))]
    table={}
    leaves={}
    while agenda:
        h,rows=agenda.pop()
        table[h]={a for _,a in rows}
        groups=defaultdict(list)
        for rest,a in rows:
            if rest:
                groups[rest[0]].append((rest[1:],a))
            else:
                assert len(rows)==1 and h not in leaves
                leaves[h]=a
                table[h+(-1,)]=set([a])
        for t,items in groups.items():
            agenda.append((h+(t,),items))
    depth={}
    for p,a in leaves.items():
        depth[p]=max([next(i for i in range(min(len(p),len(q))) if p[i]!=q[i])+1
                      for q,b in leaves.items() if a!=b],default=0)
    return table,leaves,depth

def validate(trie,entries):
    table,leaves,depth=partition(entries)
    assert trie.reach==table and trie.map==leaves and trie.depths==depth
    return [len(table),len(leaves)]

def classify(entries,canon,begin,engine):
    # Scan lexical prefixes by action, independent of trie node reachability.
    prefixes=defaultdict(set)
    for p,a in entries:
        for k in range(1,len(p)+1):prefixes[p[:k]].add(a)
    def informative(p):
        return len(engine.decode(list(p),skip_special_tokens=False).encode())>begin
    second=any(len(v)>1 and informative(p) for p,v in prefixes.items())
    before=after=False
    for a in set(x[1] for x in entries):
        seqs=set(p for p,v in entries if v==a)
        for p,q in combinations(seqs,2):
            i=next(j for j,(v,w) in enumerate(zip(p,q)) if v!=w)
            if i>0 and len(prefixes[p[:i]])==1:continue
            if i and informative(p[:i]):before=True
            if any(informative(s[:i+1]) and len(prefixes[s[:i+1]])>1 for s in [p,q]):after=True
    return second,before,after

def direct(left,right,start,engine):
    merged=left+right
    n=next(k for k in range(min(len(p) for p,a in merged)) if len(set(p[k] for p,a in merged))>1)
    if len(set(p[n] for p,a in merged))!=2:return False
    for rows,limit in zip([left,right],start):
        t=rows[0][0][n]
        branch={(p[n+1:],a) for p,a in merged if p[n]==t}
        if branch!={(p[n+1:],a) for p,a in rows}:return False
        if len(engine.decode(list(rows[0][0][:n+1]),skip_special_tokens=False).encode())>limit:return False
    return set(a for _,a in left)==set(a for _,a in right)

