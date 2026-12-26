"""Standalone standard-library reconstruction, with no model or project imports."""
import csv,math,hashlib,json,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"reports/002-R1"
def rows(d,n):
    with (d/(n+".csv")).open(encoding="utf8",newline="") as f:return list(csv.DictReader(f))
def audit(d=OUT):
    if not __debug__:raise RuntimeError("enable validation")
    checks=json.loads((d/"checks.json").read_bytes())
    lock=json.loads((d/"lock.json").read_bytes())
    assert checks["lock_sha256"]==hashlib.sha256((d/"lock.json").read_bytes().replace(b"\r\n",b"\n")).hexdigest()
    assert lock["protocol"]=="55074c9a386e694bee226f3452f7380ad6e5da500f6220f3a73db1995cf2e6a8"
    assert lock["base"]=="c6375686b0bcdcc47f220c1ba7c644d1703a9bbc"
    if d==OUT and (d/"FILES.csv").exists():
        for line in rows(d,"FILES"):
            f=ROOT/line["path"]
            assert f.resolve().is_relative_to(ROOT) and not f.is_symlink()
            assert len(f.read_bytes().replace(b"\r\n",b"\n"))==int(line["bytes"])
            assert hashlib.sha256(f.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==line["sha256"]
        assert json.loads((d/"controls.json").read_bytes())["additional"]["EOS"]
        a=json.loads((d/"structures.json").read_bytes())
        assert sum(a[k]["checked"] for k in ("space_short","compact_short","space_extended"))==106933
        assert a["context"]=={"n":161,"tokens":81615}
        ref=ROOT/"reports/002/protocol.json"
        if ref.exists():assert hashlib.sha256(ref.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==lock["protocol"]
    stages=[("space","0"),("space","8"),("space","32"),("compact","0"),("compact","8")]
    tbl={}
    for n in ("pairs","families","bounds","events","summary","statistics","scans"):
        tbl[n]=collections.defaultdict(list)
        for r in rows(d,n):
            key=(r.pop("layout"),r.pop("budget"))
            assert key in stages
            tbl[n][key].append(r)
    assert len(rows(d,"summary"))==5
    decision="unresolved"
    chosen=None
    identity=None
    incomplete=False
    bad=any(r["state"]=="failed" for r in rows(d,"pairs"))
    passed=all(checks[k] is True for k in ["controls","backend","trajectory","integrity"]) and not bad
    result=[]
    for key in stages:
        samples=tbl["pairs"][key]
        mapping={r["sample"]:r["family"] for r in samples}
        assert len(samples)==len(mapping)==161
        if identity is None:identity=mapping
        assert mapping==identity
        sizes=collections.Counter(mapping.values())
        assert len(sizes)==62 and max(sizes.values())==95
        giant=max(sizes,key=sizes.get)
        valid=collections.Counter(r["family"] for r in samples if r["state"]=="valid")
        c=collections.Counter(r["state"] for r in samples)
        assert set(c)<={"valid","failed","missing"}
        assert not incomplete or c["valid"]+c["failed"]==0
        incomplete=c["valid"]!=161
        family=tbl["families"][key]
        assert len(family)==len({r["family"] for r in family})==62
        for r in family:
            f=r["family"]
            assert f in sizes and (int(r["n"]),int(r["scored"]))==(sizes[f],valid[f])
            assert r["cohort"]==("giant" if f==giant else "rest")
        blocks=collections.defaultdict(list)
        for r in tbl["bounds"][key]:
            x,y=float(r["lo"]),float(r["hi"])
            assert 0<=x<=y<=1+1e-10
            blocks[r["block"]].append((x,y))
        assert sorted(map(len,blocks.values()))==sorted(n for f,n in valid.items() if f!=giant)
        switches={}
        for cohort,n in [("all",c["valid"]),("giant",valid[giant]),("rest",c["valid"]-valid[giant])]:
            ev=[r for r in tbl["events"][key] if r["cohort"]==cohort]
            assert sum(int(r["n"]) for r in ev)==n
            for p in ["CS","CB","SB"]:
                assert all(r[p] in ["switch","reroute","identical"] and int(r["n"])>0 for r in ev)
                if cohort=="all":switches[p]=sum(int(r["n"]) for r in ev if r[p]=="switch") if n else None
            scans=[r for r in tbl["scans"][key] if r["cohort"]==cohort]
            assert len(scans)==32 and len({(r["metric"],r["cut"]) for r in scans})==32
            for r in scans:
                assert int(r["n"])==n
                if n:assert 0<=int(r["low"])<=int(r["high"])<=n
                else:assert r["low"]==r["high"]=="NA"
                if n and cohort=="rest" and r["metric"]=="T":
                    for j,k in enumerate(["low","high"]):
                        cut=float(r["cut"])
                        assert int(r[k])==sum((v[j]>cut+1e-10 if not j else v[j]>=cut-1e-10)
                                               for t in blocks.values() for v in t)
            stats=[r for r in tbl["statistics"][key] if r["cohort"]==cohort]
            if n>=5:assert {"T_lo","T_hi","D_lo","E_lo","N_lo","M","epsilon","wall"}<={r["metric"] for r in stats}
            for r in stats:
                assert 5<=int(r["n"])<=n and math.isfinite(float(r["total"]))
                q=[float(r["p"+p]) for p in ("0","25","50","75","90","95","100")]
                assert q==sorted(q) and all(map(math.isfinite,q))
                if cohort=="rest" and r["metric"] in ("T_lo","T_hi"):
                    assert abs(float(r["total"])-sum(v[r["metric"]=="T_hi"] for t in blocks.values() for v in t))<=1e-10
        if d==OUT:
            cost,=[r for r in rows(d,"cost") if (r["layout"],r["budget"])==key]
            assert int(cost["n"])==c["valid"]
            if c["valid"]:assert float(cost["max_error"])<=1e-4 and float(cost["mask"])>0
            if c["valid"]==161:
                groups=[r for r in rows(d,"strata") if (r["layout"],r["budget"])==key]
                for keys in [("shared","added","none"),("n2","n3","n4")]:
                    subset=[r for r in groups if r["group"] in keys]
                    assert sum(int(r["n"]) for r in subset)==161
                    for k,v in switches.items():assert sum(int(r[k]) for r in subset)==v
                if key[0]=="compact":
                    for k,v in switches.items():
                        freq=[r for r in rows(d,"formats") if r["budget"]==key[1] and r["comparison"]==k]
                        assert sum(int(r["n"]) for r in freq)==161
                        assert sum(int(r["n"]) for r in freq if r["compact"]=="switch")==v
                        assert sum(int(r["n"]) for r in freq if r["space"]=="switch")==result[stages.index(("space",key[1]))]["switches"][k]
        nums=None
        verdict="unresolved"
        if not incomplete and passed:
            assert len(blocks)==61 and sum(map(len,blocks.values()))==66
            g=[math.fsum(math.fsum(v[i] for v in t)/len(t) for t in blocks.values())/61 for i in (0,1)]
            k=[sum(any(v[0]>.02+1e-10 for v in t) for t in blocks.values()),
               sum(any(v[1]>=.02-1e-10 for v in t) for t in blocks.values())]
            nums=g+k
            if g[0]>.005+1e-10 and k[0]>=5:verdict="review"
            elif g[1]<.005-1e-10 or k[1]<5:verdict="stop"
            if key[0]=="space":chosen=":".join(key);decision=verdict
        expected=tbl["summary"][key]
        assert len(expected)==1
        s=expected[0]
        assert [int(s[k]) for k in ["planned","scored","failed","missing"]]==[161,c["valid"],c["failed"],c["missing"]]
        assert s["decision"]==(verdict if key[0]=="space" else "sensitivity")
        for i,k in enumerate(["G_lo","G_hi","K_lo","K_hi"]):
            if nums is None:assert s[k]=="NA"
            else:assert abs(float(s[k])-nums[i])<=1e-10
        result.append(dict(stage=":".join(key),valid=c["valid"],failed=c["failed"],missing=c["missing"],switches=switches,G_K=nums))
    return dict(n=161,families=62,rest=66,rest_families=61,stages=result,primary=chosen,decision=decision)
if __name__=="__main__":print(json.dumps(audit(),indent=1))
