"""Local mock-only exercise of all fourteen paths. Uses no weights or labels."""
from types import SimpleNamespace
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from backend import *
from rebuild import reconstruct
def check(root,env):
    import types,torch
    sys.modules['resource']=types.ModuleType('resource') if sys.platform=='win32' else __import__('resource')
    import run
    run.available=lambda:2**30
    class KV:
        def __init__(self,n):self.n=n
        def crop(self,n):self.n=n
        def get_seq_length(self):return self.n
    def fake(input_ids,past_key_values=None,use_cache=True,logits_to_keep=1):
        n=input_ids.shape[1]+(past_key_values.n if past_key_values else 0)
        logits=torch.arange(env[3],dtype=torch.float32).view(1,1,-1).expand(1,logits_to_keep,-1)
        return SimpleNamespace(logits=logits,past_key_values=KV(n))
    q=read(root/'input.json')[0]
    layout=read(root/'schema.json')
    template=read(root/'template.json')
    groups={j:run.solve(fake,q,layout,env,True,read(root/'config.json'),j,template) for j in GROUPS}
    rev={s:i for i,s in env[1].items()}
    for j,x in groups.items():reconstruct(q,x,layout,env[1],rev,j,template)
    assert sum(len(x['paths']) for x in groups.values())==14
    print('mock 14 passed')
