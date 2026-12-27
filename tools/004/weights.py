from watch import available
"""Bound temporary load memory by releasing safetensors views after each slice."""
from pathlib import Path
M=Path("model")
from math import prod
import json,struct
path=M/"model.safetensors"
def header():
    with path.open("rb") as f:
        n=struct.unpack("<Q",f.read(8))[0]
        assert n<2**20
        raw=json.loads(f.read(n))
        raw.pop("__metadata__",None)
        assert all(v["dtype"]=="BF16" for v in raw.values())
    return raw
def size():
    raw=header()
    return 4*sum(prod(t["shape"]) for k,t in raw.items() if k!="lm_head.weight")
def load_cpu():
    import torch
    from safetensors import safe_open
    from transformers import AutoConfig, AutoModelForCausalLM
    from transformers.modeling_utils import no_init_weights
    cfg=AutoConfig.from_pretrained(str(M.resolve()),local_files_only=True,trust_remote_code=False)
    assert cfg.tie_word_embeddings and cfg.model_type=="qwen3"
    with no_init_weights():
        net=AutoModelForCausalLM.from_config(cfg,trust_remote_code=False,dtype=torch.float32,attn_implementation="eager")
    net.tie_weights()
    net.requires_grad_(False).eval()
    assert net.lm_head.weight is net.model.embed_tokens.weight
    sd=net.state_dict()
    assert set(sd)==set(header())
    assert 4*sum(t.numel() for t in net.parameters())==size()
    with torch.no_grad():
        for name,t in sorted(sd.items(),key=lambda kv:kv[0]=="lm_head.weight"):
            assert t.dtype==torch.float32 and list(t.shape)==header()[name]["shape"]
            for j in range(0,len(t),4096):
                if available()<1024**3:raise MemoryError("load reserve")
                with safe_open(str(path),framework="pt",device="cpu") as source:
                    x=source.get_slice(name)[j:j+4096]
                    dst=t[j:j+4096]
                    if name=="lm_head.weight":
                        assert torch.equal(dst,x.float()),"tied weights differ"
                    else:dst.copy_(x)
                    assert torch.isfinite(dst).all()
                    del x
    return net
