"""Verify the video lane with independent histories and mode requests."""
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
import tempfile

from live import model,sync
from test_navigator import pr, SHA, docs
from test_pairs import study

def video(n,kind,code="V01"):
    x=pr(n,kind,code)
    x["title"]=f"ENOT-VIDEO-{kind} {code}"
    x["head"]["sha"]=f"{n:040x}"
    if kind=="ASK":x["head"]["ref"]="enot-video-ask-"+code
    return x

ASK,ACK=video(314,"ASK"),video(315,"ACK")
REPORT="# V01 · сверка завершена\n\n"+' '.join(
    model.WEB+"pull/"+str(p["number"])+" "+p["head"]["sha"] for p in [ASK,ACK]
)+"\n\nДля Стаса — Все строки сохранены."
PATH=model.VIDEO+"V01-итог.md"
def getrow(text=REPORT,ps=(ASK,ACK)):
    return model.resolve(model.pairs(ps,"video"),{PATH:text},SHA,"video")[0]

class VideoTests(TestCase):
    def test_separate(self):
        mixed=[ASK,ACK,pr(4,"ASK"),study(5,"ASK")]
        self.assertEqual([model.pairs(mixed,k)[0]["id"] for k in [False,True,"video"]],["Q","HM-W064","V01"])
        self.assertEqual(getrow()["result"],"Все строки сохранены.")
        self.assertEqual(getrow()["status"],"reviewed")
        self.assertEqual(getrow("",[ASK])["status"],"asked")
        self.assertEqual(getrow("")["status"],"answered")
        self.assertEqual(getrow(REPORT.replace("сверка завершена","blocked"))["status"],"blocked")

    def test_spoof(self):
        for content in (REPORT.replace("314","3140"),REPORT.replace(ACK["head"]["sha"],"f"*40),
                        REPORT.replace("V01","V02"),REPORT.replace("завершена","не завершена")):
            self.assertEqual(getrow(content)["status"],"unknown")
        self.assertEqual(getrow(REPORT,[ASK,ACK,ACK])["status"],"ambiguous")
        impostor=deepcopy(ASK)
        impostor["head"]["ref"]="enot-hm-ask-V01"
        self.assertEqual(model.pairs([impostor,video(8,"ASK","V10")],"video"),[])
        self.assertIsNone(model.video_report("V01","# V01 · итог",SHA))

    def test_second_cycle(self):
        for code in ("V07","V08","V09"):
            records=model.pairs([video(314,"ASK",code),video(315,"ACK",code)],"video")
            self.assertEqual(records[0]["id"],code)
            path=model.outcome_path(code,"video")
            self.assertEqual(model.resolve(records,{PATH:REPORT},SHA,"video")[0]["status"],"answered")
            verified=model.resolve(records,{path:REPORT.replace("V01", code)},SHA,"video")[0]
            self.assertEqual(verified["status"],"reviewed")
        self.assertEqual(len(model.VIDEO_STAGES),9)

    def test_mode_actions(self):
        on="| Видеолаборатория | Людочка | Повысить | Pro | Задача | Аудит V06 |"
        sv=on.replace("Людочка","Светочка").replace("Pro","Max")
        key="Видеолаборатория/Людочка"
        self.assertEqual(model.recommendations(on+"\n"+sv)[key]["level"],"Pro")
        self.assertEqual(model.recommendations(sv)["Видеолаборатория/Светочка"]["level"],"Max")
        self.assertEqual(model.recommendations(on.replace("Повысить | Pro","Вернуть | Высокий"))[key]["action"],"Вернуть")
        for invalid in [on+"\n"+on,on.replace("Pro","Max"),on.replace("Задача","Чат")]:
            self.assertIsNone(model.recommendations(invalid)[key])
        item=getrow("")
        model.enrich_event(item,"ACK","# ENOT-VIDEO-ACK V01\n\nДля Навигатора — требуется сверка режима","video")
        self.assertTrue(item["ACK"]["verifyMode"])

    def test_refresh_and_archive(self):
        class Hub(sync.GhSource):
            def __init__(self):self.pr_ok=True;self.ps=[ASK,ACK]
            def probe(self):return SHA,self.ps
            def read(self,sha,paths):
                files=dict(docs)
                files[PATH]=REPORT
                return {k:files[k] for k in paths if k in files}
        with tempfile.TemporaryDirectory() as td:
            hub=Hub(); monitor=sync.Monitor(Path(td))
            self.assertEqual(monitor._fetch(hub)["video"][0]["status"],"reviewed")
            hub.ps.append(video(319,"ASK","V02"))
            live=monitor._fetch(hub)
            self.assertEqual(live["video"][0]["status"],"asked")
            self.assertEqual(live["videoHistory"][0]["id"],"V01")
            hub.ps=[]
            self.assertEqual(monitor._fetch(hub)["videoHistory"][0]["result"],"Все строки сохранены.")
