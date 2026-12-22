from fetch import *
from pip._vendor.packaging.tags import sys_tags
from pip._vendor.packaging.utils import parse_wheel_filename
tags=set(sys_tags())
pins="""transformers 4.57.3 tokenizers 0.22.1 xgrammar 0.2.3 apache-tvm-ffi 0.1.9 numpy 2.3.5 huggingface-hub 0.36.0 filelock 3.20.0 fsspec 2025.12.0 packaging 25.0 pyyaml 6.0.3 regex 2025.11.3 requests 2.32.5 safetensors 0.7.0 tqdm 4.67.1 colorama 0.4.6 typing-extensions 4.15.0 sympy 1.14.0 mpmath 1.3.0 networkx 3.6.1 jinja2 3.1.6 markupsafe 3.0.3 certifi 2025.11.12 charset-normalizer 3.4.4 idna 3.11 urllib3 2.6.3 pydantic 2.12.5 annotated-types 0.7.0 pydantic-core 2.41.5 typing-inspection 0.4.2 psutil 7.2.2 setuptools 80.9.0""".split()
for name,version in list(zip(pins[::2],pins[1::2]))+[('torch','2.10.0+cpu')]:
 try:
  if name=="torch":
   url,hashval=re.search(r'href="(https://[^"]+/torch-2.10.0%2Bcpu-cp313-cp313-win_amd64.whl)#sha256=(\w+)',Path("cache/torch").read_text(encoding="utf8")).groups()
   get(url,"wheels/"+urllib.parse.unquote(url.split("/")[-1]),180000000,hashval)
  else:
   data=json.loads(get(f"https://pypi.org/pypi/{name}/{version}/json",'cache/'+name,5000000))
   candidates=[x for x in data['urls'] if x['filename'].endswith('.whl') and parse_wheel_filename(x['filename'])[-1]&tags and not x['yanked']]
   row=sorted(candidates,key=lambda x:'any.whl' in x['filename'])[0]
   assert row['url'].startswith('https://files.pythonhosted.org/')
   get(row['url'],"wheels/"+row["filename"],row['size'],row["digests"]["sha256"])
 except Exception as exc:print("failed",name,type(exc).__name__,flush=True)
