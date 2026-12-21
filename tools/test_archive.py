"""Offline tests. Only local temporary repositories and generated fixtures."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import archive as a
import delivery as d
import visible as v

ROOT=Path(__file__).resolve().parents[1]
TIME="2026-03-01T16:01:02Z"


class Sandbox(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp=Path(tmp.name).resolve()
        self.src=self.tmp/"work"
        self.src.mkdir()
        self.remote=self.tmp/"only-local"
        self.log=self.tmp/"sample"
        idx=(ROOT/v.INDEX).read_bytes()
        self.cfg=dict(root=str(self.src),initial_session="mock",offset=0,secret="11"*32,
                      first="",since=TIME,deny=["account-example"],url=str(self.remote),
                      header=a.sha(idx.decode().split(v.MARK)[0].encode()))
        self.meta=dict(id="mock",cwd=str(self.src),originator="Codex Desktop",source="vscode",thread_source="user")
        self.events=[
            ("event_msg",dict(type="task_started",turn_id="t",root_turn_id="t")),
            ("turn_context",dict(cwd=str(self.src),turn_id="t")),
            ("response_item",dict(type="message",role="user",content=[dict(type="input_text",text="请核对进度。")])),
            ("response_item",dict(type="message",role="developer",content=[dict(type="input_text",text="skip-me")])),
            ("response_item",dict(type="function_call_output",output="ignore-log")),
            ("response_item",dict(type="message",role="assistant",phase="commentary",content=[dict(type="output_text",text="正在检查。")])),
            ("response_item",dict(type="message",role="assistant",phase="final_answer",content=[dict(type="output_text",text="已核对。")])),
            ("event_msg",dict(type="task_complete",turn_id="t"))]
        self.queue={}

    def items(self):
        def line(kind,payload):
            return (json.dumps(dict(type=kind,timestamp=TIME,payload=payload))+"\n").encode()
        header=line("session_meta",self.meta)+b"old-material-excluded\n"
        self.cfg["offset"]=len(header)
        self.log.write_bytes(header+b"".join(line(*e) for e in self.events))
        return list(v.extract(self.cfg,"mock",self.log))

    def repo(self):
        self.remote.mkdir()
        d.git(self.remote,"init","--bare","-b","main")
        d.git(self.src,"init","-b","main")
        index=self.src/v.INDEX
        index.parent.mkdir()
        index.write_bytes((ROOT/v.INDEX).read_bytes())
        d.git(self.src,"add",v.INDEX)
        d.git(self.src,"commit","-m","fixture")
        d.git(self.src,"push",str(self.remote),"main")
        self.cfg["base"]=d.head(self.src,str(self.remote))

    def sync(self,fn=lambda:None):
        item=self.items()[0]
        a.process(item,self.cfg,self.tmp,self.queue,fn)
        return self.queue[item["key"]]

    def test_normal_and_cutoff(self):
        name,data=v.render(self.items()[0],self.cfg)
        self.assertTrue(name.startswith("2026-03-02/000102-"))
        for value in ("请核对进度","正在检查","已核对"):
            self.assertIn(value,data.decode())
        for value in ("skip-me","ignore-log","old-material","mock"):
            self.assertNotIn(value,data.decode())

    def test_same_second(self):
        item=self.items()[0]
        other=dict(item,key=v.uid(self.cfg,"mock","second"))
        self.assertNotEqual(v.render(item,self.cfg)[0],v.render(other,self.cfg)[0])

    def test_nonproject(self):
        self.meta["cwd"]=str(self.tmp)
        self.assertFalse(self.items())
        self.meta.update(cwd=str(self.src),thread_source="subagent")
        self.assertFalse(self.items())
        self.meta.update(thread_source="user",originator="another client")
        self.assertFalse(self.items())
        self.meta.update(originator="Codex Desktop")
        self.events[0][1]["root_turn_id"]="parent"
        self.assertFalse(self.items())

    def test_abort_and_failure(self):
        self.events.pop(-2)
        for kind,label in [("turn_aborted","中断"),("task_failed","失败")]:
            self.events[-1][1]["type"]=kind
            _,body=v.render(self.items()[0],self.cfg)
            self.assertIn(label,body.decode())
            self.assertIn("正在检查",body.decode())

    def test_wait_for_final(self):
        final=self.events.pop(-2)
        self.assertEqual(self.sync()["state"],"pending")
        self.events.append(final)
        self.assertEqual(self.items()[0]["status"],"完成")

    def test_progress_only(self):
        self.events=self.events[:-2]
        self.assertEqual(self.sync()["state"],"pending")

    def test_scrub(self):
        for value in (r"C:\Users\example\file","/home/example/document","ghp_"+"X"*30,
                      "example@example.invalid","密码=fiction","account-example","13800000000"):
            self.assertNotIn(value,v.public(value,self.cfg))
        with self.assertRaises(v.Block):
            v.audit("example@example.invalid",self.cfg)
        with self.assertRaises(v.Block):
            v.public("我的草稿如下",self.cfg)

    def test_private(self):
        self.events[2][1]["content"][0]["text"]="私密，不要上传此句"
        self.assertEqual(self.sync()["state"],"private")
        self.assertNotIn("此句",(self.tmp/"queue.json").read_text(encoding="utf8"))

    def test_duplicate_and_index_isolation(self):
        self.repo()
        (self.src/"user").write_bytes(b"unpublished")
        d.git(self.src,"add","user")
        before=d.git(self.src,"write-tree")
        rec=self.sync()
        self.assertEqual(rec["state"],"verified",rec)
        self.queue={}
        self.assertEqual(self.sync()["commit"],rec["commit"])
        self.assertEqual(before,d.git(self.src,"write-tree"))
        self.assertFalse(d.git(self.remote,"ls-tree","main","--","user"))
        self.assertEqual(d.git(self.remote,"rev-list","--count","main").strip(),b"2")

    def test_network_recovery(self):
        self.repo()
        self.cfg["url"]=str(self.tmp/"offline")
        rec=self.sync()
        self.assertEqual(rec["state"],"retry")
        self.cfg["url"]=str(self.remote)
        rec["next"]=0
        self.assertEqual(self.sync()["state"],"verified")

    def test_changed_target(self):
        self.repo()
        checks=[]
        def guard():
            checks.append(True)
            v.check(len(checks)==1,"target-changed")
        self.assertEqual(self.sync(guard)["reason"],"target-changed")
        self.assertEqual(d.head(self.src,str(self.remote)),self.cfg["base"])

    def test_pause(self):
        self.repo()
        (self.tmp/"PAUSE").touch()
        self.assertEqual(self.sync()["reason"],"paused")
        self.assertEqual(d.head(self.src,str(self.remote)),self.cfg["base"])

    def test_ignore(self):
        d.git(self.src,"init","-b","main")
        (self.src/".gitignore").write_bytes((ROOT/".gitignore").read_bytes())
        for name in ["raw/a.jsonl","runs/a","private/file","weights/a.pt","queue/state","logs/a",".codex/hooks.json",".env"]:
            self.assertTrue(d.git(self.src,"check-ignore",name))
        for name in (v.INDEX,"对话记录/"+v.render(self.items()[0],self.cfg)[0],"reports/000/checks.json"):
            self.assertFalse(d.git(self.src,"check-ignore",name,allow=(1,)))


if __name__=="__main__":
    unittest.main()
