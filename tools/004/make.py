"""Local only. The mapping table and prompt template remain private."""
from pathlib import Path
import json, hashlib, sys
D=Path(sys.argv[1])
text=(D/'reports/004/TASK.md').read_text(encoding='utf8')
assert hashlib.sha256(text.encode()).hexdigest()==hashlib.sha256((D/'reports/004/TASK.md').read_bytes().replace(b'\r\n',b'\n')).hexdigest()
table=[line.strip('|').split(' | ') for line in text.splitlines() if line.startswith('| ') and ' / ' in line]
assert len(table)==8
template=text.split('用户消息固定为 ')[1].split(chr(96))[1]
rows=[]
gold={}
layout={}
for i,line in enumerate(table):
    name,display,*cols=[s.strip() for s in line]
    fields=dict(zip('RAB',[x.split(' / ') for x in cols],strict=True))
    assert all(len(x)==5 for x in fields.values())
    layout[name]=display
    props={fields[k][0]:dict(type='string',enum=fields[k][1:3]) for k in display}
    schema=dict(type='object',properties=props,required=[fields['R'][0]],additionalProperties=False)
    tool=dict(type='function',function=dict(name=name,description=name.replace('_',' ').capitalize()+'.',parameters=schema))
    for v in range(2):
        pick=dict(R=v,A=v^(i%2),B=v^((i//2)%2))
        obj={}
        for seq in 'R AR RA BR RB ARB BRA'.split():
            obj[seq]={fields[k][0]:fields[k][1+pick[k]] for k in seq}
            parts=[fields[k][3+pick[k]] for k in seq]
            body='. '.join(x[0].upper()+x[1:] for x in parts)+'.'
            msg=template.replace('TOOL',name).replace('CLAUSES',body)
            key=hashlib.sha256(msg.encode()).hexdigest()
            assert key not in gold
            rows.append(dict(key=key,user=msg,tool=tool))
            gold[key]=dict(answer=obj[seq],block=i,pair=v,seq=seq)
        for s in ('AR','BR','ARB'):
            assert obj[s]==obj[s[::-1]]
assert len(rows)==len(gold)==112 and sum(len(x['answer'])-1 for x in gold.values())==128
rows.sort(key=lambda q:(q['key'],q['user']))
for path,data in [('run/input.json',rows),('run/layout.json',layout),('answers/gold.json',gold)]:
    with (D/path).open('x',encoding='utf8',newline='\n') as f:json.dump(data,f)
print(len(rows),len(layout),48,16,128,96)
