# HQ-LINK-11-ARCHIVE-QA · answered

25.12.2026 · Светочка · [Запрос №45](https://github.com/myenotshop/Crypto/pull/45) · база `dadaece2c1884e6a946ed7089e07accc3c78b956`. Только синтетика и временные базы. Рабочие ветки не менялись, патч лежит ниже в этом файле.

**Итог.** На базе архив проверяет SHA-256, счётчики и номера окна, но не содержимое наблюдений. После пересчёта суммы проходят чужая пара или поток, поздняя метка, токены и фиктивный исход внутри вложенных полей. Атомарность и конфликт пакетов на базе уже работали. Патч закрывает найденное, проверено на копии. Рыночных записей нет: `market_training_imported=0`.

## Воспроизведённые дефекты базы

Новый набор содержит 22 теста: на базе 13 не проходят, с патчем проходят все 22.

| Граница | Что проходило на `dadaece2` |
|---|---|
| Привязка наблюдения | Другие `symbol`, `stream`, `tab`, `mode`, `source`; `stream=true` вместо 1 |
| Источник пакета | Согласованно подменённый `source`, `tab` не UUID, `stream=0`, пустая пара |
| Время | `received` позже решения или равен ему, отрицательный, текстом; порядок против номеров; разный `origin`; нет `tick`; `decision_mono` строкой |
| Скрытые протокольные данные | Лишние ключи в событии, `tick`, привязке, `missing`, сводке и карточке, например `token` и `client_acks`; токен в тексте причины; `untracked: null`; повтор ключа в JSON |
| Исход и обучение | `outcome` и `training_eligible` на верхнем уровне записи отклонялись. Внутри карточки, события, `tick` или сводки проходили |
| Противоречие флага | `selection_unknown` при причинах `late` |
| Повреждённый формат | `TypeError`, `KeyError`, `AttributeError` вместо обычного отказа. Записи не было |
| Чужая база | В базу только с представлением и в пустой файл добавлялись таблицы архива. У чужой базы с оставшимся WAL импорт отказывал, но открытие переносило WAL в основной файл и удаляло `-wal`, `-shm`. Архив с посторонним триггером принимался. Файл не SQLite давал `DatabaseError` |

## Что работало и без патча

- Валидный экспорт дважды: сначала 2 новые записи, затем 2 дубля.
- Пакет с новой и конфликтующей записью отклоняется целиком, файл архива побайтно прежний.
- Два одновременных конфликтующих импорта в новый архив, 10 повторов: каждый раз один успех и один отказ.
- `SIGKILL` посреди записи 300 решений, когда страницы уже сброшены на диск: прежние записи целы, частичных нет, повтор импортирует все 300. Проверены первый и повторный импорт.

## Что меняет патч

1. Точный набор ключей на каждом уровне. Дополнительные поля события, `tick` и причины ограничены короткими значениями, 64-символьный токен туда не помещается.
2. Сверка каждого наблюдения с привязкой записи, `received < decision_mono`, порядок времени и единый `origin`.
3. Карточка со схемой проверяется той же `validate_card`, что и сервер. Без схемы разрешены только `action` и `reason`.
4. Существующий файл сначала проверяется только на чтение, по точной схеме. Чужая база, WAL и пустой файл отклоняются без изменения байтов.
5. Новый архив появляется сразу готовым и пустым, затем идёт одна транзакция. После обрыва первого импорта возможен пустой архив, а также временная папка `.qa-archive-*`, если обрыв пришёлся на создание.

## Проверка

- Все 12 файлов `test_*.py` с патчем: 145 тестов, без отказов и пропусков, с `QA_FEEDS` из `feed_qa.cjs`.
- Архив принимает события настоящего кода радара на синтетических котировках и все формы решения `Ledger`: неизвестный выбор, позднее, переполнение, конфликт курсора, пустое, перезапуск.
- Цепочка команд `audit_ledger.py --export` → `fixture_archive.py` дважды: 2 новые, затем 2 дубля.
- Патч применён через `git apply` к чистой копии `dadaece2`, там повторно прошли 28 тестов архива.
- Node и Chromium не запускала: JS не менялся. UI и окно №44 не перепроверяла.

## Границы доверия, патчем не закрыты

SHA-256 без ключа не доказывает авторство. Пересчитанный пакет с внутренне согласованной ложью по-прежнему принимается. Проверено, что проходят:

- одинаково сдвинутый `origin` у всех наблюдений и увеличенный `decision_mono`;
- изменённые `price` и `local`;
- любой текст в свободных полях карточки, в том числе похожий на токен.

Время выбора, `origin` решения, серверные метки и квитанции в экспорт не входят, поэтому архив не может их сверить. Это делает только `audit_ledger.py` по исходной базе. Для внешних пакетов нужен либо повторный аудит исходной SQLite, либо подпись ключом. До этого архив остаётся только QA, не опытом для обучения.

## Ограничения

- Строгий формат отклоняет весь экспорт, если `Ledger` ранее сохранил событие или карточку с лишним полем: сам `Ledger` их не запрещает. Новое поле радара придётся добавить в список архива.
- Старый пустой файл, оставшийся от прерванного импорта, теперь нужно убрать вручную.
- Обрыв проверен через `SIGKILL` на Linux. Отключение питания, обрыв точно внутри `COMMIT` и Windows не проверялись. Для создания архива нужны жёсткие ссылки на диске: NTFS их поддерживает, exFAT нет.
- Остаток лимита отсюда не виден, сигнала о 90% не было. Доплат и установок не было.

## Предложение

Принять патч отдельным коммитом поверх `dadaece2`. Он меняет `fixture_archive.py` и добавляет `test_archive_gate.py`, `screener/radar` не затрагивает. В `MONOTONIC.md` перенести границы доверия.

Извлечь патч из этого файла и проверить:

```sh
sed -n '/^```diff$/,/^```$/p' "обсуждения/обмен/HQ-LINK-11-ARCHIVE-QA-ответ.md" | sed '1d;$d' > archive.patch
sha256sum archive.patch   # 9b3cbe93c1d3a2e2c487b7bbbf7003c1e983b65129fd8c3b383d59f33e47ac94
git apply archive.patch   # из корня, на dadaece2
cd tools/brain02
node feed_qa.cjs ../../screener/radar/Enot-Radar.html > /tmp/feeds.json
QA_FEEDS=/tmp/feeds.json python3 -B -m unittest test_archive_gate test_fixture_archive
```

## Патч

```diff
--- a/tools/brain02/fixture_archive.py
+++ b/tools/brain02/fixture_archive.py
@@ -1,9 +1,11 @@
 """Isolated QA archive only. Never a market-training datastore.
 python -B fixture_archive.py verified-export.json qa-only.sqlite
 """
-import argparse,hashlib,json,sqlite3
+import argparse,hashlib,json,os,sqlite3,tempfile
 from pathlib import Path
-from mono_gate import canonical,check_window
+from integration_app import validate_card
+from link_m1 import binding_source
+from mono_gate import browser_time,canonical,check_window
 
 MAX_BYTES=16*1024*1024
 MAX_RECORDS=10000
@@ -11,43 +13,116 @@
 def need(ok,why):
     if not ok:raise ValueError(why)
 
+SUMMARY={"version","mode","decisions","verified","quarantined","rejected_attempts","coverage","eligible_for_market_training","errors"}
+BINDING={"source","mode","tab","stream","through","symbol"}
+SAME=BINDING-{"through"}
+EVENT=SAME|{"seq","tick"}
+EVENT_MORE={"interval","status","dir","bar"}
+TICK={"origin","received","local"}
+TICK_MORE={"exchange","lastExchange","price","reason","frame","domMs","frameMs"}
+REASONS={"missing","server_restart","durability_unknown","equal_time","late","client_ack_unknown","client_ack_invalid","cursor_conflict","selection_unknown"}
+SCHEMA={
+ "archive_meta":"CREATE TABLE archive_meta(kind TEXT PRIMARY KEY CHECK(kind='fixture_only'))",
+ "fixture_decisions":"CREATE TABLE fixture_decisions(id TEXT PRIMARY KEY,body TEXT NOT NULL)",
+ "fixture_exports":"CREATE TABLE fixture_exports(sha256 TEXT PRIMARY KEY,record_count INTEGER NOT NULL)"}
+
+def keys(x,required,optional,why):
+    need(isinstance(x,dict) and required<=set(x)<=required|optional,why)
+
+def flat(x,names,why):
+    # Short scalars only: no nested payload and no room for a 64-character token.
+    need(all(x[k] is None or type(x[k]) in (int,float) or type(x[k]) is str and len(x[k])<=60 for k in names if k in x),why)
+
+def check_fields(f):
+    if f is None:return
+    if isinstance(f,dict) and "schema" in f:return validate_card(f)
+    keys(f,{"action"},{"reason"},"card fields")
+    need(f["action"] in ("idea","pass","unknown") and isinstance(f.get("reason",""),str) and len(f.get("reason",""))<=1000,"card fields")
+
+def check_observations(r):
+    """The digest proves nothing about content. Recheck every relation the export still carries."""
+    b=r["binding"];keys(b,BINDING,set(),"binding structure")
+    need(isinstance(b["symbol"],str) and 0<len(b["symbol"])<=40,"binding symbol")
+    binding_source(b,b["symbol"],"fixture")
+    need(browser_time(r["decision_mono"]),"decision time")
+    unknown="selection_unknown" in r["flags"]
+    for m in r["missing"]:
+        keys(m,{"seq","reason"},set(),"missing structure")
+        need(isinstance(m["reason"],str) and m["reason"] in REASONS and (m["reason"]=="selection_unknown")==unknown,"missing reason")
+    last=None
+    for e in r["observations"]:
+        keys(e,EVENT,EVENT_MORE,"observation structure");keys(e["tick"],TICK,TICK_MORE,"tick structure")
+        flat(e,EVENT_MORE,"observation value");flat(e["tick"],TICK_MORE,"tick value")
+        need(all(type(e[k]) is type(b[k]) and e[k]==b[k] for k in SAME),"observation binding")
+        t=e["tick"];need(all(browser_time(t[k]) for k in TICK),"tick time")
+        need(t["received"]<r["decision_mono"],"observation not before decision")
+        need(last is None or e["seq"]>last["seq"] and t["received"]>=last["tick"]["received"] and t["origin"]==last["tick"]["origin"],"observation order or origin")
+        last=e
+
 def validate(package):
+    try:return check_package(package)
+    except (TypeError,KeyError,AttributeError,OverflowError,RecursionError) as e:raise ValueError("malformed export") from e
+
+def check_package(package):
     need(isinstance(package,dict) and set(package)=={"summary","records","sha256"},"package")
     payload={k:package[k] for k in ("summary","records")}
     digest=hashlib.sha256(canonical(payload).encode()).hexdigest()
     need(digest==package["sha256"],"digest")
     s,rows=package["summary"],package["records"]
-    need(isinstance(s,dict) and s.get("version")==1 and s.get("mode")=="fixture_audit","mode")
+    keys(s,SUMMARY,set(),"summary structure")
+    need(all(type(s[k]) is int and s[k]>=0 for k in ("version","decisions","verified","quarantined","rejected_attempts","eligible_for_market_training")),"summary numbers")
+    need(s.get("version")==1 and s.get("mode")=="fixture_audit","mode")
     need(s.get("quarantined")==0 and s.get("eligible_for_market_training")==0 and s.get("errors")==[],"quarantine or eligibility")
     need(isinstance(rows,list) and len(rows)<=MAX_RECORDS and s.get("verified")==len(rows) and s.get("decisions")==len(rows),"count")
     ids=set();counts={"empty":0,"partial":0,"observed_only":0}
     for r in rows:
         need(isinstance(r,dict) and set(r)-{"untracked"}=={"decision_id","source_mode","training_eligible","outcome","coverage","fields","binding","decision_mono","through","flags","missing","observations"},"record structure")
         need(r["source_mode"]=="fixture" and r["training_eligible"] is False and r["outcome"] is None and r["binding"].get("mode")=="fixture","non-fixture or learning enabled")
+        need("untracked" not in r or r["untracked"] is not None,"untracked")
+        check_fields(r["fields"])
         rid=r["decision_id"];need(isinstance(rid,str) and 0<len(rid)<=80 and rid not in ids,"decision id");ids.add(rid)
         need(r["coverage"] in counts,"coverage");counts[r["coverage"]]+=1
         need(all(isinstance(r[x],list) for x in ("flags","missing","observations")),"record arrays")
         need(r["coverage"]==("partial" if r["flags"] or r["missing"] else "observed_only" if r["observations"] else "empty"),"coverage contradiction")
         check_window(r["binding"].get("through"),r["through"],[e["seq"] for e in r["observations"]],r["missing"],r["flags"],r.get("untracked"))
+        check_observations(r)
     need(s.get("coverage")==counts,"coverage count")
     return digest,rows
 
+def check_schema(db):
+    found={(n,q) for n,q in db.execute("SELECT name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'")}
+    need(found==set(SCHEMA.items()),"not a dedicated fixture archive")
+    need(db.execute("SELECT kind FROM archive_meta").fetchall()==[("fixture_only",)],"archive kind")
+
+def prepare(path):
+    """Publish a complete empty archive, or prove the existing file is one without writing to it."""
+    path=Path(path).resolve()
+    if not path.exists():
+        with tempfile.TemporaryDirectory(dir=path.parent,prefix=".qa-archive-") as d:
+            new=Path(d)/"new.sqlite";db=sqlite3.connect(new)
+            try:
+                with db:
+                    for sql in SCHEMA.values():db.execute(sql)
+                    db.execute("INSERT INTO archive_meta VALUES('fixture_only')")
+            finally:db.close()
+            try:os.link(new,path) # atomic, never replaces a file that appeared meanwhile
+            except FileExistsError:pass
+    with path.open("rb") as f:head=f.read(20)
+    # Bytes 18-19 are 1 for a rollback journal. A WAL file is never ours and must not be opened for writing.
+    need(head[:16]==b"SQLite format 3\0" and head[18:20]==b"\1\1","not a dedicated fixture archive")
+    db=sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1",uri=True)
+    try:check_schema(db)
+    except sqlite3.DatabaseError as e:raise ValueError("not a dedicated fixture archive") from e
+    finally:db.close()
+    return path
+
 def ingest(package,path):
     digest,rows=validate(package)
-    db=sqlite3.connect(path)
+    db=sqlite3.connect(prepare(path))
     try:
         db.execute("PRAGMA synchronous=FULL");db.execute("BEGIN IMMEDIATE")
         try:
-            tables={x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
-            expected={"archive_meta","fixture_decisions","fixture_exports"}
-            if not tables:
-                db.execute("CREATE TABLE archive_meta(kind TEXT PRIMARY KEY CHECK(kind='fixture_only'))")
-                db.execute("INSERT INTO archive_meta VALUES('fixture_only')")
-                db.execute("CREATE TABLE fixture_decisions(id TEXT PRIMARY KEY,body TEXT NOT NULL)")
-                db.execute("CREATE TABLE fixture_exports(sha256 TEXT PRIMARY KEY,record_count INTEGER NOT NULL)")
-            else:
-                need(tables==expected,"not a dedicated fixture archive")
-                need(db.execute("SELECT kind FROM archive_meta").fetchall()==[("fixture_only",)],"archive kind")
+            check_schema(db)
             created=0
             for r in rows:
                 body=canonical(r);rid=r["decision_id"]
@@ -65,7 +140,10 @@
 def read(path):
     with Path(path).open("rb") as f:raw=f.read(MAX_BYTES+1)
     need(len(raw)<=MAX_BYTES,"export too large")
-    return json.loads(raw)
+    def unique(pairs):
+        need(len({k for k,_ in pairs})==len(pairs),"duplicate key")
+        return dict(pairs)
+    return json.loads(raw,object_pairs_hook=unique)
 
 if __name__=="__main__":
     p=argparse.ArgumentParser();p.add_argument("export");p.add_argument("archive");a=p.parse_args()
--- /dev/null
+++ b/tools/brain02/test_archive_gate.py
@@ -0,0 +1,162 @@
+"""HQ-LINK-11-ARCHIVE-QA: hostile re-signed exports, conflicts, interruption. Synthetic only."""
+import copy,hashlib,json,os,signal,sqlite3,subprocess,sys,tempfile,threading,unittest
+from pathlib import Path
+from audit_ledger import audit
+from fixture_archive import ingest,read
+from mono_gate import Ledger,canonical
+from test_mono_gate import B,O,event
+CARD={"schema":1,"action":"idea","style":"scalp","reason":"r","needs":"","plan":{"side":"long","trigger":"a","cancel":"b","target":"c","minutes":"15"}}
+def sign(p):
+    p["sha256"]=hashlib.sha256(canonical({k:p[k] for k in ("summary","records")}).encode()).hexdigest();return p
+def pack_of(rows):
+    c={k:sum(r["coverage"]==k for r in rows) for k in ("empty","partial","observed_only")}
+    return sign({"summary":{"version":1,"mode":"fixture_audit","decisions":len(rows),"verified":len(rows),"quarantined":0,"rejected_attempts":0,"coverage":c,"eligible_for_market_training":0,"errors":[]},"records":rows})
+def files(d):return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(d).iterdir()}
+class Base(unittest.TestCase):
+    def setUp(self):
+        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.dir=Path(d.name);self.path=self.dir/"qa.sqlite";self.t=0
+        src=tempfile.TemporaryDirectory();self.addCleanup(src.cleanup);self.src=Path(src.name)/"s.sqlite"
+        l=self.l=Ledger(self.src,self.tick);self.addCleanup(l.close)
+        s=l.select(B,O,0,"l");a={str(i):l.observe(s,event(i,i*10))["token"] for i in (1,2)}
+        l.decide("d",s,B,O,80,2,a,local_id="l",transport="acknowledged",fields=CARD)
+        l.decide("p",s,B,O,80,3,a,local_id="l",transport="acknowledged",fields={"action":"pass","reason":"x"})
+        self.pack=audit(self.src);self.assertEqual(self.pack["summary"]["quarantined"],0)
+    def tick(self):self.t+=1;return self.t
+    def rows(self):
+        with sqlite3.connect(self.path) as db:return dict(db.execute("SELECT id,body FROM fixture_decisions"))
+    def refuse(self,change):
+        p=copy.deepcopy(self.pack);change(p);sign(p)
+        with self.assertRaises(ValueError):ingest(p,self.path)
+        self.assertEqual(files(self.dir),{},"refused import left a file")
+class Hostile(Base):
+    def cases(self,table):
+        for name,f in table.items():
+            with self.subTest(name):self.refuse(f)
+            for x in self.dir.iterdir():x.unlink()
+    def ev(self,**kw):return lambda p:p["records"][0]["observations"][0].update(kw)
+    def tk(self,**kw):return lambda p:p["records"][0]["observations"][0]["tick"].update(kw)
+    def rec(self,**kw):return lambda p:p["records"][0].update(kw)
+    def test_identity(self):
+        self.cases({"pair":self.ev(symbol="SOLUSDT"),"stream":self.ev(stream=2),"tab":self.ev(tab="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"),"mode":self.ev(mode="shadow"),"source":self.ev(source="x"),"stream_true":self.ev(stream=True)})
+    def test_source(self):
+        def both(k,v):
+            def f(p):
+                r=p["records"][0];r["binding"][k]=v
+                for e in r["observations"]:e[k]=v
+            return f
+        self.cases({"source":both("source","binance-spot"),"tab":both("tab","not-a-uuid"),"stream":both("stream",0),"symbol":both("symbol",None)})
+    def test_time(self):
+        self.cases({"late":self.tk(received=81),"equal":self.tk(received=80),"negative":self.tk(received=-1),"text":self.tk(received="1"),"bool":self.tk(received=True),"order":self.tk(received=30),"origin_mixed":self.tk(origin=O+1),"no_tick":self.ev(tick=None),"decision_mono":self.rec(decision_mono="80")})
+    def test_hidden_protocol(self):
+        t="a"*64
+        self.cases({"event":self.ev(token=t),"tick":self.tk(server_received=1),"binding":lambda p:p["records"][0]["binding"].update(selection="s"),
+            "missing":lambda p:p["records"][1]["missing"][0].update(token=t),"missing_reason":lambda p:p["records"][1]["missing"][0].update(reason="token "+t),
+            "summary":lambda p:p["summary"].update(token=t),"fields":lambda p:p["records"][0]["fields"].update(client_acks={"1":t}),
+            "legacy_fields":lambda p:p["records"][1]["fields"].update(client_acks={"1":t}),"untracked_null":self.rec(untracked=None)})
+    def test_outcome_and_learning(self):
+        self.cases({"outcome":self.rec(outcome={"pnl":1}),"learning":self.rec(training_eligible=True),"zero":self.rec(training_eligible=0),
+            "fields_outcome":lambda p:p["records"][0]["fields"].update(outcome={"pnl":1}),"fields_learning":lambda p:p["records"][1]["fields"].update(training_eligible=True),
+            "event_outcome":self.ev(outcome="win"),"tick_outcome":self.tk(pnl=1),"summary_learning":lambda p:p["summary"].update(training_eligible=2),"eligible_false":lambda p:p["summary"].update(eligible_for_market_training=False)})
+    def test_malformed_is_value_error(self):
+        self.cases({"binding":self.rec(binding=None),"observation":self.rec(observations=[1]),"no_seq":lambda p:p["records"][0]["observations"][0].pop("seq"),"coverage":self.rec(coverage=[]),"missing":lambda p:p["records"][1].update(missing=[{}])})
+    def test_duplicate_json_keys(self):
+        f=self.dir/"e.json";f.write_text(canonical(self.pack).replace('"outcome":null','"outcome":{"pnl":1},"outcome":null',1))
+        with self.assertRaises(ValueError):read(f)
+    def test_unknown_selection_flag(self):
+        self.refuse(lambda p:p["records"][1].update(flags=["selection_unknown"],observations=[],missing=[{"seq":i,"reason":"late"} for i in (1,2,3)]))
+class Accept(Base):
+    def test_twice_without_duplicates(self):
+        a,b=ingest(self.pack,self.path),ingest(self.pack,self.path)
+        self.assertEqual((a["new"],a["duplicate"],b["new"],b["duplicate"],a["market_training_imported"]),(2,0,0,2,0))
+        self.assertEqual(self.rows(),{r["decision_id"]:canonical(r) for r in self.pack["records"]})
+        self.assertEqual([p.name for p in self.dir.iterdir()],["qa.sqlite"])
+    def test_every_ledger_shape_is_accepted(self):
+        l=self.l;s=l.select(B,O,0,"m")
+        l.decide("unknown",None,B,O,90,2,local_id="z",transport="pending",fields=None)
+        l.observe(s,event(1,10));l.observe(s,event(2,95));l.observe(s,event(3,96),lose_receipt=True)
+        l.decide("late",s,B,O,90,4,{"1":"a"*64},local_id="m",transport="degraded",failed_sequences=[2],stream_stopped=True)
+        l.decide("over",s,B,O,97,700,local_id="m",transport="acknowledged")
+        l.decide("cursor",s,B,O,97,1,local_id="m",transport="acknowledged");l.decide("empty",s,B,O,97,0)
+        n=Ledger(self.src,self.tick);n.decide("restart",s,B,O,97,3);n.close()
+        p=audit(self.src);self.assertEqual(p["summary"]["errors"],[]);self.assertEqual(ingest(p,self.path)["new"],8)
+    def test_real_radar_events(self):
+        f=os.environ.get("QA_FEEDS")
+        if not f:self.skipTest("QA_FEEDS not supplied")
+        n=0
+        for name,(b,packet) in json.loads(Path(f).read_text()).items():
+            ev=[e for e in packet["events"] if e["stream"]==b["stream"] and b["through"]<e["seq"]<=b["through"]+500]
+            if not ev or name=="late_bind":continue
+            s=self.l.select(b,ev[0]["tick"]["origin"],0,name);a={str(e["seq"]):self.l.observe(s,e)["token"] for e in ev}
+            self.l.decide("r_"+name,s,b,ev[0]["tick"]["origin"],10**9,ev[-1]["seq"],a,local_id=name,transport="acknowledged",fields=CARD);n+=1
+        self.assertGreater(n,5);p=audit(self.src);self.assertEqual(p["summary"]["errors"],[]);self.assertEqual(ingest(p,self.path)["new"],n+2)
+class Conflict(Base):
+    def other(self):
+        r=copy.deepcopy(self.pack["records"]);new=copy.deepcopy(r[0]);new["decision_id"]="new";r[1]["fields"]["reason"]="changed"
+        return pack_of([new,r[1]])
+    def test_partly_new_conflict_is_atomic(self):
+        ingest(self.pack,self.path);before=files(self.dir)
+        with self.assertRaisesRegex(ValueError,"conflict"):ingest(self.other(),self.path)
+        self.assertEqual(files(self.dir),before)
+    def test_overlap_without_conflict(self):
+        ingest(self.pack,self.path);r=copy.deepcopy(self.pack["records"][0]);r["decision_id"]="new"
+        x=ingest(pack_of([self.pack["records"][0],r]),self.path);self.assertEqual((x["new"],x["duplicate"],len(self.rows())),(1,1,3))
+    def test_parallel_conflict_has_one_winner(self):
+        for i in range(10):
+            self.path=self.dir/f"{i}.sqlite";out=[];gate=threading.Barrier(2)
+            def run(p):
+                gate.wait()
+                try:ingest(p,self.path);out.append("ok")
+                except Exception as e:out.append(type(e).__name__)
+            w=[threading.Thread(target=run,args=(p,)) for p in (self.pack,self.other())]
+            for x in w:x.start()
+            for x in w:x.join()
+            self.assertEqual(sorted(out),["ValueError","ok"]);self.assertEqual(len(self.rows()),2)
+class Foreign(Base):
+    def untouched(self):
+        before=files(self.dir)
+        with self.assertRaises(ValueError):ingest(self.pack,self.path)
+        self.assertEqual(files(self.dir),before)
+    def make(self,sql):
+        db=sqlite3.connect(self.path);db.executescript(sql);db.close()
+    def test_table(self):self.make("CREATE TABLE market_training(id TEXT)");self.untouched()
+    def test_view_only(self):self.make("CREATE VIEW v AS SELECT 1");self.untouched()
+    def test_wal(self):
+        # A live foreign owner killed with a WAL on disk: opening read-write would checkpoint it.
+        subprocess.run([sys.executable,"-c","import sqlite3,sys,os;d=sqlite3.connect(sys.argv[1]);d.execute('PRAGMA journal_mode=WAL');d.execute('CREATE TABLE market(id)');d.commit();os._exit(0)",str(self.path)],check=True)
+        self.assertTrue(Path(str(self.path)+"-wal").exists());self.untouched()
+    def test_not_sqlite(self):self.path.write_text("notes "*500);self.untouched()
+    def test_empty_file(self):self.path.write_bytes(b"");self.untouched()
+    def test_archive_with_trigger(self):
+        ingest(self.pack,self.path);self.make("CREATE TRIGGER t AFTER INSERT ON fixture_exports BEGIN DELETE FROM fixture_decisions; END")
+        r=copy.deepcopy(self.pack["records"][0]);r["decision_id"]="n";self.pack=pack_of([r]);self.untouched()
+KILL="""
+import json,os,signal,sys,fixture_archive as f
+p=json.load(open(sys.argv[1]));f.validate(p);n=0;real=f.canonical;v=f.validate
+def ready(x):
+    r=v(x)
+    def c(o):
+        global n;n+=1
+        if n>int(sys.argv[3]):os.kill(os.getpid(),signal.SIGKILL)
+        return real(o)
+    f.canonical=c;return r
+f.validate=ready;f.ingest(p,sys.argv[2])
+"""
+@unittest.skipUnless(hasattr(signal,"SIGKILL"),"POSIX kill")
+class Interrupted(Base):
+    def big(self):
+        r=self.pack["records"][1];out=[]
+        for i in range(300):
+            x=copy.deepcopy(r);x.update(decision_id=f"b{i}",through=500,observations=[],missing=[{"seq":k,"reason":"missing"} for k in range(1,501)]);out.append(x)
+        return pack_of(out)
+    def kill(self,p,n):
+        f=self.src.parent/"big.json";f.write_text(canonical(p))
+        r=subprocess.run([sys.executable,"-B","-c",KILL,str(f),str(self.path),str(n)],cwd=Path(__file__).parent,capture_output=True)
+        self.assertEqual(r.returncode,-signal.SIGKILL,r.stderr.decode())
+    def test_kill_second_import_with_spilled_pages(self):
+        ingest(self.pack,self.path);before=self.rows();size=self.path.stat().st_size;p=self.big();self.kill(p,290)
+        self.assertGreater(self.path.stat().st_size,size,"pages were not spilled, test is weak")
+        x=ingest(self.pack,self.path);self.assertEqual(x["duplicate"],2);self.assertEqual(self.rows(),before)
+        self.assertEqual(ingest(p,self.path)["new"],300)
+    def test_kill_first_import(self):
+        p=self.big();self.kill(p,290);self.assertEqual(ingest(p,self.path)["new"],300);self.assertEqual(len(self.rows()),300)
+if __name__=="__main__":unittest.main()
```
