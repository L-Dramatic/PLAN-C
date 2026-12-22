import json
from collections import Counter, defaultdict
from score import loads, same, extract, fallback, rename

ARMS = {"old": ("A_greedy", "B_constrained"), "fresh": ("A_archived_greedy", "B_archived_xgrammar")}
FIELDS = set("query truth raw prediction raw_json_only parses parse_failed schema_valid schema_invalid "
             "strict_success tool_name_correct generated_tokens stopped_by_eos truncated".split())


def join(batch, lines, size=210, splits=("id", "ood")):
    arms = ARMS[batch]
    expected = {(s, i, a) for s in splits for i in range(size) for a in arms}
    excluded = Counter()
    errors = []
    rows = {}
    for line_no, line in enumerate(lines, 1):
        try:
            row = loads(line)
            arm = row["arm"]
            if batch == "fresh" and arm == "C_targeted_xgrammar":
                excluded[row["split"]] += 1
                continue
            if arm not in arms:
                errors.append(("unknown_arm", line_no))
                continue
            k = (row["split"], row["example_index"], arm)
            if type(k[1]) is not int or k not in expected:
                errors.append(("bounds", line_no))
            elif k in rows:
                errors.append(("duplicate", k))
            elif (FIELDS - row.keys() or not isinstance(row["raw"], str)
                  or not isinstance(row["query"], str) or not isinstance(row["truth"], dict)):
                errors.append(("fields", k))
            else:
                rows[k] = row
        except (ValueError, TypeError, KeyError):
            errors.append(("unreadable", line_no))
    errors.extend(("missing", k) for k in sorted(expected - rows.keys()))
    paired = []
    for split in splits:
        for i in range(size):
            a, b = [rows.get((split, i, x)) for x in arms]
            if a and b:
                if a["query"] != b["query"] or not same(a["truth"], b["truth"]):
                    errors.append(("mismatch", split, i))
                else:
                    paired.append(((batch, split, i), a, b))
    return paired, errors, dict(excluded)


def typed(x):
    if isinstance(x, dict):
        return tuple((k, typed(v)) for k, v in sorted(x.items()))
    if isinstance(x, list):
        return ("array", tuple(map(typed, x)))
    return type(x).__name__, x


def repeats(paired):
    result = {}
    for label, both in (("query", False), ("query_truth", True)):
        buckets = defaultdict(list)
        for key, a, _ in paired:
            buckets[(a["query"], typed(a["truth"]) if both else None)].append(key)
        duplicates = [ids for ids in buckets.values() if len(ids) > 1]
        result[label] = {"ids": duplicates, "pairs": dict(Counter(
            i[0] if i[0] == j[0] else "cross" for ids in duplicates
            for z, i in enumerate(ids) for j in ids[:z]))}
    return result


def changes(a, b, d):
    if a is None or b is None:
        return ("parse_transition" if (a is None) != (b is None) else "both_failed"), []
    if same(a, b):
        return ("same_object_changed_raw" if d else "unchanged"), []
    x, y = a.get("arguments"), b.get("arguments")
    diff = []
    if isinstance(x, dict) and isinstance(y, dict):
        diff += ["add:"+k for k in sorted(y.keys()-x.keys())]
        diff += ["drop:"+k for k in sorted(x.keys()-y.keys())]
        for k in sorted(x.keys() & y.keys()):
            if not same(x[k], y[k]):
                reason = "type" if type(x[k]) is not type(y[k]) else "value"
                if isinstance(x[k], list) and Counter(map(typed,x[k])) == Counter(map(typed,y[k])):
                    reason = "list_order"
                diff.append(reason+":"+k)
        if same(x, y) and not same(x, y, True):
            diff.append("key_order")
    elif not same(x, y):
        diff.append("shape")
    n = not same(a.get("name"), b.get("name"))
    return ("both" if n and not same(x,y) else "name" if n else "arguments" if not same(x,y) else "top"), diff


def select(paired, rules, out):
    # Write and close the decisions before the first correctness calculation.
    with out.open("x",encoding="utf8") as f:
        for key, a, _ in paired:
            obj, _ = extract(a["raw"])
            pick = fallback(not rules.errors(obj))
            p, count, reason = rename(obj, rules)
            assert same((obj or {}).get("arguments"), (p or {}).get("arguments"), True)
            print(json.dumps([key,pick,p,count,reason],ensure_ascii=False),file=f)


def evaluate(key, a, b, decision, rules, mismatches):
    batch, split, index = key
    saved, pick, p, count, reason = decision
    assert tuple(saved) == key
    (x, bare_a), (y, bare_b) = extract(a["raw"]), extract(b["raw"])
    gold = a["truth"]
    f, bare_f = (x, bare_a) if pick == "A" else (y, bare_b)
    assert same((x or {}).get("arguments"), (p or {}).get("arguments"), True)
    results = [rules.score(o,gold,j) for o,j in [(x,bare_a),(y,bare_b),(f,bare_f),(p,False)]]
    u,v,h,w = [r[0] for r in results]
    for letter, row, obj, flags in [("A",a,x,u),("B",b,y,v)]:
        expected = dict(flags, prediction=obj, truncated=row["generated_tokens"]>=219 and not row["stopped_by_eos"])
        for field, value in expected.items():
            if field not in row or not same(value, row[field]):
                mismatches.append((key,letter,field,value,row.get(field)))
    changed = a["raw"].strip()!=b["raw"].strip()
    label, diff = changes(x,y,changed)
    # P does not generate text. A deterministic name-only substitution is diagnostic only.
    import re
    projection = None
    if reason == "valid":
        projection = a["raw"]
    elif reason == "unique" and bare_a:
        tokens = list(re.finditer(r'("name"\s*:\s*)("(?:[^"\\]|\\.)*")',a["raw"]))
        if len(tokens)==1:
            i,j=tokens[0].span(2)
            text=a["raw"][:i]+json.dumps(p["name"])+a["raw"][j:]
            if same(loads(text),p,True):
                projection=text
    row = dict(batch=batch, split=split, index=index, tool=gold["name"], D=int(changed),
               E=int(u["parse_failed"] or u["tool_name_correct"] and u["schema_invalid"]),
               F_B=int(pick=="B"), P_try=int(count is not None), candidates=count if count is not None else "NA",
               reason=reason, rename=int(reason=="unique"), PB_eq=int(same(p,y)), PB_order=int(same(p,y,True)),
               PB_raw="NA" if projection is None else int(projection==b["raw"]),
               PB_norm=int(w["strict_success"]==v["strict_success"]),
               AB_eq=int(same(x,y)), AB_order=int(same(x,y,True)),
               AB_name_diff=int(not same((x or {}).get("name"),(y or {}).get("name"))),
               AB_arg_diff=int(not same((x or {}).get("arguments"),(y or {}).get("arguments"))),
               change=label,arg_diff="|".join(diff),missing=0,anomaly=0)
    for arm, flags in zip("ABFP",[u,v,h,w]):
        for k,field in zip(("parsed","V","T","S","exact","required","optional","noextra"),
                           ("parses","schema_valid","tool_name_correct","strict_success","strict_success_exact",
                            "required_args_correct","optional_args_correct","no_unstated_extra_argument")):
            row[arm+"_"+k] = int(flags[field])
    for letter, data in zip("AB",[a,b]):
        for k in ("generated_tokens","stopped_by_eos","truncated"):
            row[letter+"_"+k] = int(data[k])
    row["anomaly"]=int(bool(mismatches and mismatches[-1][0]==key))
    return row,results
