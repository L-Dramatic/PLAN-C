"""Offline audit of public 001 evidence only. No original modules or resampling."""
from pathlib import Path
from collections import Counter, defaultdict
import csv, json, hashlib, math, re

if not __debug__:
    raise RuntimeError("Run without -O")
root = Path(__file__).resolve().parents[2]
report = root/"reports/001"
W = "WITHHELD"
tol = 1e-12
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def obj(name):
    return json.loads((report/(name+".json")).read_bytes())

def read(name, keys):
    with (report/(name+".csv")).open(encoding="utf8", newline="") as f:
        rows=list(csv.DictReader(f))
    assert rows and all(None not in x and all(x.values()) for x in rows),name
    def key(x):
        return tuple(x[k] for k in keys.split())
    assert len(set(map(key,rows)))==len(rows),name
    return rows

def extra(name,keys):
    return read("supplement/"+name,keys)

def index(name,key):
    return {x[key]:x for x in read(name,key)}

def freq(rows):
    return sum(int(x["n"]) for x in rows)

def validate_files():
    inventory=read("FILES","path")
    for x in inventory:
        p=root/x["path"]
        assert root in p.resolve().parents and sha(p)==x["sha256"] and p.stat().st_size==int(x["bytes"]),p
        if p.suffix==".csv":
            with p.open(encoding="utf8",newline="") as file:
                assert sum(1 for row in csv.reader(file))-1==int(x["rows"])
    return len(inventory)

manifest=obj("manifest")
checks=obj("checks")
protocol=obj("protocol")
enc=obj("encoding")
boot=obj("bootstrap")
split=obj("split")
assert manifest["protocol_sha256"]==sha(report/"protocol.json")
assert manifest["task_sha256"]==protocol["task_sha256"]
assert checks["split"]==split and checks["math"]==obj("math")
for fn,digest in checks["verified_code"].items():
    assert sha(root/"tools/001/original"/("tests" if fn.startswith("test_") else "src")/fn)==digest
assert enc["views"]==1 and enc["all_paths_equal"] and enc["base_bytes_equal"] and enc["normalized_merges_equal"]
assert enc["q3"]["sha256"]==enc["q25"]["sha256"]
samples=index("structure","sample")
families=index("families","family")
forks=index("supplement/forks","sample")
layouts="compact space union eq0 eq1".split()
measures="min_step max_step paths nodes surfaces unshared_tokens shared_edges score_prefixes".split()
diagnostics={(x["sample"],x["layout"]):x for x in extra("diagnostics","sample layout")}
N=len(samples); K=len(families)
size=Counter(x["family"] for x in samples.values())
assert N==split["dev"]==enc["development"] and K==split["dev_families"]
assert size=={k:int(x["N"]) for k,x in families.items()}
assert samples.keys()==forks.keys() and len(diagnostics)==N*len(layouts)==checks["verified_trie_pairs"]
assert set(diagnostics)=={(k,l) for k in samples for l in layouts}, "incomplete condition pairs"
assert all(re.fullmatch("s[0-9a-f]{16}",k) for k in samples)
assert all(re.fullmatch("g[0-9a-f]{16}",k) for k in families)
giant=max(size,key=size.get)
assert boot["giant"]==giant and boot["largest"]==size[giant]
assert boot["resamples"]==protocol["bootstrap"]["replicates"] and boot["seed"]==protocol["bootstrap"]["seed"]
assert abs(sum(n*n for n in size.values())/N**2-boot["HHI"])<=tol
by_family=defaultdict(Counter)
classes=Counter()
def fingerprint(x):
    return tuple(v for k,v in x.items() if k not in ("family","sample"))

for k,x in samples.items():
    g=x["family"]
    assert (x["view"],x["status"],x["included"],x["exclusion"])==("q3=q25","ok","1","NA")
    f=forks[k]; d=int(f["fork"])
    rows=[diagnostics[k,l] for l in layouts]
    classes[(fingerprint(x),fingerprint(f),fingerprint(families[g]),*(fingerprint(y) for y in rows))]+=1
    for y in rows:
        assert y["ab_node_delta"]==y["ab_path_delta"]=="0"
        assert y["reach_equal"]==y["leaves_equal"]==y["depth_equal"]=="1"
        if y["nodes"]!=W and y["paths"]!=W and y["shared_edges"]!=W:
            assert int(y["nodes"])==1+int(y["paths"])+int(y["shared_edges"])
    if x["tools"]!=W:
        assert all(f[v]==x["tools"] for v in ("root","left","right","overlap"))
        assert int(f["overlap"])>=2
        for l,y in zip(layouts,rows):
            if y["surfaces"]!=W:
                assert int(y["surfaces"])==int(x["tools"])*(1+(l=="union"))
    for y,col in zip(rows[:2],("left_later","right_later")):
        if y["max_step"]!=W:
            assert (int(y["max_step"])>d+1)==bool(int(f[col]))
    # A single pure fork covering every candidate exhausts all format differences.
    first=all(f[v]=="1" for v in ("distinct","prefix_match","min_overlap_ge2"))
    main=first and f["left_later"]==f["right_later"]=="1"
    delta={"node_delta":-d-1,"score_delta":-d-1,"edge_delta":-d,"leaf_delta":0,"token_delta":0}
    accounting=all(int(f[v])==u for v,u in delta.items())
    for col,m in zip(delta,("nodes","score_prefixes","shared_edges","paths","unshared_tokens")):
        if all(y[m]!=W for y in rows[:3]):
            assert int(rows[2][m])-sum(int(y[m]) for y in rows[:2])==int(f[col])
    # The pre-name and residual byte/leaf tests are historical certificates.
    direct=first and accounting and all(f[v]=="1" for v in
          ("all_tools","ordered_depth_equal","switch_A","agree_B"))
    assert f["eq_agree"]=="1" and direct and main and f["all_tools"]=="1"
    for col,val in dict(first=first,main=main,direct=direct,format_remaining=main and not direct,
                        third=False,only_post=False).items():
        assert int(x[col])==val,(k,col)
        by_family[col][g]+=int(val)
    assert x["second0"]==x["second1"] and x["eq0_witness"]==x["eq1_witness"]
    assert x["child_shared"]==x["triple"]==x["alphanumeric"]==x["eq0_witness"]
    if x["eq0_witness"]!=W:
        assert x["reason"]==("informative" if int(x["eq0_witness"]) else "only-envelope")
    if x["eq_pre_shared"]!=W:
        assert int(x["eq0_witness"])==(int(x["eq_pre_shared"]) or int(x["child_shared"]))
assert min(classes.values())>=2
for layout in layouts:
    assert {samples[k]["family"] for k,l in diagnostics if l==layout}==size.keys()
assert all(checks[x]==0 for x in ("leaf_mismatches","reached_mismatches","depth_mismatches"))
assert sum(by_family["format_remaining"].values())==checks["primary_minus_switch"]

# Independently enumerate the public, unkeyed joint outcomes. All observed
# format cases have an early, reducible switch and no third class (verified above).
joint=extra("joint","tools second0 second1 eq0_witness eq1_witness")
assert freq(joint)==N and all(int(v["n"])>1 for v in joint)
counts=Counter()
cells=Counter()
for v in joint:
    t,s0,s1,e0,e1,n=map(int,v.values())
    assert s0==s1 and e0==e1
    s=s0 or s1
    e=e0 or e1
    cells[t,s,e]+=n
    for name,value in dict(second0=s0,second1=s1,eq0_witness=e0,eq1_witness=e1,
            second=s,eq_witness=e,remaining=e,main_and_eq=e,main_and_second=s,first_and_second=s,
            first_and_third=0,second_and_third=0,all_three=0,second_and_eq=s*e).items():
        counts[name]+=n*value
# Check the released cross-format flags against the keyed rows wherever visible.
for s in (0,1):
    for e in (0,1):
        candidates=[x for x in samples.values() if x["second0"]==str(s) and x["eq0_witness"]==str(e)]
        for t in {j[0] for j in cells}:
            assert sum(x["tools"]==str(t) for x in candidates)<=cells[t,s,e]
        assert len(candidates)<=sum(v for (t,u,w),v in cells.items() if (u,w)==(s,e))
linked={}
for field,metric in [("second0","second"),("eq0_witness","eq_witness")]:
    # Whenever a suppressed question in a multi-item family has a published
    # family total, use it once. Singletons with unknown labels stay pooled.
    known=hits_known=unknown=0
    for g,f in families.items():
        values=[x[field] for x in samples.values() if x["family"]==g]
        if W not in values:
            total=sum(map(int,values))
            assert total==int(f[metric])
        elif f[metric]!=W:
            total=int(f[metric])
        else:
            assert size[g]==1
            unknown+=1
            continue
        known+=total
        hits_known+=int(total>0)
    residual=counts[metric]-known
    assert 0<=residual<=unknown
    linked[metric]=dict(known_hits=known,unlinked_questions=unknown,pooled_hits=residual,families=hits_known+residual)
assert counts["remaining"]==counts["eq_witness"] and sum(by_family["format_remaining"].values())==0
for name,parts in by_family.items():
    counts[name]=sum(parts.values())
for name in ("eq_available","eq_early","eq_canonical_alt_early"):
    counts[name]=sum(int(x[name]) for x in samples.values())
diagnostic=extra("diagnostic_pairs","metric second eq hit")
for metric in {x["metric"] for x in diagnostic}:
    rows=[x for x in diagnostic if x["metric"]==metric]
    for s in range(2):
        for e in range(2):
            assert freq(y for y in rows if (int(y["second"]),int(y["eq"]))==(s,e))==sum(
                n for (t,u,v),n in cells.items() if (u,v)==(s,e))
    counts[metric]=sum(int(x["n"])*int(x["hit"]) for x in rows)

# Compare each independent count to family totals and original scientific tables.
hist=extra("family_hist","metric size hits")
summary=index("summary","metric")
assert len(summary)==checks["summary_metrics"]
assert set(counts)==set(families[giant])-{"family","N"}=={r["metric"] for r in hist}
assert set(counts)-set(summary)=={k for k in counts if k.startswith("diagnostic_")}
diff={}; rebuilt={}
def compare(row,values):
    errors={}
    for col,v in values.items():
        if v=="NA":
            assert row[col]=="NA"
            errors[col]="NA"
        elif type(v) is int:
            errors[col]=v-int(row[col])
            assert errors[col]==0,(row,col)
        else:
            errors[col]=v-float(row[col])
            assert abs(errors[col])<=tol,(row,col)
    return errors

for metric,n in counts.items():
    pairs=Counter({(int(y["size"]),int(y["hits"])):int(y["n"]) for y in hist if y["metric"]==metric})
    assert all(0<=h<=s and v>0 for (s,h),v in pairs.items())
    assert Counter(size.values())=={s:sum(v for (r,h),v in pairs.items() if s==r) for s in size.values()}
    visible=Counter((size[g],int(x[metric])) for g,x in families.items() if x[metric]!=W)
    assert not visible-pairs
    assert all(s==1 for s,h in pairs-visible)
    if metric in by_family:
        assert all(by_family[metric][g]==int(x[metric]) for g,x in families.items())
    source={"eq_child_shared":"child_shared","diagnostic_alphanumeric":"alphanumeric"}.get(metric,metric)
    if source in next(iter(samples.values())):
        for g,y in families.items():
            vals=[x[source] for x in samples.values() if x["family"]==g]
            low=sum(int(v) for v in vals if v!=W)
            if y[metric]!=W:
                assert low<=int(y[metric])<=low+vals.count(W)
    hits=[h for (s,h),v in pairs.items() for _ in range(v)]
    assert n==sum(hits)
    G=sum(h>0 for h in hits)
    if metric in linked:
        assert G==linked[metric]["families"]
    big=int(families[giant][metric])
    rebuilt[metric]=dict(n=n,N=N,rate=n/N,families=G,K=K,family_coverage=G/K,
        max_family_hits=max(hits),max_share=max(hits)/n if n else "NA",
        hit_HHI=sum(h*h for h in hits)/n**2 if n else "NA",outside_largest=n-big,
        families_outside_largest=G-int(big>0))
    if metric in summary:
        diff[metric]=compare(summary[metric],rebuilt[metric])


cost=read("cost","layout metric")
dist=extra("cost_distribution","metric scope compact space union eq0 eq1")
strata=extra("strata","tools second eq layout")
assert len(strata)==len(cells)*len(layouts)
assert len(cost)==len(layouts)*len(measures)
pooled=extra("pooled_cost","pool layout")
grouped=defaultdict(list)
for k,x in samples.items():
    grouped[x["pool"]].append(k)
assert len(pooled)==len(grouped)*len(layouts)
for x in pooled:
    members=grouped[x["pool"]]
    l=x["layout"]
    assert len(members)==int(x["n"])>=2
    for m in measures:
        values={diagnostics[k,l][m] for k in members}
        assert len(values)==1
        value=values.pop()
        if value!=W:
            assert int(value)*len(members)==int(x[m])
for x in strata:
    assert int(x["n"])==cells[int(x["tools"]),int(x["second"]),int(x["eq"])]
cdiff={}; totals={}
for x in cost:
    l=x["layout"]; m=x["metric"]
    assert m in measures and l in layouts
    hist=Counter()
    for y in dist:
        if y["metric"]==m and y["scope"] in (l,"paired"):
            assert int(y["n"])>=1
            hist[int(y[l])]+=int(y["n"])
    visible=Counter(int(y[m]) for y in diagnostics.values() if y["layout"]==l and y[m]!=W)
    assert not visible-hist and sum(hist.values())==N
    total=sum(v*n for v,n in hist.items())
    assert total==sum(int(y[m]) for y in strata if y["layout"]==l)
    assert total==sum(int(y[m]) for y in pooled if y["layout"]==l)
    totals[l,m]=total
    cdiff[l+"."+m]=compare(x,dict(low=min(hist),high=max(hist),total=total,mean=total/N))
depths=extra("depths","layout role step")
pos=extra("positions","layout index")
shifts=extra("identity_change","layout base_step augmented_step")
def steps(l,role):
    return Counter({int(y["step"]):int(y["n"]) for y in depths if y["layout"]==l and y["role"]==role})
for l in layouts:
    assert freq(y for y in depths if y["layout"]==l)==totals[l,"paths"]
    assert totals[l,"nodes"]==totals[l,"shared_edges"]+N+totals[l,"paths"]
assert steps("union","canonical")==steps("compact","canonical")+steps("space","canonical")
for l,q in zip(layouts[:2],layouts[3:]):
    for cond,col in ((l,"base_step"),(q,"augmented_step")):
        check=Counter()
        for row in shifts:
            if row["layout"]==l:
                check[int(row[col])]+=int(row["n"])
        assert check==steps(cond,"canonical")
    assert freq(y for y in pos if y["layout"]==q)==totals[q,"paths"]-totals[l,"paths"]
    assert totals[l,"paths"]==sum(t*v for (t,s,e),v in cells.items())
for tag in ("q3","q25"):
    assert enc[tag]["canonical"]==totals["union","paths"]==checks["encoding"][tag]["surfaces"]
    assert enc[tag]["alternates"]==freq(pos)==checks["encoding"][tag]["alternative_paths"]
    assert enc[tag]["positions"]==checks["encoding"][tag]["positions"]
for name,col in [("leaves","paths"),("sentinel_nodes","nodes")]:
    assert checks[name]==sum(totals[l,col] for l in layouts)
local=extra("local_branch","layout left_multi right_multi common_other")
witness=extra("witness","layout metric value")
for l in layouts[3:]:
    want=counts[l+"_witness"]
    assert freq(y for y in local if y["layout"]==l)==want
    for col in ("left","right","overlap","fork","reach","has_canonical"):
        part=[y for y in witness if y["layout"]==l and y["metric"]==col]
        assert freq(part)==want
        field="w"+l[-1]+"_"+col
        shown=Counter(x[field] for x in samples.values() if x[field] not in (W,"NA"))
        assert not shown-Counter({y["value"]:int(y["n"]) for y in part})
        if col in ("left","right","overlap"):
            field="common_other" if col=="overlap" else col+"_multi"
            assert freq(y for y in part if int(y["value"])>1)==freq(
                y for y in local if y["layout"]==l and y[field]=="1")
mixture=extra("mixture","error")
assert freq(mixture)==N and max(float(y["error"]) for y in mixture)==checks["mixture_max_error"]<=1e-10
assert checks["pure_post_negative"] and checks["math"]["post_difference"]==0
for trial in checks["math"].values():
    if not isinstance(trial,dict):
        continue
    mass=defaultdict(float)
    for path,action,p in trial["leaves"]:
        mass[action]+=p
    for key,val in mass.items():
        assert abs(val/sum(mass.values())-trial["dist"][key])<=1e-10
        assert abs(trial["recursive"][key]-trial["dist"][key])<=1e-10
result=dict(N=N,K=K,layouts=len(diagnostics),views=enc["views"],failures=N-sum(int(x["included"]) for x in samples.values()),
    min_joint_group=min(classes.values()),visible={col:sum(x[col]!=W for x in samples.values()) for col in next(iter(samples.values()))},
    linked=linked,point_estimates=rebuilt,delta_vs_summary=diff,delta_vs_cost=cdiff,absolute_tolerance=tol,
    not_recalculated=["bootstrap percentiles","source grouping and byte-level equivalence","original token subtrees","model behavior"])
if (report/"FILES.csv").exists():
    validate_files()
    assert obj("supplement/audit")==result
print(json.dumps(result,indent=2,sort_keys=True))

