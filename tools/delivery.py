"""Isolated PLAN-C delivery. No checkout of remote content or push from user index."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import urllib.error
import urllib.request
import json
import http.client
from visible import REPO, INDEX, audit, check, real, validate_index, entry, Block

URL = REPO + ".git"
REF = "refs/heads/main"
RID = 1506269539
OWNER = 184349303
ACCOUNT = "L-Dramatic"
EMAIL = "184349303+L-Dramatic@users.noreply.github.com"


class Transient(Exception):
    pass


def git(folder,*args,stdin=None,local=False,allow=(0,)):
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith(("GIT_","CODEX_"))}
    env.update(GIT_TERMINAL_PROMPT="0",GCM_INTERACTIVE="never",
               GIT_AUTHOR_NAME=ACCOUNT,GIT_AUTHOR_EMAIL=EMAIL,
               GIT_COMMITTER_NAME=ACCOUNT,GIT_COMMITTER_EMAIL=EMAIL)
    if not local:
        env.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL=os.devnull)
    try:
        r=subprocess.run(["git","-c","http.followRedirects=false","-c","core.hooksPath="+os.devnull,
                          "-c","credential.helper=","-c","credential.helper=manager",*args],
                         cwd=folder,env=env,input=stdin,capture_output=True,timeout=75,
                         creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    except subprocess.TimeoutExpired:
        raise Transient("timeout") from None
    if r.returncode not in allow:
        if any(x in r.stderr.lower() for x in (b"rejected",b"authentication",b"permission denied",b"protected branch",b"non-fast-forward",b"403")):
            raise Block("auth-or-conflict")
        raise Transient("git-"+args[0])
    return r.stdout


def local_check(cfg):
    root=real(cfg["root"])
    check(str(root)==cfg["root"] and (root/".git").is_dir(),"root")
    def read(*args):
        return git(root,*args,local=True).decode().strip()
    check(real(read("rev-parse","--show-toplevel"))==root and read("symbolic-ref","HEAD")==REF,"branch")
    check(read("remote")=="origin" and read("remote","get-url","--all","origin")==URL
          and read("remote","get-url","--push","--all","origin")==URL,"remote")
    check(read("config","--get","user.email")==EMAIL and read("config","--get","user.name")==ACCOUNT,"identity")
    check(not git(root,"config","--name-only","--get-regexp",
                  r"^(url\.|remote\.origin\.(mirror|push|pushurl)$)",local=True,allow=(0,1)),"rewrite")
    check(cfg["repository"]==RID and cfg["ref"]==REF and cfg["url"]==URL,"binding")
    return root


class StrictRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        raise Block("redirect")


def github(root):
    raw=git(root,"credential","fill",stdin=f"url={URL}\n\n".encode())
    token=dict(x.split(b"=",1) for x in raw.splitlines() if b"=" in x).get(b"password")
    check(token,"login")
    def api(path):
        req=urllib.request.Request("https://api.github.com/"+path,
             headers={"Authorization":"Bearer "+token.decode(),"User-Agent":"plan-c-archive","Cache-Control":"no-cache"})
        try:
            with urllib.request.build_opener(StrictRedirect).open(req,timeout=20) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (401,403,404):
                raise Block("login-or-repository") from None
            raise Transient("api") from None
        except (OSError,http.client.HTTPException):
            raise Transient("network") from None
    repo=api("repos/L-Dramatic/PLAN-C")
    check(repo["id"]==RID and repo["owner"]["id"]==OWNER and repo["full_name"]=="L-Dramatic/PLAN-C"
          and repo["visibility"]=="public" and repo["default_branch"]=="main" and repo["permissions"]["push"]
          and not repo["archived"] and api("user")["id"]==OWNER,"github-identity")


def content(folder,revision,path):
    return git(folder,"cat-file","blob",revision+":"+path)


def head(folder,url):
    rows=git(folder,"ls-remote","--refs",url,REF).decode().splitlines()
    check(len(rows)==1 and rows[0].endswith("\t"+REF),"main-missing")
    return rows[0].split()[0]


def deliver(cfg,base_dir,name,body,status,guard):
    guard()
    url=cfg["url"]
    row=entry(name,status)
    path="对话记录/"+name
    audit(body.decode(),cfg)
    with tempfile.TemporaryDirectory(dir=base_dir) as temp:
        repo=Path(temp)
        git(repo,"init","--bare","-b","main","-q")
        def fetch():
            git(repo,"fetch","--no-tags",url,REF)
            sha=git(repo,"rev-parse","FETCH_HEAD").decode().strip()
            check(sha==head(repo,url),"main-moved")
            # merge-base must be the verified initialization commit.
            check(git(repo,"merge-base",cfg["base"],sha,allow=(0,1)).decode().strip()==cfg["base"],"unrelated")
            return sha
        parent=fetch()
        original=content(repo,parent,INDEX)
        prefix,rows=validate_index(original,cfg["header"])
        if git(repo,"ls-tree",parent,"--",path):
            check(content(repo,parent,path)==body and row in rows,"collision")
            return git(repo,"log","-1","--format=%H",parent,"--",path).decode().strip()
        check(not any(name in line for line in rows),"duplicate-index")
        updated=(prefix+"".join(sorted(rows+[row]))).encode()
        git(repo,"read-tree",parent)
        for fn,data in [(INDEX,updated),(path,body)]:
            blob=git(repo,"hash-object","-w","--stdin",stdin=data).decode().strip()
            git(repo,"update-index","--add","--cacheinfo","100644",blob,fn)
        tree=git(repo,"write-tree").decode().strip()
        diff=git(repo,"diff-tree","-r","-z","--name-only",parent,tree).decode().strip("\0").split("\0")
        check(sorted(diff)==sorted([INDEX,path]),"unexpected-files")
        actual=content(repo,tree,path)
        check(actual==body and content(repo,tree,INDEX)==updated,"bytes")
        audit(actual.decode(),cfg)
        validate_index(updated,cfg["header"])
        commit=git(repo,"commit-tree",tree,"-p",parent,"-m","记录项目交流 "+name[:-3]).decode().strip()
        check(git(repo,"rev-list",commit,"^"+parent).decode().splitlines()==[commit],"history")
        guard()
        check(head(repo,url)==parent,"main-moved")
        check(not (base_dir/"PAUSE").exists(),"paused")
        git(repo,"push",url,commit+":"+REF)
        current=fetch()
        check(git(repo,"merge-base",commit,current).decode().strip()==commit,"unreachable")
        check(content(repo,current,path)==body and content(repo,commit,INDEX)==updated,"verify")
        check(row in validate_index(content(repo,current,INDEX),cfg["header"])[1],"index-verify")
        return commit
