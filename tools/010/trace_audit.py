"""Check the prompt-history digest column too. Encode only the input, never re-tokenize output."""
from evidence import *
import re,functools
def prompt(q):
    s='<|im_start|>system\n# Tools\n\nYou may call one or more functions to assist with the user query.\n\nYou are provided with function signatures within <tools></tools> XML tags:\n<tools>\n'
    s+=json.dumps(q['tool'],ensure_ascii=False)
    s+='\n</tools>\n\nFor each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:\n<tool_call>\n{"name": <function-name>, "arguments": <args-json-object>}\n</tool_call><|im_end|>\n<|im_start|>user\n'
    s+=q['user']+'<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'
    return s+'<tool_call>\n{"name": '+json.dumps(q['tool']['function']['name'])+', "arguments":'

def main():
    assert __debug__ and (D/'scored.json').exists()
    assert digest(tok)==hist('008','lock')['tokenizer']
    conf=read(tok)
    vs=conf['model']['vocab']
    ranks={(vs[a],vs[b]):(i,vs[a+b]) for i,(a,b) in enumerate(conf['model']['merges'])}
    byte={ord(v):i for i,v in vocabulary(tok).items() if len(v)==1}
    specials={x['content']:x['id'] for x in conf['added_tokens']}
    pattern=re.compile('('+'|'.join(map(re.escape,specials))+')')
    reg=conf['pre_tokenizer']['pretokenizers'][0]['pattern']['Regex']
    reg=reg.replace(r'\p{L}',r'\w').replace(r'\p{N}',r'\d').replace(r'\w\d',r'\w')
    reg=reg.replace(r'\w+',r'[^\W\d_]+').replace(r'[^\r\n\w]?',r'(?:[^\r\n\w]|_)?').replace(r'[^\s\w]+',r'(?:[^\s\w]|_)+')
    @functools.lru_cache(None)
    def bpe(piece):
        ids=[byte[x] for x in piece.encode()]
        while True:
            match=min(((ranks[pair],i) for i,pair in enumerate(zip(ids,ids[1:])) if pair in ranks),default=None)
            if not match:return ids
            (_,v),i=match
            ids[i:i+2]=[v]
    layout,template=read(A/'run/schema.json'),read(A/'run/template.json')
    pre=read(A/'returned/pre1.json')['prompts']
    totals=Counter()
    for i,q in enumerate(read(A/'run/input.json')):
        text=prompt(prepare(q,layout,'N',template)[0])
        rec=read(A/'returned'/f'q{i:03}.json')
        assert rec['lock']==digest(A/'run/lock.json')
        n=rec['groups']['N']
        assert pre[i]['N']==n['prompt'] and sha(text.encode())==n['prompt'][0]
        ids=[]
        for part in pattern.split(text):
            if part in specials:ids.append(specials[part])
            else:
                pieces=re.findall(reg,part)
                assert ''.join(pieces)==part
                for piece in pieces:ids.extend(bpe(piece))
        assert len(ids)==n['prompt'][2] and sha(json.dumps(ids).encode())==n['prompt'][1],i
        for o,path,trace in zip(ORD,n['paths'],n['traces'],strict=True):
            for j,item in enumerate(trace):
                assert sha(json.dumps([ids,path[:j]]).encode())==item[0]
                totals[o]+=1
    print(json.dumps(dict(prompts=len(pre),history_hashes=totals)))
if __name__=='__main__':main()
