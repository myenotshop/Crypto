"""HTTP and replay tests. First six are adapted from Claude response PR 30."""
import sys,os,json,threading,time,unittest,urllib.request,urllib.error
import app,fixture as f
from journal import Journal,with_confirmation
from review import review
def Q(v,e,a,ver=None):return dict(symbol="TEST-A",source="x",value=v,event_ms=e,available_ms=a,verified_ms=ver)
class B(unittest.TestCase):
    def ui(s,feed):
        v=app.make(":memory:",0,feed);threading.Thread(target=v.serve_forever,daemon=True).start()
        s.addCleanup(lambda:(v.shutdown(),v.server_close(),v.journal.close()));s.v=v
        s.snap=s.post("new",{})[1]["id"]
    def post(s,p,b):
        r=urllib.request.Request(f"http://127.0.0.1:{s.v.server_port}/api/{p}",json.dumps(b).encode(),{"Content-Type":"application/json"})
        try:
            with urllib.request.urlopen(r,timeout=20) as x:return x.status,json.load(x)
        except urllib.error.HTTPError as e:return e.code,json.load(e)
        except OSError as e:return type(e).__name__,None
    def idea(s,**k):
        return dict(dict(snapshot=s.snap,symbol="TEST-A",action="idea",style="intraday",side="long",trigger=["",100.5],cancel=["",99],
            target=["",104],minutes="15",reason="r",needs=[]),**k)
    def cards(s):return [r for r in s.v.journal.rows() if r["kind"]=="card"]
    def test_form_injection(s):                      # подмена
        s.ui(lambda n,y,at:[Q(101,at-50,at-40,at-30)])
        fake=Q(777,1,1,1)
        for k in ("confirmation","price","value","inputs","observations","at_ms","now","candidates","limits","versions","id","session","mode","_recorded_ms"):
            code,r=s.post("card",s.idea(**{k:fake}))
            s.assertEqual((code,r["card"]["confirmation"]["value"],r["card"]["original"]["inputs"]["price"]["value"]),(200,101,100.0))
        # A random UUID or timestamp may contain the digits 777.
        def values(data):
            if isinstance(data, dict):
                for child in data.values():
                    yield from values(child)
            elif isinstance(data, list):
                for child in data:
                    yield from values(child)
            else:
                yield data
        s.assertNotIn(777, values(s.cards()))
        s.assertNotIn("777", values(s.cards()))
    def test_retry(s):                               # повтор POST после потерянного ответа
        p=iter((101,103));s.ui(lambda n,y,at:[Q(next(p),at-50,at-40,at-30)])
        b=s.idea(key="same-click");s.post("card",b);s.post("card",b)
        s.assertEqual([c["confirmation"]["value"] for c in s.cards()],[101])
    def test_feed_errors(s):                         # пропуск источника
        for e in (TimeoutError,ConnectionError,ValueError,KeyError,RuntimeError):
            with s.subTest(e.__name__):
                def feed(*a):raise e("feed")
                s.ui(feed);code,_=s.post("card",s.idea())
                s.assertEqual((code,len(s.cards())),(200,1))
    def test_queue(s):                               # цена пришла ПОСЛЕ нажатия, пока запрос ждал блокировку
        t={}
        def feed(n,y,at):
            if "slow" not in t:t["slow"]=1;gate.set();time.sleep(1.5);return []
            return [q for q in (Q(100,t["press"]-50,t["press"]-40),Q(110,t["press"]+500,t["press"]+510)) if q["available_ms"]<=at]
        gate=threading.Event();s.ui(feed)
        a=threading.Thread(target=s.post,args=("card",s.idea()));a.start();s.assertTrue(gate.wait(5))
        t["press"]=time.time_ns()//10**6+100;time.sleep(.1)
        r=s.post("card",s.idea())[1]["card"];a.join()
        s.assertEqual(r["confirmation"]["value"],100,f"решение сдвинуто на {r['original']['at_ms']-t['press']} мс")
    def view(s,qs,extra=()):
        T=f.T;j=Journal(":memory:",lambda:T+1005);s.addCleanup(j.close)
        for r in f.market("t",T)+[with_confirmation(f.card("t","TEST-A",T+1000),qs),*extra]:j.add(r)
        return review(j.rows())["cards"][0]
    def test_levels(s):                              # выбор 100, при решении цель 104 / отмена 99 уже пройдены
        for p in (105,98):
            with s.subTest(price=p):
                c=s.view([Q(p,f.T+900,f.T+910,f.T+920)])
                s.assertTrue([w for w in c["warnings"]+c["blocked"] if "passed" in w],f"usable_now={c['usable_now']} blocked={c['blocked']} warnings={c['warnings']}")
    def test_gap_in_confirmation(s):                 # позже нашли разрыв именно в цене решения
        g=f.base("t","recheck","g",f.T+1001,card="t:card-TEST-A",input="confirmation",verdict="gap",evidence_ref="x")
        s.assertNotEqual(s.view([Q(101,f.T+900,f.T+910,f.T+920)],[g])["confirmation"]["state"],"ok")

    def test_same_key_changed_duration(s):
        s.ui(lambda *args: [])
        same = s.idea(key="decision_01")
        first = s.post("card", same)[1]["card"]
        for change in (dict(minutes="30"), dict(minutes=""), dict(reason="edited"), dict(symbol="TEST-B")):
            s.assertEqual(s.post("card", dict(same, **change))[0], 400)
        s.assertEqual(s.post("card", same)[1]["card"]["id"], first["id"])
        s.assertEqual(len(s.cards()), 1)

    def test_parallel_retry(s):
        from concurrent.futures import ThreadPoolExecutor
        calls = []
        def source(_, symbol, at):
            calls.append(at)
            return [Q(101, at-50, at-40, at-30)]
        s.ui(source)
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda _: s.post("card", s.idea(key="one-click")), range(6)))
        s.assertEqual([code for code, _ in results], [200]*6)
        s.assertEqual(len({body["card"]["id"] for _, body in results}), 1)
        s.assertEqual((len(s.cards()),len(calls)),(1,1))

    def test_partial_batch(s):
        def feed(_, symbol, at):
            yield Q(101, at-50, at-40, at-30)
            raise RuntimeError("incomplete")
        s.ui(feed)
        code, result = s.post("card", s.idea(key="partial"))
        s.assertEqual((code,result["card"]["confirmation"]["state"]),(200,"missing"))
        s.assertEqual(len(s.cards()),1)

    def test_short_boundary(s):
        t=f.T
        for value, warning in [(96, "confirmation_target_passed"), (101, "confirmation_cancel_passed")]:
            with s.subTest(value=value):
                j=Journal(":memory:",lambda:t+1005)
                s.addCleanup(j.close)
                proposal=f.card("t","TEST-A",t+1000,side="short",trigger={"text":"x","level":99.5},
                                cancel={"text":"x","level":101},target={"text":"x","level":96})
                for r in f.market("t",t)+[with_confirmation(proposal,[Q(value,t+700,t+800,t+900)])]:
                    j.add(r)
                s.assertIn(warning,review(j.rows())["cards"][0]["warnings"])

    def test_retry_after_reopen(s):
        import tempfile
        from types import SimpleNamespace
        s.snap="t:snap"
        with tempfile.TemporaryDirectory() as directory:
            path=directory+"/test.sqlite"
            def attempt(price, at):
                j=Journal(path,lambda:at)
                try:
                    for r in f.market("t",f.T):
                        j.add(r)
                    source=lambda *_: [Q(price, at-30, at-20, at-10)]
                    h=SimpleNamespace(server=SimpleNamespace(journal=j,observations=source),pressed=at)
                    return app.Handler.card(h,s.idea(key="saved"))["card"]
                finally:
                    j.close()
            first=attempt(101,f.T+1000)
            restored=attempt(103,f.T+60000)
            s.assertEqual(restored,first)
            s.assertEqual(restored["confirmation"]["value"],101)

if __name__=="__main__":
    unittest.main()
