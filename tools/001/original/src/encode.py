from pathlib import Path
import json,hashlib
from codec import Codec
L=Path('local/private')
R=Path('reports/001')

def main():
    rows=[json.loads(line) for line in (L/'development.jsonl').read_bytes().splitlines()]
    allmaps=[]
    codecs=[]
    checks={}
    for tag in ('q3','q25'):
        c=Codec(tag)
        codecs.append(c)
        encoded={}
        for q in rows:
            names=[t['name'] for t in q['function']]
            assert len(set(names))==len(names)>=2
            encoded[q['id']]=[[c.paths(n,f) for n in names] for f in (0,1)]
        allmaps.append(encoded)
        out=json.dumps(encoded,separators=(',',':')).encode()
        with (L/(tag+'-paths.json')).open('xb') as file:file.write(out)
        checks[tag]=dict(c.stats,sha256=hashlib.sha256(out).hexdigest())
    a,b=codecs
    checks.update(base_bytes_equal=a.bytes==b.bytes,normalized_merges_equal=a.merge==b.merge,
                  all_paths_equal=allmaps[0]==allmaps[1],development=len(rows))
    checks["views"]=1 if checks["all_paths_equal"] else 2
    (R/'encoding.json').write_text(json.dumps(checks,indent=2),encoding='utf8')
    print(checks)

if __name__=="__main__":main()
