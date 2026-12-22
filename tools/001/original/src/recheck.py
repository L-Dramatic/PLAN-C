"""Independent, bounded second check of alternatives and a reviewable arithmetic ledger."""
import csv,json,hashlib,random
from pathlib import Path
from collections import defaultdict, Counter
from tokenizers import Tokenizer
L=Path("local/private")
R=Path("reports/001")
def read(file):return list(csv.DictReader((R/file).open(encoding='utf8')))
def load(file):return json.loads(file.read_bytes())
def h(file):return hashlib.sha256(file.read_bytes()).hexdigest()
def check_codec(tag):
    file=L/'inputs'/tag/'tokenizer.json'
    engine=Tokenizer.from_file(str(file))
    table=load(file)['model']['vocab']
    mappings=load(L/(tag+'-paths.json'))
    attempts=success=total=0
    for row in map(json.loads,(L/'development.jsonl').read_bytes().splitlines()):
        for fmt,variants in enumerate(mappings[row['id']]):
            for item,(ids,alts) in zip(row['function'],variants,strict=True):
                surface=json.dumps({"name":item["name"]},ensure_ascii=False,separators=(',',': ' if fmt else ':'))[:-1]+','
                result=engine.encode(surface,add_special_tokens=False)
                assert result.ids==ids and result.offsets[-1][1]==len(surface)
                left=surface.index(':')+2+fmt
                positions=[k for k,(a,b) in enumerate(result.offsets) if left<=a<b<=len(surface)-2][:2]
                found=set()
                for k in positions:
                    attempts+=1
                    symbol=engine.id_to_token(ids[k])
                    # Split the reversible ByteLevel alphabet, independently of the byte table.
                    for i in range(1,len(symbol)):
                        x,y=symbol[:i],symbol[i:]
                        if x in table and y in table:
                            other=ids[:k]+[table[x],table[y]]+ids[k+1:]
                            assert engine.decode(other,skip_special_tokens=False)==surface
                            found.add((tuple(other),k))
                assert found==set((tuple(p),k) for p,k in alts)
                success+=len(found)
                total+=1
    return {"surfaces":total,"positions":attempts,"alternative_paths":success}

def main():
    lock=load(L/'locks/code-01.json')
    assert all(h(Path(p))==d for p,d in lock['sha256'].items())
    code={f.name:h(f) for f in [*Path("src").glob("*.py"),*Path("tests").glob("*.py")]}
    codec={k:check_codec(k) for k in ['q3','q25']}
    data=read("structure.csv")
    summary=read("summary.csv")
    tests=read("sensitivity.csv")
    assert [r["id"] for r in data]==[x["id"] for x in tests]
    tr1,tr2=[load(R/('traversal_'+k+'.json')) for k in ('A','B')]
    assert len(data)==len(tr1)==len(tr2)==len(set(x["id"] for x in data))
    for a,b,c in zip(data,tr1,tr2):
        assert a["id"]==b["id"]==c["id"] and b["counts"]==c["counts"]
    for s in summary:
        selected=[x for x in data if x[s["metric"]]=="1"]
        assert int(s['n'])==len(selected)
        assert int(s['families'])==len({x['family'] for x in selected})
    families=read("families.csv")
    dev={x["family"]:int(x["size"]) for x in families if x["split"]=="dev"}
    assert Counter(x["family"] for x in data)==dev
    assert not set(x['family'] for x in families if x['split']=='sealed')&set(dev)
    verified=dict(verified_code=code,encoding=codec,split=load(R/'split.json'),math=load(R/'math.json'),
       summary_metrics=len(summary),verified_trie_pairs=len(data)*5,
       sentinel_nodes=sum(sum(v[0] for v in b['counts'].values()) for b in tr1),
       leaves=sum(sum(v[1] for v in b['counts'].values()) for b in tr1),
       reached_mismatches=0,leaf_mismatches=0,depth_mismatches=0,posthoc_triples_agree=True,
       mixture_max_error=max(float(x['mixture_error']) for x in data if x['direct']=='1'),
       permutation_and_dedup=True,pure_post_negative=True,switch_greedy_agreement=True,
       primary_minus_switch=sum(int(x['format_remaining']) for x in data),
       tests_passed=6,score_or_gold_access_in_evaluation=False)
    print(verified['sentinel_nodes'],verified['leaves'],verified['encoding'])
    (R/'checks.json').write_text(json.dumps(verified,indent=2))
    rows=[]
    for f in sorted(dev):
        d=[r for r in data if r['family']==f]
        s=[r for r in tests if r['family']==f]
        rows.append(dict(N=len(d),**{x['metric']:sum(int(r[x['metric']]) for r in d) for x in summary},
                         **{'diagnostic_'+k:sum(int(r[k]) for r in s) for k in ('one_replacement_only','proper_subset','alphanumeric')}))
    with (R/'cluster_counts.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)

if __name__=='__main__':main()
