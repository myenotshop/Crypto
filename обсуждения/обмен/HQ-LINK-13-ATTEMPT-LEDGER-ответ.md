# HQ-LINK-13-ATTEMPT-LEDGER · answered

25.12.2026 · Светочка · [Запрос №49](https://github.com/myenotshop/Crypto/pull/49) · база `f566100335cae0126a4be1bc015e830c54977655`, `tools/brain02`. Только синтетика и временные копии. Код базы, схема, форма и архив не менялись.

**Итог.** Прототип готов: `attempt_ledger.py` читает один снимок SQLite и выдаёт одну строку на каждый сохранённый ID. Критерий выполнен: два разных отказа, повтор первого, исправленное решение и пропуск дают четыре уникальные попытки. 15 из 15 новых тестов прошли. Код и тесты целиком ниже.

## Что в строке

| Поле | Смысл |
|---|---|
| `id`, `ref` | Исходный ID. Если он похож на свободный текст или токен (64 hex), `id=null`, строку различает `ref` (начало SHA-256) |
| `status` | `saved`, `rejected` или `id_conflict` (ID есть в обеих таблицах) |
| `symbol`, `symbol_state` | Пара, только если доказана. `confirmed`: совпала с сохранённым выбором. `recorded`: записана в принятом решении без выбора. У отказа без сохранённого выбора `null` и `unconfirmed`, при расхождении с ним `contradicted`, при непривычном написании `unrecognized` |
| `action` | Только у принятого и проверенного решения |
| `requested_action` | Что просили в отклонённом запросе. Отдельное поле, поэтому отказ с `pass` не попадёт в подсчёт пропусков |
| `rejection_category` | `card`, `binding`, `selection`, `receipts`, `transport`, `window`, `request` или `unrecognized`. Сопоставляется только точный известный текст, сам текст не выводится |
| `issue` | Код повреждения или `null`. Повреждённая строка остаётся в списке, но без пары и действия |

`outcome` всегда `null`, `training_eligible` всегда `false`. Сводка перечисляет, чего база не хранит: связь исправления с отказом, порядок попыток, число повторов, заполнение, исход. Строки отсортированы по ID, это не хронология.

## Что проверено

| Критерий | Результат |
|---|---|
| Четыре попытки через настоящий локальный HTTP сервера базы | 4 строки: 2 `saved`, 2 `rejected`, 1 пропуск |
| ID в обеих таблицах | Одна строка `id_conflict`, пара и действие пустые, `complete=false` |
| Испорченная запись: битый JSON, не UTF-8, чужая структура, глубокая вложенность, правка результата, подмена ID | Все строки на месте, `issue` заполнен |
| Старая база без таблицы | `state=missing`, `rows=null`, а не 0. Другая схема: `unknown_schema` |
| Повтор чтения | Ответ, байты файла, время изменения и состав папки не изменились |
| Утечка | Метки в свободном тексте, токен, ID выбора и вкладки в выводе отсутствуют |
| Счётчики | Равны `count(*)` в SQLite и сводке `audit_ledger` |
| Согласованный снимок | Запись другим соединением во время чтения отклонена (`database is locked`), в отчёт не попала |

- Внесла в модуль 13 отдельных поломок. Первый набор тестов поймал 12, для последней (цитата данных в тексте ошибки Python) добавлен тест, теперь ловятся все 13.
- Полный набор `tools/brain02` вместе с первыми 14 новыми тестами: 169 запущено, 2 пропущены (нужны внешние выгрузки `QA_FEEDS`), ошибок нет. 15-й тест добавлен после этого, новый файл повторён отдельно.
- Ещё один тест сверяет категории с текстами отказов в коде базы. Новый текст без категории его уронит.

## Попутно: `audit_ledger.py` базы

Воспроизведено на копии, не исправлялось:

1. Одна запись с битым UTF-8 или очень глубоким JSON роняет весь `audit()` (`OperationalError`, `RecursionError`) вместо карантина этой записи.
2. `errors[].reason` может процитировать данные: ключ квитанции `sk-leak` в испорченном запросе вышел как `invalid literal for int() ... 'sk-leak'`.
3. Нет таблицы `rejected_decisions`: сводка пишет `rejected_attempts: 0`, то есть «неизвестно» выглядит как «отказов не было».

В новом модуле этих трёх случаев нет.

## Ограничения

- Это попытки, дошедшие до одной из двух таблиц. Не видны неотправленные карточки в браузере, запросы с неверным ID или форматом, ответы 409 «ключ занят». Повтор одного запроса база не считает.
- Исправление не связано с отказом: сервер этой связи не хранит. Когда появится серверная привязка, её нужно добавить отдельным полем.
- Категория берётся из сохранённого текста ошибки. Если его подменили другим известным текстом, модуль этого не заметит. Подпись базы не проверяется.
- Пара проверяется по виду (`A-Z`, цифры, дефис). Тикер с другими символами получит `unrecognized`.
- `ref` не шифрование: короткий текст в роли ID можно подобрать перебором.
- База в режиме WAL отклоняется, потому что даже чтение создаёт рядом файл. Сервер базы WAL не включает. Пока идёт чтение, запись сервера ждёт; на большой базе задержка не измерялась.
- Проверено на Linux, Python 3.13.18, SQLite 3.55.0. Windows не проверялась. Остаток лимита мне не виден, доплат не было.

## Воспроизведение

Сохранить оба файла в `tools/brain02` временной копии базы и выполнить там `python -B -m unittest test_attempt_ledger`. Чтение базы: `python -B attempt_ledger.py PATH.sqlite`. Код выхода 0: полный список, 2: есть пробелы или повреждения, 1: прочитать нельзя.

### attempt_ledger.py

SHA-256 `bc1c2d07a01cbeb5143a07c09a3a22b20118a98221d0f6aebeee006019747782`

```python
"""Read-only list of every saved attempt: one row per stored ID. No training, no trade outcome.
python -B attempt_ledger.py PATH.sqlite    exit 0 complete, 2 incomplete or damaged, 1 not readable
"""
import argparse,hashlib,json,re,sqlite3
from pathlib import Path
from audit_ledger import audit_record
from mono_gate import canonical

MAIN={"decisions":["id","request","result"],"rejected_decisions":["id","request","error"]}
SUPPORT={"selections","observations","receipts","ack_tokens","local_choices"}
BAD=(ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,sqlite3.OperationalError)
# Exact texts only. Anything else becomes "unrecognized" and the text itself is never copied.
CATEGORY={text:name for name,texts in {
 "card":["Неизвестная схема карточки","Поля карточки","Действие или стиль","Причина или вопрос","Для пропуска нет плана",
         "Нет полного плана","Сторона плана","Условия плана","Срок плана","Некорректные поля решения"],
 "binding":["Нет привязки","Источник, пара или режим не совпали","Нет ID вкладки","Нет номера потока",
            "badly formed hexadecimal UUID string"],
 "selection":["Нет сохранённого выбора","Некорректный ключ выбора","Чужой ключ выбора",
              "Ключ выбора принадлежит другой привязке","Чужая вкладка, поток или порядок выбора"],
 "receipts":["Некорректные квитанции вкладки","Квитанции без выбора",
             "Номера квитанций или пропусков вне окна, повторены или противоречат"],
 "transport":["Некорректный транспорт","Некорректные пропуски транспорта","Некорректный поток"],
 "window":["Неполное окно"],
 "request":["Некорректное решение",*(repr(k) for k in ("selection","origin","mono","through","client_acks","localId","transport","failedSequences","action"))],
}.items() for text in texts}

def safe_id(x):  # 64 hex digits look like a receipt token
    return isinstance(x,str) and re.fullmatch(r"[A-Za-z0-9_-]{1,80}",x) and not re.fullmatch(r"[0-9a-fA-F]{64}",x)

def symbol_or_none(x):
    return x if isinstance(x,str) and re.fullmatch(r"[A-Z0-9]{1,20}(-[A-Z0-9]{1,10})?",x) else None

def stored(cell,kind):
    if kind!="text":raise ValueError("cell_type")
    data=json.loads(cell.decode())
    if not isinstance(data,dict) or canonical(data)!=cell.decode():raise ValueError("not_canonical")
    return data

def code(e):  # our own codes only; texts of Python and SQLite errors may quote the data
    return str(e) if type(e) is ValueError and re.fullmatch(r"[a-z_]+",str(e)) else "unreadable"

def decision(db,rid,request,result,support):
    if support:raise ValueError("support_table_missing")
    q=stored(*request);r=audit_record(db,rid,q,stored(*result))
    symbol=symbol_or_none(r["binding"]["symbol"])
    state="unrecognized" if symbol is None else "recorded" if q["selection"] is None else "confirmed"
    return dict(symbol=symbol,symbol_state=state,action=(r["fields"] or {}).get("action"))

def saved_binding(db,p):
    """Pair of a refused request is proven only by the choice the server had stored separately."""
    try:
        if p.get("selection") is not None:row=db.execute("SELECT body FROM selections WHERE id=?",(p["selection"],)).fetchone()
        else:row=db.execute("SELECT request FROM local_choices WHERE local_id=?",(p.get("localId"),)).fetchone()
        x=json.loads(row[0]) if row else None
        return x and (x["binding"],x["origin"])
    except (*BAD,sqlite3.Error):return None

def rejection(db,rid,request):
    p=stored(*request)
    if p.get("requestId")!=rid:raise ValueError("id_mismatch")
    b=p["binding"]
    if b["mode"]!="fixture":raise ValueError("non_fixture")
    known=saved_binding(db,p)
    symbol=symbol_or_none(b.get("symbol")) if known==(b,p.get("origin")) else None
    state="unconfirmed" if not known else "contradicted" if known!=(b,p.get("origin")) else "confirmed" if symbol else "unrecognized"
    fields=p.get("fields");action=fields.get("action") if isinstance(fields,dict) else None
    return dict(symbol=symbol,symbol_state=state,requested_action=action if action in ("idea","pass","unknown") else None)

def collect(path):
    path=Path(path).resolve()
    with path.open("rb") as f:head=f.read(20)
    if head[:16]!=b"SQLite format 3\0":raise ValueError("not_sqlite")
    if 2 in head[18:20]:raise ValueError("wal_not_supported")  # even a reader would create -shm next to it
    db=sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)
    try:
        db.execute("PRAGMA query_only=ON");db.execute("BEGIN")
        if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:raise ValueError("database_integrity")
        names={n for n,in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        support=sorted(SUPPORT-names);tables={};found={}
        for table,columns in MAIN.items():
            if table not in names:tables[table]=dict(state="missing",rows=None);continue
            if [c[1] for c in db.execute(f"PRAGMA table_info({table})")]!=columns:
                tables[table]=dict(state="unknown_schema",rows=None);continue
            a,b=columns[1:];n=0
            for kind,raw,*cells in db.execute(f"SELECT typeof(id),CAST(id AS BLOB),CAST({a} AS BLOB),typeof({a}),CAST({b} AS BLOB),typeof({b}) FROM {table} ORDER BY rowid").fetchall():
                n+=1;key=(kind,raw) if kind!="null" else (kind,f"{table}{n}".encode())  # TEXT PRIMARY KEY permits NULL
                found.setdefault(key,{})[table]=(cells[:2],cells[2:])
            if n!=db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]:raise ValueError("count_mismatch")
            tables[table]=dict(state="ok",rows=n)
        attempts=[]
        for (kind,raw),where in sorted(found.items()):  # by ID; the database does not store the order of attempts
            row=dict(ref=hashlib.sha256(kind.encode()+b":"+raw).hexdigest()[:16],id=None,status=None,symbol=None,symbol_state=None,
                     action=None,requested_action=None,rejection_category=None,issue=None,outcome=None,training_eligible=False)
            try:
                if kind!="text":raise ValueError("id_format")
                rid=raw.decode();row["id"]=rid if safe_id(rid) else None
                if len(where)==2:raise ValueError("id_in_both_tables")
                if "decisions" in where:row.update(decision(db,rid,*where["decisions"],support))
                else:row.update(rejection(db,rid,where["rejected_decisions"][0]))
            except BAD as e:row["issue"]=code(e)
            row["status"]="id_conflict" if len(where)==2 else "saved" if "decisions" in where else "rejected"
            if row["status"]=="rejected":
                text,kind=where["rejected_decisions"][1]
                row["rejection_category"]=CATEGORY.get(text.decode(errors="replace"),"unrecognized") if kind=="text" else "unrecognized"
            attempts.append(row)
        count=lambda f:sum(map(f,attempts))
        conflicts=count(lambda x:x["status"]=="id_conflict");issues=count(lambda x:x["issue"] is not None)
        if len(attempts)!=sum(t["rows"] or 0 for t in tables.values())-conflicts:raise ValueError("count_mismatch")
        summary=dict(version=1,mode="fixture_attempts",tables=tables,support_missing=support,unique_attempts=len(attempts),
            saved=count(lambda x:x["status"]=="saved"),rejected=count(lambda x:x["status"]=="rejected"),id_conflicts=conflicts,
            with_issue=issues,saved_passes=count(lambda x:x["action"]=="pass"),eligible_for_market_training=0,
            complete=not issues and not support and all(t["state"]=="ok" for t in tables.values()),
            not_stored=["correction_link","attempt_order","repeat_count","fill","outcome"])
        return dict(summary=summary,attempts=attempts)
    finally:db.close()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("database");a=p.parse_args()
    try:report=collect(a.database)
    except (ValueError,OSError,sqlite3.Error) as e:
        print(canonical({"error":code(e)}));raise SystemExit(1)
    print(canonical(report));raise SystemExit(0 if report["summary"]["complete"] else 2)
```

### test_attempt_ledger.py

SHA-256 `110b591f786ca9ec6553bedfb9d2fb04917b096bc2e4d41d7cf875d5af42d50f`

```python
import ast,hashlib,json,os,sqlite3,subprocess,sys,tempfile,threading,unittest,urllib.error,urllib.request
from pathlib import Path
from unittest import mock
import attempt_ledger as al
from audit_ledger import audit
from integration_app import make
from mono_gate import canonical
from test_mono_gate import B,O,event
HERE=Path(__file__).parent
CANARY="СЕКРЕТ-канарейка sk-leak"
BAD={"schema":1,"action":"idea","style":"scalp","reason":CANARY,"needs":CANARY,"plan":None}
PLAN={"side":"long","trigger":CANARY,"cancel":"c","target":"t","minutes":"15"}
PASS={"schema":1,"action":"pass","style":"scalp","reason":CANARY,"needs":"","plan":None}

class Attempts(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/"a.sqlite"
        self.s=make(self.path,HERE);self.db=self.s.ledger.db
        t=threading.Thread(target=self.s.serve_forever,daemon=True);t.start()
        self.addCleanup(lambda:(self.s.shutdown(),self.s.server_close(),t.join(),self.s.ledger.close()))
        self.base=dict(localId="l",binding=B,origin=O,mono=0);self.sid=self.post("select",self.base)[1]["selection"]
    def post(self,kind,p):
        r=urllib.request.Request(f"http://127.0.0.1:{self.s.server_port}/api/bridge/{kind}",json.dumps(p).encode(),{"Content-Type":"application/json"})
        try:
            with urllib.request.urlopen(r,timeout=5) as x:return x.status,json.load(x)
        except urllib.error.HTTPError as e:return e.code,json.load(e)
    def decide(self,rid,fields,**kw):
        return self.post("decide",self.base|dict(selection=self.sid,requestId=rid,through=0,mono=80,client_acks={},transport="acknowledged",failedSequences=[],fields=fields)|kw)
    def sql(self,q,*a):
        with self.s.ledger.lock,self.db:self.db.execute(q,a)
    def four(self):
        """Two refusals, exact repeat of the first, corrected decision, pass."""
        first=self.decide("r1",BAD);self.assertEqual(first[0],409)
        self.assertEqual(self.decide("r2",PASS|{"reason":"  "})[0],409)
        self.assertEqual(self.decide("r1",BAD),first)
        _,a=self.post("observe",dict(localId="l",selection=self.sid,event=event(1,20)));self.token=a["token"]
        self.assertEqual(self.decide("c1",BAD|{"plan":PLAN},through=1,client_acks={"1":self.token})[0],200)
        self.assertEqual(self.decide("p1",PASS)[0],200)
    def rows(self):
        r=al.collect(self.path);return r["summary"],{x["id"]:x for x in r["attempts"]}
    def test_four_unique_attempts(self):
        self.four();s,r=self.rows()
        self.assertEqual((s["unique_attempts"],s["saved"],s["rejected"],s["saved_passes"],s["complete"]),(4,2,2,1,True))
        self.assertEqual({k:(x["status"],x["symbol"],x["action"],x["requested_action"],x["rejection_category"]) for k,x in r.items()},
            {"r1":("rejected",B["symbol"],None,"idea","card"),"r2":("rejected",B["symbol"],None,"pass","card"),
             "c1":("saved",B["symbol"],"idea",None,None),"p1":("saved",B["symbol"],"pass",None,None)})
        self.assertTrue(all(x["outcome"] is None and x["training_eligible"] is False for x in r.values()))
        self.assertIn("correction_link",s["not_stored"])
    def test_counts_match_source_and_audit(self):
        self.four();s,_=self.rows();a=audit(self.path)["summary"]
        for t in al.MAIN:self.assertEqual(s["tables"][t]["rows"],self.db.execute(f"SELECT count(*) FROM {t}").fetchone()[0])
        self.assertEqual((s["saved"],s["rejected"]),(a["decisions"],a["rejected_attempts"]))
    def test_repeat_read_writes_nothing(self):
        self.four();look=lambda:(sorted(os.listdir(self.tmp.name)),hashlib.sha256(self.path.read_bytes()).digest(),self.path.stat().st_mtime_ns)
        old=look();first=al.collect(self.path);self.assertEqual(first,al.collect(self.path));self.assertEqual(old,look())
        with self.assertRaises(FileNotFoundError):al.collect(self.path.with_name("none.sqlite"))
        self.assertEqual(old,look())
    def test_no_leak(self):
        self.four();self.sql("INSERT INTO rejected_decisions VALUES(?,?,?)",CANARY,CANARY,CANARY)
        self.sql("INSERT INTO rejected_decisions VALUES(?,?,?)",self.token,"{}",self.token)
        self.sql("UPDATE rejected_decisions SET error=? WHERE id='r1'",CANARY)
        out=canonical(al.collect(self.path));_,r=self.rows()
        for x in (CANARY,"канарейка","sk-leak",self.token,self.sid,B["tab"],"client_acks","origin","Причина"):self.assertNotIn(x,out)
        self.assertEqual(r["r1"]["rejection_category"],"unrecognized");self.assertEqual(len(al.collect(self.path)["attempts"]),6)
    def test_python_error_text_not_copied(self):
        self.four();raw=self.db.execute("SELECT request FROM decisions WHERE id='p1'").fetchone()[0]
        self.sql("UPDATE decisions SET request=? WHERE id='p1'",raw.replace('"client_acks":{}','"client_acks":{"sk-leak":"x"}'))
        self.assertNotIn("sk-leak",canonical(al.collect(self.path)));self.assertEqual(self.rows()[1]["p1"]["issue"],"unreadable")
    def test_id_in_both_tables(self):
        self.four();self.sql("INSERT INTO rejected_decisions SELECT 'p1',request,error FROM rejected_decisions WHERE id='r2'")
        s,r=self.rows();x=r["p1"]
        self.assertEqual((s["unique_attempts"],s["id_conflicts"],s["saved"],s["rejected"],s["saved_passes"],s["complete"]),(4,1,1,2,0,False))
        self.assertEqual((x["status"],x["issue"],x["symbol"],x["action"],x["rejection_category"]),("id_conflict","id_in_both_tables",None,None,None))
    def test_damaged_rows_stay_listed(self):
        self.four();cases=[("rejected_decisions","r1","request",v) for v in ("{",b"\xff","[]",'{"a": 1}',"["*200000,"{}")]
        cases+=[("decisions","p1",c,v) for c in ("request","result") for v in ("{",b"\xff","[]","{}","["*200000)]
        for table,rid,column,value in cases:
            with self.subTest(table=table,column=column,value=value[:9]):
                old=self.db.execute(f"SELECT {column} FROM {table} WHERE id=?",(rid,)).fetchone()[0]
                self.sql(f"UPDATE {table} SET {column}=? WHERE id=?",value,rid);s,r=self.rows()
                self.assertEqual((s["unique_attempts"],s["with_issue"],s["complete"]),(4,1,False))
                self.assertEqual([r[rid][k] for k in ("symbol","action","requested_action")],[None]*3);self.assertIsNotNone(r[rid]["issue"])
                self.sql(f"UPDATE {table} SET {column}=? WHERE id=?",old,rid)
        self.assertTrue(self.rows()[0]["complete"])
    def test_edited_result_and_moved_request(self):
        self.four();raw=self.db.execute("SELECT result FROM decisions WHERE id='p1'").fetchone()[0]
        self.sql("UPDATE decisions SET result=? WHERE id='p1'",raw.replace('"action":"pass"','"action":"idea"'))
        self.sql("UPDATE rejected_decisions SET id='moved' WHERE id='r1'");s,r=self.rows()
        self.assertEqual((r["p1"]["issue"],r["moved"]["issue"],s["saved_passes"]),("frozen_request_mismatch","id_mismatch",0))
    def test_null_and_blob_ids_are_separate_rows(self):
        self.four()
        for x in (None,None,b"r1"):self.sql("INSERT INTO rejected_decisions VALUES(?,'{}','x')",x)
        a=al.collect(self.path)["attempts"];self.assertEqual((len(a),len({x["ref"] for x in a})),(7,7))
        self.assertEqual(sum(x["issue"]=="id_format" for x in a),3)
    def test_old_base_without_table(self):
        self.four();self.sql("DROP TABLE rejected_decisions");s,_=self.rows()
        self.assertEqual((s["tables"]["rejected_decisions"],s["complete"],s["unique_attempts"]),({"state":"missing","rows":None},False,2))
        self.sql("CREATE TABLE rejected_decisions(id TEXT PRIMARY KEY,why TEXT)");s,_=self.rows()
        self.assertEqual(s["tables"]["rejected_decisions"]["state"],"unknown_schema")
        self.sql("DROP TABLE receipts");s,r=self.rows()
        self.assertEqual((s["support_missing"],r["p1"]["issue"]),(["receipts"],"support_table_missing"))
        self.sql("DROP TABLE decisions");s,_=self.rows();self.assertEqual((s["tables"]["decisions"]["state"],s["unique_attempts"]),("missing",0))
    def test_pair_of_refusal_needs_saved_choice(self):
        other=B|{"symbol":"OTHERUSDT"}
        self.assertEqual(self.decide("foreign",PASS,binding=other)[0],409)
        self.assertEqual(self.decide("early",BAD,selection=None,localId="never",transport="pending")[0],409)
        self.assertEqual(self.decide("pending",PASS,selection=None,localId="never",transport="pending")[0],200)
        _,r=self.rows();self.assertEqual({k:(x["symbol"],x["symbol_state"]) for k,x in r.items()},
            {"foreign":(None,"contradicted"),"early":(None,"unconfirmed"),"pending":(B["symbol"],"recorded")})
        self.assertEqual(r["foreign"]["rejection_category"],"selection")
    def test_writer_cannot_split_the_snapshot(self):
        self.four();real=al.audit_record;tried=[]
        def during(*a):
            w=sqlite3.connect(self.path,timeout=0)
            try:
                with w:w.execute("INSERT INTO rejected_decisions VALUES('late','{}','x')")
            except sqlite3.OperationalError as e:tried.append(str(e))
            finally:w.close()
            return real(*a)
        with mock.patch.object(al,"audit_record",during):s=al.collect(self.path)["summary"]
        self.assertEqual((s["unique_attempts"],tried),(4,["database is locked"]*2))
    def test_wal_and_foreign_files_refused(self):
        p=Path(self.tmp.name)/"w.sqlite";d=sqlite3.connect(p);d.execute("PRAGMA journal_mode=WAL");d.execute("CREATE TABLE x(a)");d.close()
        old=sorted(os.listdir(self.tmp.name))
        with self.assertRaisesRegex(ValueError,"wal_not_supported"):al.collect(p)
        self.assertEqual(old,sorted(os.listdir(self.tmp.name)));p.write_text("no")
        with self.assertRaisesRegex(ValueError,"not_sqlite"):al.collect(p)
    def test_cli_exit_codes(self):
        self.four();run=lambda p:subprocess.run([sys.executable,"-B",HERE/"attempt_ledger.py",p],capture_output=True)
        x=run(self.path);self.assertEqual((x.returncode,json.loads(x.stdout)),(0,al.collect(self.path)))
        self.sql("UPDATE rejected_decisions SET request='{' WHERE id='r1'");self.assertEqual(run(self.path).returncode,2)
        x=run(self.path.with_name("none"));self.assertEqual((x.returncode,x.stderr),(1,b""))
    def test_every_refusal_text_of_the_base_has_a_category(self):
        """New need() text in the refusal path must be classified on purpose."""
        texts=set()
        for file,names in {"integration_app.py":{"validate_card"},"mono_gate.py":{"decide","_selection","identity"},"link_m1.py":{"binding_source"}}.items():
            for f in ast.walk(ast.parse((HERE/file).read_text(encoding="utf-8"))):
                if isinstance(f,ast.FunctionDef) and f.name in names:
                    texts|={c.args[1].value for c in ast.walk(f) if isinstance(c,ast.Call) and getattr(c.func,"id","")=="need"}
        self.assertGreater(len(texts),20);self.assertEqual(texts-set(al.CATEGORY),{"Ключ занят другим решением"})  # never stored as refusal

if __name__=="__main__":unittest.main()
```
