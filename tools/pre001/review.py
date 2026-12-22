"""Post-run evidence check, reads only previously selected diagnostics. Not a new scoring run."""
import json
import sys
from pathlib import Path
from collections import Counter

folder=Path(sys.argv[1])
schema=json.loads((folder.parent/"inputs/data/schema.json").read_bytes())
required={s["name"]:set(s["parameters"]["required"]) for s in schema["tools"]}
reviews=json.loads((folder/"review.json").read_bytes())
notes=[]
for rec in reviews:
    x=rec["flags"]
    a,b=rec["archive"]
    g=a["truth"]
    assert g==b["truth"] and a["query"]==b["query"]
    assert (a["raw"].strip()!=b["raw"].strip())==bool(x["D"])
    result={"key":rec["key"],"change":x["change"],"delta":x["arg_diff"]}
    for label,item in [("A",a),("B",b)]:
        try:
            obj=json.loads(item["raw"])
        except json.JSONDecodeError as e:
            assert item["prediction"] is None and not x[label+"_parsed"]
            result[label]={"parse":e.msg,"offset":e.pos}
            continue
        assert obj==item["prediction"]
        args,truth=obj["arguments"],g["arguments"]
        lost=set(truth)-args.keys()
        extra=args.keys()-truth.keys()
        result[label]=dict(wrong_name=obj["name"]!=g["name"],extra=sorted(extra),
                           missing_required=sorted(lost & required[g["name"]]),
                           missing_requested_optional=sorted(lost-required[g["name"]]),
                           different=sorted(k for k in args.keys()&truth.keys() if args[k]!=truth[k]),
                           eos=item["stopped_by_eos"],tokens=item["generated_tokens"],truncated=item["truncated"])
        if x["A_S"]!=x["B_S"]:
            # Additional literal-equality observation on flips only, not a scoring rule.
            assert (obj==g)==bool(x[label+"_S"])
    result["reviewed_failures"]=[v[1]["failures"] for v in rec["diagnostics"]]
    if x["rename"]:
        selected=rec["selection"][1]
        result["rename_correct_name"]=selected["name"]==g["name"]
        result["rename_equals_B"]=selected==b["prediction"]
        assert list(selected["arguments"].items())==list(a["prediction"]["arguments"].items())
    notes.append(result)
with (folder/"reviewed.json").open("x",encoding="utf8") as f:
    json.dump(notes,f,indent=2,ensure_ascii=False)
print("Records reviewed:",len(notes))
print("Flip changes:",Counter((v["flags"]["batch"],v["flags"]["A_S"],v["flags"]["change"]) for v in reviews
                              if v["flags"]["A_S"]!=v["flags"]["B_S"]))
