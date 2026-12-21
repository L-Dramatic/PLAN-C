"""PLAN-C: main desktop turns and public Markdown, with no command interpretation."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import hashlib
import hmac
import json
import re
import sqlite3
import unicodedata

TZ = timezone(timedelta(hours=8))
INDEX = "对话记录/INDEX.md"
FILE = r"\d{4}-\d\d-\d\d/\d{6}-[a-f0-9]{14}\.md"
REPO = "https://github.com/L-Dramatic/PLAN-C"
DOC = "https://developers.openai.com/codex/hooks"
MARK = "<!-- plan-c-turns -->\n"


class Block(Exception):
    pass


def check(ok, code):
    if not ok:
        raise Block(code)


def bj(iso):
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(TZ)


def now():
    return datetime.now(TZ).isoformat(timespec="seconds")


def real(path):
    return Path(str(path).removeprefix("\\\\?\\")).resolve(strict=True)


def uid(cfg, sid, tid):
    return hmac.new(bytes.fromhex(cfg["secret"]), f"{sid}/{tid}".encode(), hashlib.sha256).hexdigest()


def sessions(cfg):
    """No text, titles or previews in this query. Only bound root and desktop user threads."""
    home = Path.home() / ".codex"
    base = real(home / "sessions")
    db = sqlite3.connect((home / "state_5.sqlite").as_uri() + "?mode=ro", uri=True)
    try:
        rows = db.execute("""SELECT id, rollout_path FROM threads
            WHERE cwd COLLATE NOCASE IN (?,?) AND originator='Codex Desktop'
            AND source='vscode' AND thread_source='user' AND agent_path IS NULL
            AND attached_thread_parent_id IS NULL AND updated_at >= ?""",
            (cfg["root"], "\\\\?\\" + cfg["root"], int(bj(cfg["since"]).timestamp())-60)).fetchall()
    finally:
        db.close()
    for sid, p in rows:
        if Path(p).is_file():
            path = real(p)
            if path.is_relative_to(base) and path.name.endswith("-" + sid + ".jsonl"):
                yield sid, path


def extract(cfg, sid, path):
    with path.open("rb") as stream:
        header = json.loads(stream.readline())
        m = header["payload"]
        if not (header["type"] == "session_meta" and m.get("id") == sid
                and m.get("originator") == "Codex Desktop" and m.get("source") == "vscode"
                and m.get("thread_source") == "user" and real(m["cwd"]) == Path(cfg["root"])):
            return
        # Never parse earlier turns in the bootstrap thread.
        if sid == cfg["initial_session"]:
            stream.seek(cfg["offset"])
        item = None
        for raw in stream:
            if not raw.endswith(b"\n"):
                break
            if b'"response_item"' in raw[:100] and b'"message"' not in raw[:160]:
                continue
            event = json.loads(raw)
            kind, ts = event["type"], event["timestamp"]
            if bj(ts) < bj(cfg["since"]):
                continue
            p = event.get("payload") or {}
            tag = p.get("type")
            if kind == "event_msg" and tag == "task_started":
                if item and item["messages"]:
                    if item["status"] == "进行中":
                        item["status"] = "结束事件缺失"
                    yield item
                item = None
                tid = p.get("turn_id")
                if tid and p.get("root_turn_id", tid) == tid:
                    item = dict(key=uid(cfg,sid,tid), checked=False, status="进行中", messages=[])
            elif item and kind == "turn_context":
                if p.get("turn_id") != tid or real(p["cwd"]) != Path(cfg["root"]):
                    item = None
                else:
                    item["checked"] = True
            elif item and kind == "response_item" and tag == "message" and item["checked"]:
                role = p.get("role")
                if role == "user":
                    label, field = "用户", "input_text"
                elif role == "assistant" and p.get("phase") in {"commentary", "final_answer"}:
                    label = "进度" if p["phase"] == "commentary" else "最终答复"
                    field = "output_text"
                else:
                    continue
                text = "\n".join(x["text"] for x in p["content"] if x.get("type")==field).strip()
                if not text or text.startswith(("<environment_context>", "<turn_aborted>", "<subagent_notification>")):
                    continue
                if role == "user" and text.startswith("# Files mentioned by the user:"):
                    check("# My request:" in text, "attachment-format")
                    text = text.split("# My request:",1)[1].strip()
                item["messages"].append((ts,label,text))
                if label == "最终答复" and item["status"] == "等待最终答复":
                    item["status"] = "完成"
                    yield item
                    item = None
            elif item and kind == "event_msg" and p.get("turn_id") == tid:
                if tag in ("turn_aborted","task_complete","task_failed"):
                    if tag=="task_complete" and not any(x[1]=="最终答复" for x in item["messages"]):
                        item["status"]="等待最终答复"
                        continue
                    item["status"]={"turn_aborted":"中断","task_failed":"失败","task_complete":"完成"}[tag]
                    yield item
                    item = None
        if item and item["messages"]:
            yield item


LOCAL_ONLY = re.compile(r"私密|保密|仅(限)?本地|只留本地|不外传|请勿公开|(?:禁止|不要|不得|不允许|不能|请勿|不)(?:上传|公开|归档|同步|发布|外发)|撤回.{0,12}授权|停止同步|confidential|do not (?:upload|share|archive|publish)|\[private\]",re.I)
SUSPECT = re.compile(r"[\x00-\x08\x0b-\x1f\u200b-\u200f\u202a-\u202e\ufeff]|<[^>]+>|\x60{3}|-----BEGIN|"
                     r"内部资料|未公开|未发表|初稿|草稿|受限样本|原始数据如下|学生姓名|身份证|住址|学号|病历|银行卡|微信|电话|手机号|联系人|真实姓名|我叫|我的名字|"
                     r"(?:sk-|gh[pousr]_|github_pat_|AKIA|xox[baps]-)[a-z0-9_-]+|[a-z0-9_/+=-]{26,}|"
                     r"\d{8,}|(?:\+?\d[ .-]*){11,}|@|(?:https?|file|ftp)://|(?:[a-z]:[\\/]|\\\\|~[/\\]|/(?:home|users|root|var|tmp|opt|mnt|etc)/)|"
                     r"(?:token|api[_ -]?key|secret|password|authorization|bearer|口令|密码|令牌|密钥|账号|用户名|凭据)\s*[=：:为是 ]+\s*\S+", re.I)
OTHER = re.compile(r"(?<![a-z])plan[-_ ]?(?!c(?![a-z]))[a-z](?![a-z])",re.I)
CREDENTIAL = re.compile(r"(?i)(?:密钥|口令|密码|账号|用户名|凭据|令牌|api[_ -]?key|token|password|secret|authorization|bearer)\s*[=:：为是 ]+\s*[^\n，。；]+|(?:sk-|gh[pousr]_|github_pat_|AKIA|xox[baps]-)[a-z0-9_-]+|[\w.+-]+@[\w.-]+|@[a-z0-9_.-]+|(?:\+?\d[ .-]*){11,}|(?:\d{1,3}\.){3}\d{1,3}")
MACHINE = re.compile(r"(?i)(?:[a-z]:[\\/]|\\\\|~[/\\]|/(?:home|users|root|var|tmp|opt|mnt|etc)/)[^\n，。、；\x60\])）]*")
LINK = re.compile(r"(?i)(?:https?|file|ftp)://[^\s，。；、）)\]>]+")


def audit(text, cfg):
    text = text.replace(REPO, "").replace(DOC, "")
    check(not any(p.search(text) for p in (LOCAL_ONLY,SUSPECT,OTHER,CREDENTIAL,MACHINE)), "review")
    check(not any(s and s.casefold() in text.casefold() for s in cfg["deny"]), "identifier")


def public(msg, cfg):
    s = unicodedata.normalize("NFC",msg)
    check(not LOCAL_ONLY.search(s),"private")
    check(not re.search(r"-----BEGIN|[Ａ-Ｚａ-ｚ０-９]|<system|<developer|\x60{3}",s,re.I),"review")
    s = s.replace("\\\n","\n").replace("\\:",":").replace("&#x20;"," ")
    s = s.replace("plan-c_CODEX_NEXT_000_repository_setup.md","reports/000/TASK.md")
    s = LINK.sub(lambda m: m[0] if m[0] in (REPO,DOC) else "〔链接略〕",s)
    s = s.replace(REPO,"〔项目公开地址〕")
    s = MACHINE.sub("〔本机路径略〕",s)
    s = re.sub(r"(?i)\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b","〔标识略〕",s)
    s = OTHER.sub("〔参考项目〕",s)
    s = re.sub(r"(?<![a-z0-9])[a-f0-9]{40,64}(?![a-z0-9])","〔提交或摘要略〕",s,flags=re.I)
    s = s.replace("1506269539","〔项目仓库编号〕")
    s = CREDENTIAL.sub("〔敏感字段略〕",s)
    for name in cfg["deny"]:
        if name:
            s = re.sub(re.escape(name),"〔标识略〕",s,flags=re.I)
    s = s.replace("〔项目公开地址〕",REPO)
    check(len(s)<=10000,"review")
    audit(s,cfg)
    return s


def render(item,cfg):
    msgs = item["messages"]
    check(msgs and msgs[0][1]=="用户","missing-user")
    check(item["status"] in ("完成","中断","失败","结束事件缺失"),"unfinished")
    check(not any(LOCAL_ONLY.search(x[2]) for x in msgs),"private")
    key = item["key"]
    first = bj(msgs[0][0])
    name = f"{first:%Y-%m-%d/%H%M%S}-{key[:14]}.md"
    label = "plan-c-000 · 工程初始化" if key==cfg["first"] else "plan-c · 项目交流"
    if key!=cfg["first"]:
        number = re.search(r"(?:第\s*|plan-c-)(\d{3})(?:\s*轮|\b)",msgs[0][2],re.I)
        if number:
            label += " · 提及 " + number[1]
    lines = [f"# {label}", "", f"{first:%Y-%m-%d %H:%M:%S} 北京时间 · {item['status']}", "",
             "下文按时间保留决定与修正。仅作交流记录，执行以正式授权和任务书为准。",
             "仅含可获取的可见正文。附件、工具日志、身份和敏感字段省略。"]
    if item["status"]!="完成":
        lines.append("仅保留已落盘的片段，后续内容可能缺失。")
    if key==cfg["first"]:
        lines.append("本回合开始后接入监听，已从核实的主线程补录前段。")
    for ts,role,msg in msgs:
        body = public(msg,cfg)
        lines += ["",f"## {bj(ts):%Y-%m-%d %H:%M:%S} · {role}",""]
        lines.extend("> "+x for x in body.splitlines())
    content = "\n".join(lines)+"\n"
    audit(content,cfg)
    return name,content.encode()


def entry(name,status):
    check(re.fullmatch(FILE,name) and status in {"完成","中断","失败","结束事件缺失"},"entry")
    return f"- [{name[:-3]}]({name}) · {status}\n"


def validate_index(raw, header_hash):
    head,sep,tail = raw.decode().partition(MARK)
    check(sep and hashlib.sha256(head.encode()).hexdigest()==header_hash,"index-header")
    rows = tail.splitlines(True)
    check(rows==sorted(set(rows)),"index-order")
    for row in rows:
        match = re.fullmatch(r"- \[(.+)\]\((.+)\) · (.+)\n",row)
        check(match and entry(match[2],match[3])==row,"index-row")
    return head+sep,rows
