"""Private-side projection only. No original modules, decoding, trees or sampling."""
from pathlib import Path
from collections import Counter, defaultdict
import csv, hashlib, json, secrets, sys

if not __debug__:
    raise RuntimeError("assertions required")
origin, private, public = map(Path, sys.argv[1:])
r = origin / "reports/001"
out = public / "reports/001"
sup = out / "supplement"
sup.mkdir(exist_ok=True, parents=True)
layouts = "compact space union eq0 eq1".split()
metrics = "min_step max_step paths nodes surfaces unshared_tokens shared_edges score_prefixes".split()
W = "WITHHELD"

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def load(p):
    return json.loads(p.read_bytes())

def dump(p, obj):
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False)+"\n", encoding="utf8", newline="\n")

def table(p):
    with p.open(encoding="utf8") as f:
        return list(csv.DictReader(f))

def write(p, rows):
    rows = list(rows)
    with p.open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

def keyed(rows):
    d = {x["id"]: x for x in rows}
    assert len(d) == len(rows)
    return d

m = load(r/"manifest.json")
assert m["task_sha256"] == "1bef4d0206b52c07b18faf17dcbf20d3f5d51a3f0abf6ecdbbcffdfc59537797"
assert m["protocol_sha256"] == sha(r/"protocol.json")
for name in ("AI_REVIEW.md bootstrap.json checks.json cluster_counts.csv cost.csv counterexamples.json "
             "encoding.json math.json PRIOR_ART.md REPORT.md RESOURCES.md sensitivity.csv "
             "split.json structure.csv summary.csv traversal_A.json traversal_B.json").split():
    assert sha(r/name) == m["artifacts"][name]
for name in "AI_REVIEW.md checks.json cost.csv encoding.json math.json PRIOR_ART.md protocol.json REPORT.md RESOURCES.md split.json summary.csv".split():
    data = (r/name).read_bytes().replace(b"\r\n", b"\n")
    if name == "REPORT.md":
        data = data.replace(b"(cluster_counts.csv)", b"(families.csv)")
        data=data.decode("utf8").replace("题表实测 2、3、4 个候选的题分别为 79、85、36。","").encode("utf8")
    if name in ("checks.json","split.json"):
        meta_split=json.loads(data)
        meta_split.get("split",meta_split).pop("size_hist_all")
        dump(out/name,meta_split)
    else:
        (out/name).write_bytes(data)
checks = load(r/"checks.json")
for name, digest in checks["verified_code"].items():
    assert Path(name).name == name and name.endswith(".py")
    rel = ("tests/" if name.startswith("test_") else "src/")+name
    assert sha(origin/rel) == digest
    target = public/"tools/001/original"/rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes((origin/rel).read_bytes())
hist = public/"tools/001/original/review/verify_review.py"
hist.parent.mkdir(parents=True, exist_ok=True)
hist.write_bytes((origin/"review/verify_review.py").read_bytes())
meta = {k:m[k] for k in ("round","status","snapshot","task_bytes","task_sha256","protocol_sha256",
    "protocol_frozen","code_lock","environment","failures","resources","commands","assembled")}
meta["source_receipts"] = [{k:v[k] for k in ("time","url","path","size","sha256","header")} for v in m["source_receipts"]]
meta["original_result_hashes"] = {n:m["artifacts"][n] for n in (
    "structure.csv sensitivity.csv checks.json math.json summary.csv cost.csv cluster_counts.csv "
    "traversal_A.json traversal_B.json counterexamples.json REPORT.md encoding.json bootstrap.json").split()}
meta["release"] = dict(version="001 sync v2", scope="development only", original_changed=False,
                       historical_commands_only=True, public_hashes="FILES.csv")
dump(out/"manifest.json",meta)
data = keyed(table(r/"structure.csv"))
sens = keyed(table(r/"sensitivity.csv"))
a,b,c = [keyed(load(r/(k+".json"))) for k in ("traversal_A","traversal_B","counterexamples")]
enc = load(r/"encoding.json")
for tag in ("q3","q25"):
    cache = origin/"local/private"/(tag+"-paths.json")
    assert sha(cache)==enc[tag]["sha256"]==enc["q3"]["sha256"]
paths = load(cache)
assert data.keys()==a.keys()==b.keys()==c.keys()==paths.keys()==sens.keys()
sizes = Counter(x["family"] for x in data.values())
mapping = private/"map.json"
if not mapping.exists():
    with mapping.open("x",encoding="utf8") as f:
        json.dump([{k:tag+secrets.token_hex(8) for k in keys} for tag,keys in [("s",data),("g",sizes)]],f)
qid,fid = load(mapping)
for keys, mp in [(data,qid),(sizes,fid)]:
    assert keys.keys()==mp.keys() and len(set(mp.values()))==len(keys)
boot = load(r/"bootstrap.json")
boot["giant"]=fid[boot["giant"]]
dump(out/"bootstrap.json",boot)
clusters = table(r/"cluster_counts.csv")
names = list(clusters[0])[1:]
groups = defaultdict(list)
for k,v in data.items():
    groups[v["family"]].append(k)
    assert v["family"]==sens[k]["family"] and v["view"]=="q3"
    for col in names:
        if col.startswith("diagnostic_"):
            v[col]=sens[k][col.removeprefix("diagnostic_")]
    for x,y in zip("triple before both_children child canonical_alt".split(),
                   "eq_witness eq_pre_shared eq_both_children eq_child_shared eq_witness".split()):
        assert sens[k][x]==v[y]
assert len(clusters)==len(groups)
for g,row in zip(sorted(groups),clusters):
    assert int(row["N"])==sizes[g]
    for col in names:
        assert int(row[col])==sum(int(data[k][col]) for k in groups[g])

# Protect rare combinations. Partition by family size, core paired outcomes and then
# only admit further exact fields if all released subgroups remain non-singletons.
bins=defaultdict(list)
for k,x in data.items():
    n=sizes[x["family"]]
    second=x["second"]
    eq=x["eq_witness"]
    if n==2:
        second=eq=W
    if n==1 and eq=="1" and x["tools"]=="2":
        second=W
    bins[n,second,eq].append(k)
assert min(map(len,bins.values()))>=2
columns = ["tools","eq_pre_shared","eq_both_children","eq_post","diagnostic_one_replacement_only",
           "diagnostic_proper_subset","eq_alt_only_witness","eq_canonical_competitor","eq_two_sided_children"]
bundles = [[f"{l}_{p}" for l in ls] for p in metrics for ls in (layouts[:3],layouts[3:])]+[["mixture_error"]]
wcols = ["w"+str(f)+"_"+v for f in (0,1) for v in ("fork","reach","left","right","overlap","has_canonical")]
for k,x in data.items():
    for f in (0,1):
        ex=c[k]["witness"].get(str(f))
        if ex:
            orig=paths[k][f][ex["action"]][0]
            vals=[ex["fork"],len(ex["reach"]),len(ex["left"]),len(ex["right"]),
                  len(set(ex["left"])&set(ex["right"])),int(orig in [ex["p"],ex["q"]])]
        else:
            vals=["NA"]*6
        x.update(zip(wcols[6*f:6*f+6],map(str,vals)))
release={k:{} for k in data}
for (size,second,eq),keys in bins.items():
    for k in keys:
        release[k].update(second0=second,second1=second,eq0_witness=eq,eq1_witness=eq)
        assert data[k]["second0"]==data[k]["second1"]==data[k]["second"]
        assert data[k]["eq0_witness"]==data[k]["eq1_witness"]==data[k]["eq_witness"]
    partitions=[keys]
    for bundle in [[col] for col in columns]+[[wcols[i],wcols[i+6]] for i in (5,0,2,3,4,1)]+bundles:
        nxt=[]
        for part in partitions:
            sub=defaultdict(list)
            for k in part:
                sub[tuple(data[k][col] for col in bundle)].append(k)
            small=[key for key,v in sub.items() if len(v)<3]
            if small and sum(len(sub[key]) for key in small)<3 and len(small)<len(sub):
                small.append(min((key for key in sub if key not in small),key=lambda key:(len(sub[key]),key)))
            if W in (second,eq) and bundle!=["tools"] and not (eq!="WITHHELD" and bundle[0] in wcols):
                sub={(W,)*len(bundle):part}
            elif small:
                sub[(W,)*len(bundle)]=[k for key in small for k in sub.pop(key)]
            for values,members in sub.items():
                nxt.append(members)
                for k in members:
                    release[k].update(zip(bundle,values))
        partitions=nxt
print("privacy groups",[(size,sec,eq,len(ks)) for (size,sec,eq),ks in bins.items()])


def freq(name, fields, counter):
    write(sup/(name+".csv"),(dict(zip(fields.split(),key),n=count) for key,count in sorted(counter.items())))

samples=[]; diag=[]; proofs=[]; families=[]
steps=Counter(); witness=Counter(); pdepth=Counter(); paired=Counter()
for k in sorted(data,key=qid.get):
    x=data[k]; z=release[k]; t=int(x["tools"]); fm=paths[k]
    assert len(fm)==2 and all(len(side)==t for side in fm)
    assert c[k]["main"]==int(x["main"]) and c[k]["direct"]==int(x["direct"])
    (h,i,j),=c[k]["format_node"]
    d=len(h)
    assert i!=j and all(p[:d+1]==h+[tok] for side,tok in zip(fm,[i,j]) for p,_ in side)
    assert a[k]["counts"]==b[k]["counts"]
    assert all(b[k][col] for col in ("reach_equal","leaves_equal","depth_equal","main_direct_agree","equivalence_agree"))
    depth=a[k]["steps"]
    assert depth["union"]==depth["compact"]+depth["space"]
    base=[[(p,"canonical",-1) for p,_ in side] for side in fm]
    aug=[[(p,"alternative",pos) for orig,alts in side for p,pos in alts] for side in fm]
    for side in fm:
        for orig,alts in side:
            assert all(len(p)==len(orig)+1 and p[:pos]==orig[:pos] and p[pos+2:]==orig[pos+1:] for p,pos in alts)
    specs=[*base,base[0]+base[1],base[0]+aug[0],base[1]+aug[1]]
    for l,seq in zip(layouts,specs):
        vals={m:int(x[l+"_"+m]) for m in metrics}
        assert a[k]["counts"][l]==[vals["nodes"],vals["paths"]]
        assert len(seq)==len(depth[l])==vals["paths"]==len(set(tuple(p) for p,_,_ in seq))
        assert (min(depth[l]),max(depth[l]))==(vals["min_step"],vals["max_step"])
        assert sum(len(p) for p,_,_ in seq)==vals["unshared_tokens"]
        for (p,role,pos),v in zip(seq,depth[l]):
            assert 0<v<=len(p)
            steps[l,role,v]+=1
            if l in ("eq0","eq1") and role=="alternative":
                pdepth[l,pos]+=1
        diag.append(dict(sample=qid[k],layout=l,**{m:z[l+"_"+m] for m in metrics},
                         ab_node_delta=b[k]["counts"][l][0]-vals["nodes"],
                         ab_path_delta=b[k]["counts"][l][1]-vals["paths"],
                         **{col:int(b[k][col]) for col in ("reach_equal","leaves_equal","depth_equal")}))
    for f in range(2):
        ex=c[k]["witness"].get(str(f))
        assert bool(ex)==bool(int(x[f"eq{f}_witness"]))
        if ex:
            left,right,reach=map(lambda col:set(ex[col]),("left","right","reach"))
            act=ex["action"]; pos=ex["fork"]
            orig,alts=fm[f][act]
            assert act in left&right and left|right<=reach and len(reach)>=2
            assert ex["p"][:pos]==ex["q"][:pos] and ex["p"][pos]!=ex["q"][pos]
            assert all(p==orig or any(p==v for v,_ in alts) for p in (ex["p"],ex["q"]))
            for field,value in dict(fork=pos,reach=len(reach),left=len(left),right=len(right),
                                    overlap=len(left&right),has_canonical=int(orig in [ex["p"],ex["q"]])).items():
                witness["eq"+str(f),field,value]+=1
            paired["eq"+str(f),int(len(left)>1),int(len(right)>1),int(len(left&right)>1)]+=1
    assert x["eq_child_shared"]==x["eq_witness"]==x["diagnostic_alphanumeric"]
    assert x["eq_early"]==x["eq_canonical_alt_early"]=="1"
    assert all(aug)
    samples.append(dict(sample=qid[k],family=fid[x["family"]],view="q3=q25",status="ok",included=1,
                        exclusion="NA",tools=z["tools"],first=x["first"],main=x["main"],direct=x["direct"],
                        format_remaining=x["format_remaining"],third=x["third"],only_post=x["only_post"],
                        eq_early=x["eq_early"],eq_available=x["eq_available"],eq_canonical_alt_early=x["eq_canonical_alt_early"],
                        **{col:z[col] for col in ["second0","second1","eq0_witness","eq1_witness"]+columns[1:]},
                        child_shared=z["eq0_witness"],triple=z["eq0_witness"],alphanumeric=z["eq0_witness"],
                        reason=c[k]["reason"] if z["eq0_witness"]!=W else W,
                        **{col:z[col] for col in wcols}))
    def delta(col):
        return int(x["union_"+col])-sum(int(x[l+"_"+col]) for l in layouts[:2])
    proofs.append(dict(sample=qid[k],fork=d,distinct=int(i!=j),prefix_match=1,
                       root=z["tools"],left=z["tools"],right=z["tools"],overlap=z["tools"],
                       all_tools=1,min_overlap_ge2=int(t>=2),left_later=int(max(depth["union"][:t])>d+1),
                       right_later=int(max(depth["union"][t:])>d+1),ordered_depth_equal=1,
                       node_delta=delta("nodes"),edge_delta=delta("shared_edges"),score_delta=delta("score_prefixes"),
                       leaf_delta=delta("paths"),token_delta=delta("unshared_tokens"),
                       switch_A=int(c[k]["direct"]),agree_B=int(b[k]["main_direct_agree"]),
                       eq_agree=int(b[k]["equivalence_agree"]),mixture_error=z["mixture_error"]))
write(out/"structure.csv",samples)
write(sup/"diagnostics.csv",diag)
write(sup/"forks.csv",proofs)
freq("depths","layout role step",steps)
freq("positions","layout index",pdepth)
freq("witness","layout metric value",witness)
freq("local_branch","layout left_multi right_multi common_other",paired)
freq("mixture","error",Counter((x["mixture_error"],) for x in data.values()))
freq("joint","tools second0 second1 eq0_witness eq1_witness",Counter(tuple(x[c] for c in
    "tools second0 second1 eq0_witness eq1_witness".split()) for x in data.values()))

# Keep five-way numerical pairings in a separate distribution for each measure.
# Rare vectors become scalar marginals, with no row key, order or cross-measure join.
cost=[]
for metric in metrics:
    counts=Counter(tuple(int(x[l+"_"+metric]) for l in layouts) for x in data.values())
    residual=Counter()
    for values,n in sorted(counts.items()):
        if n>=3:
            cost.append(dict(metric=metric,scope="paired",**dict(zip(layouts,values)),n=n))
        else:
            for l,v in zip(layouts,values):
                residual[l,v]+=n
    for (l,v),n in sorted(residual.items()):
        cost.append(dict(metric=metric,scope=l,**{u:v if l==u else "NA" for u in layouts},n=n))
write(sup/"cost_distribution.csv",cost)
for g,counts in sorted(zip(sorted(groups),clusters),key=lambda pair:fid[pair[0]]):
    row=dict(family=fid[g],N=sizes[g])
    for col in names:
        source={"second":"second0","main_and_second":"second0","first_and_second":"second0",
                "eq_witness":"eq0_witness","eq_child_shared":"child_shared","remaining":"eq0_witness",
                "main_and_eq":"eq0_witness","diagnostic_alphanumeric":"alphanumeric"}.get(col,col)
        blocked=False
        for sample in samples:
            if sample["family"]!=fid[g]:
                continue
            if sample.get(source)==W or (col=="second_and_eq" and W in (sample["second0"],sample["eq0_witness"])):
                blocked=True
        row[col]=W if blocked and sizes[g]==1 else counts[col]
    families.append(row)
write(out/"families.csv",families)
freq("family_hist","metric size hits",Counter((name,int(row["N"]),int(row[name])) for row in clusters for name in names))
freq("diagnostic_pairs","metric second eq hit",Counter((name,x["second"],x["eq_witness"],x[name]) for x in data.values()
     for name in columns[1:]+["diagnostic_alphanumeric","eq_child_shared"]))
print("visible", {col:sum(s[col]!=W for s in samples) for col in samples[0] if any(s[col]==W for s in samples)})
print("numerical", {col:sum(d[col]!=W for d in diag) for col in metrics})

# Additional sums in unlinked, populated strata. Do not attach rare values to ids.
totals=defaultdict(Counter)
shifts=Counter()
for k,x in data.items():
    side=paths[k]
    for f,l in enumerate(layouts[:2]):
        t=len(side[f])
        dep=a[k]["steps"]
        for old,new in zip(dep[l],dep["eq"+str(f)][:t]):
            shifts[l,old,new]+=1
    for layout in layouts:
        tot=totals[x["tools"],x["second"],x["eq_witness"],layout]
        tot["n"]+=1
        for measure in metrics:
            tot[measure]+=int(x[layout+"_"+measure])
write(sup/"strata.csv",(dict(tools=t,second=s,eq=e,layout=l,**counts)
    for (t,s,e,l),counts in sorted(totals.items())))
freq("identity_change","layout base_step augmented_step",shifts)


# Pool exactly indistinguishable released records for additive analyses.
def signature(row):
    return tuple(v for col,v in row.items() if col not in ("sample","family"))
profiles=defaultdict(list)
family_lookup={x["family"]:x for x in families}
reverse={v:k for k,v in qid.items()}
for num,(x,y) in enumerate(zip(samples,proofs)):
    profiles[signature(x),signature(y),signature(family_lookup[x["family"]]),
             tuple(map(signature,diag[num*5:num*5+5]))].append(x)
assert min(map(len,profiles.values()))>=2
pooled=[]
for members in profiles.values():
    group="p"+members[0]["sample"][1:]
    for member in members:
        member["pool"]=group
    for l in layouts:
        pooled.append(dict(pool=group,layout=l,n=len(members),**{
            col:sum(int(data[reverse[x["sample"]]][l+"_"+col]) for x in members) for col in metrics}))
write(out/"structure.csv",samples)
write(sup/"pooled_cost.csv",pooled)
print("pools",len(profiles),Counter(map(len,profiles.values())))
