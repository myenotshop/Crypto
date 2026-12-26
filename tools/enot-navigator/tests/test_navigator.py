"""Deterministic integration tests. All transports are local or stubbed."""
from live import model, sync, launch
import json
import http.client
from pathlib import Path
import concurrent.futures
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from subprocess import CompletedProcess

SHA="a"*40
queue="""## Пульт Штаба
**Ближайший общий результат** — новое наблюдение.
### Выбор блока
| Код и условия | Результат | Состояние | Кто или условие | Зависит от |
|---|---|---|---|---|
| [AI01](x) | A | свободно | — | K01 |
| [K01](x) | B | принято | проверка | — |
| [UI01](x) | U | на проверке | COM-003 | — |
### Передача блока
## Продолжение работы
**26.12 · UI01** · Людочка · [Итог №10](обсуждения/обмен/Q-итог.md). Сделано.
"""
strategy="## Направления развития\n"+"".join(
    f"### {n}. {c[:-2]}\n\nШаг\n#### {c}\n\n**Карточка.** Действие\n\n**Проверка.** Критерий [Основание](../правила.md)\n"
    for n,c in enumerate(("AI01","K01","UI01"),1))
course="""**Действующее покрытие R38.** 2 строки навыков, 10/20 письменных уроков, 1/2 размещений, 50/60 сегментов.
| HM-X01 | a | не подтверждено |
| HM-A02 | b | не подтверждено |"""
docs={model.TASKS:queue,model.STRATEGY:strategy,model.COURSE:course}
def pr(n,role,code="Q"):
    return dict(title="ENOT-SKR5-"+role+" "+code,draft=False,number=n,state="open",user={"login":"myenotshop"},
                created_at="2026-12-26T16:10:00Z",body="Тест",base={"ref":"main"},
                head={"repo":{"full_name":model.REPO},"ref":"enot-ask-"+code if role=="ASK" else "claude/q"})
class TestModel(unittest.TestCase):
    def test_route(self):
        v=model.main_view(docs,SHA)
        self.assertEqual([row[0] for row in v["cards"] if row[-1]],["AI01"])
        self.assertEqual(v["log"][0]["by"],"Людочка")
        self.assertEqual(v["log"][0]["id"],"Q")
        self.assertEqual(v["cards"][2][2],"на проверке")
    def test_dependencies(self):
        for q in (queue.replace("принято","ведут"),queue.replace("свободно | —","свободно | Чат")):
            self.assertFalse(model.main_view({**docs,model.TASKS:q},SHA)["cards"][0][-1])
    def test_truncated_or_duplicate(self):
        for q in (queue.split("### Передача")[0],queue.replace("UI01","AI01"),queue.replace("A | свободно","A")):
            with self.assertRaises(ValueError):model.main_view({**docs,model.TASKS:q},SHA)
    def test_course(self):
        self.assertEqual([x[1] for x in model.learning(course)["stats"]],[10,1,50,0])
        self.assertEqual(model.learning(course.replace("не подтверждено","подтверждено независимо"))["stats"][-1][1],2)
        self.assertEqual(len(model.learning(course.replace("не подтверждено","неизвестно"))["stats"]),3)
        self.assertFalse(model.learning("Устаревшее покрытие R37")["stats"])
    def test_unsafe_links(self):
        for x in ("https://other.com","javascript:alert(1)","../../../path","//other.com",model.WEB+"../../foo"):
            self.assertFalse(model.local_url(x,SHA))
    def test_roles(self):
        data=[pr(3,"ASK","R"),pr(2,"ACK"),pr(1,"ASK")]
        self.assertEqual([x["status"] for x in model.resolve(model.pairs(data),{},SHA)],["asked","answered"])
        for state in ("blocked","closed"):
            result=model.resolve(model.pairs(data),{model.outcome_path("Q"):"# Q · "+state},SHA)
            self.assertEqual(result[1]["status"],state)
            self.assertIn(SHA,result[1]["url"])
        result=model.resolve(model.pairs(data),{model.outcome_path("Q"):"# OTHER · closed"},SHA)
        self.assertEqual(result[1]["status"],"unknown")
    def test_reject_forged(self):
        for key,val in (("draft",True),("title","ENOT-SKR5-ASK ../BAD"),("base",{"ref":"dev"}),("user",{"login":"random"})):
            item=pr(2,"ASK");item[key]=val
            self.assertEqual(model.pairs([item]),[])
        dup=[pr(1,"ASK"),pr(2,"ACK"),pr(3,"ACK")]
        self.assertEqual(model.resolve(model.pairs(dup),{},SHA)[0]["status"],"ambiguous")

class TestMonitor(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.folder=Path(td.name)
        self.m=sync.Monitor(self.folder)
        self.v=dict(model.main_view(docs,SHA),mode="gh",exchanges=[])
    def test_restore(self):
        self.m.get_live=lambda:self.v
        saved=self.m.check()
        new=sync.Monitor(self.folder)
        self.assertEqual(new.snapshot()["data"],saved["data"])
        self.assertEqual(new.snapshot()["error"],"starting")
        def fail(): raise RuntimeError("access")
        new.get_live=fail
        offline=new.check()
        self.assertEqual(offline["error"],"access")
        self.assertEqual(offline["data"],saved["data"])
        new.last=0
        new.get_live=lambda:dict(self.v,sha="b"*40)
        self.assertEqual(new.check()["data"]["view"]["sha"],"b"*40)
    def test_no_overlapping_refresh(self):
        calls=[]
        def fetch():
            calls.append(1)
            time.sleep(.03)
            return self.v
        self.m.get_live=fetch
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as e:
            list(e.map(self.m.check,[True]*5))
        self.assertEqual(len(calls),1)
    def test_api(self):
        requests=[]
        def fake(cmd,**opts):
            path=cmd[-1]
            requests.append(path)
            self.assertIn("GET",cmd)
            if "git/ref" in path:result=json.dumps(dict(object=dict(type="commit",sha=SHA)))
            elif "pulls?" in path:result=json.dumps([pr(1,"ASK"),pr(2,"ACK")])
            else:
                from urllib.parse import unquote
                self.assertTrue(path.endswith("?ref="+SHA))
                path=unquote(path.split("contents/")[1].split("?")[0])
                if path not in docs:return CompletedProcess(cmd,1,b"",b"gh: Not Found (HTTP 404)")
                result=docs[path]
            return CompletedProcess(cmd,0,result.encode(),b"")
        with patch("live.sync.shutil.which",return_value="gh"),patch("live.sync.subprocess.run",side_effect=fake):
            obj=sync.GhSource(self.folder)
            first=self.m._fetch(obj)
            self.assertEqual(first["exchanges"][0]["status"],"answered")
            n=len(requests)
            self.assertEqual(first,self.m._fetch(obj))
            self.assertEqual(len(requests)-n,2)
    def test_rates(self):
        def err(): raise RuntimeError("limit")
        self.m.get_live=err
        for seconds in (60,120,240,300):
            self.m.last=0
            self.assertEqual(self.m.check()["delay"],seconds)
    def test_loopback(self):
        with launch.LocalPage(self.folder) as server:
            server.monitor.get_live=lambda:self.v
            t=threading.Thread(target=server.serve_forever,daemon=True)
            t.start()
            try:
                def req(path,**headers):
                    conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=3)
                    conn.request("GET",path,headers=headers);resp=conn.getresponse()
                    val=resp.read()
                    conn.close()
                    return resp,val
                key=server.key
                self.assertEqual(req("/")[0].status,404)
                self.assertEqual(req(key+"check")[0].status,403)
                self.assertEqual(req(key,Host="example.com")[0].status,404)
                self.assertEqual(req(key,Origin="https://example.com")[0].status,404)
                r,b=req(key)
                self.assertEqual(r.status,200)
                self.assertIn("frame-ancestors 'none'",r.getheader("Content-Security-Policy"))
                self.assertNotIn(b"%%NONCE%%",b)
                r,b=req(key+"check",**{"X-Enot-View":"1"})
                self.assertEqual(json.loads(b)["data"]["view"]["sha"],SHA)
                self.assertFalse(r.getheader("Access-Control-Allow-Origin"))
            finally:server.shutdown();t.join()
