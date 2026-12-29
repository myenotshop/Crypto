# HQ-PILOT-V-BODY-DATA-BOUND-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1259](https://github.com/myenotshop/Crypto/pull/1259), голова `5679cacf76dad5654c0701eb6320d46294e214be`, main `03eeca231a6ec717b2e3bea5979d816d3256616b`.

## Итог

**PASS. При реальном отказе записи исхода V не выдаёт пакет и не повторяет запрос: 10 прогонов из 10.** Ответ 200 и весь body уже прочитаны, SQLite вернул `SQLITE_IOERR_WRITE` (778, `disk I/O error`), ОС вернула `EFBIG`. На диске остался `pending`. Новый процесс получил отказ без callback и без GET.

В пяти из этих прогонов сбой пришёлся на середину записи самой БД: одна страница уже изменена, вторая отклонена, откат тоже не удался, остался горячий журнал. Новый процесс восстановил БД по журналу и не принял исход за сохранённый. В №1256 этот случай был NOT RUN.

Для Стаса — если диск откажет в момент сохранения уже полученного ответа, данные на график не попадут и второй запрос сам не уйдёт. Проверено на учебном ответе внутри одной машины, без рынка.

Проверена V [`fc90a3a5edb0d7178994f68bbf996fedb090233e`](https://github.com/myenotshop/Crypto/tree/fc90a3a5edb0d7178994f68bbf996fedb090233e/screener/radar). Blob трёх заданных файлов совпали, файлы не менялись.

## Результаты

По 5 прогонов каждого вида, итого 30/30. Каждый прогон — новая временная БД. A, B и C — отдельные процессы. «Длинная» БД заранее заполнена синтетическими циклами до 7 страниц.

| Случай | GET за время A | Callback A | Итог A | Последняя запись после A | Новый процесс B | GET всего |
|---|---|---|---|---|---|---|
| Отказ на странице БД, после body (длинная БД) | 1 | 1 | отказ, пакета нет | `pending` | отказ `lost-owner-pending`, callback 0 | 1 |
| Отказ на rollback-журнале, после body (короткая БД) | 1 | 1 | отказ, пакета нет | `pending` | отказ `lost-owner-pending`, callback 0 | 1 |
| Отказ до отправки, короткая БД | 0 | 0 | отказ, пакета нет | `ready`, `pending` не записан | обычная попытка, 1 пакет | 2 |
| Отказ до отправки, длинная БД | 0 | 0 | отказ, пакета нет | `ready` после отката по журналу | обычная попытка, 1 пакет | 2 |
| Контроль без отказа, чистая короткая БД | 1 | 1 | **1 пакет** | `ready:http-200` | обычная попытка, 1 пакет | 2 |
| Контроль без отказа, длинная БД | 1 | 1 | **1 пакет** | `ready:http-200` | обычная попытка, 1 пакет | 2 |

В случаях «до отправки» первый GET делает B, второй — C. В контроле второй GET делает B: это новая явная попытка, и она показывает, что лишний запрос стенд заметил бы.

| Условие | Итог | Свидетельство |
|---|---|---|
| F0. Версии | PASS | blob `d7fabbc2`, `e1df162a`, `c345de1d` |
| F1. Ошибка SQLite и ОС | PASS 10/10 | `SQLITE_IOERR_WRITE`; `EFBIG` виден в отдельной трассе каждого варианта |
| F2. Стадия | PASS 10/10 | `pending` на диске в момент GET; 58 из 58 байт body вычитаны; JSON разобран до отказа |
| F3. Нет исхода | PASS 10/10 | число записей не выросло (86 → 86, 2 → 2) |
| F4. Нет пакета и допуска | PASS 10/10 | `packet=None`, `for_current_guard` отвечает `guard-handoff-refused` |
| F5. Барьер цел | PASS 10/10 | `pending:before-dispatch`, `integrity_check` = `ok` |
| F6. Новый процесс | PASS 10/10 | B и C: callback 0, GET 0; B записал `unknown:lost-owner-pending`. В самом A после снятия предела повтор тоже отказан |
| F7. Контроль | PASS 10/10 | `ready:http-200` прочитан с диска до возврата пакета |
| F8. Отказ до отправки | PASS 10/10 | GET 0, причина `authority-db-error:not-dispatched` |

## Как вызван отказ

Стенд снаружи, через `prlimit(2)`, уменьшает процессу A допустимый размер файла (`RLIMIT_FSIZE`). Происходит это после того, как ядро подтвердило доставку всего body и очередь чтения A опустела, но до закрытия соединения. Дальше отказывает сама ОС. Исключения в Python не подставляются: обёртка `W` только считает вызовы и записывает причину. Процессы запущены без единой привилегии ядра (`CapEff=0`), диск не заполнялся.

Трасса отказа на странице БД, сокращена:

```
sendto(socket) = 61 · recvfrom = 148 · recvfrom = 0        # запрос, весь ответ, EOF
pwrite64(gate.sqlite-journal …) · fdatasync = 0            # журнал отката записан
pwrite64(gate.sqlite, 4096, 0) = 4096                      # страница 1 уже изменена
pwrite64(gate.sqlite, 4096, 24576) = -1 EFBIG              # страница 7 отклонена
pwrite64(gate.sqlite, 4096, 24576) = -1 EFBIG              # откат тоже отклонён
```

После отказа в файле БД отличалась страница 1. На копии штатное восстановление SQLite вернуло все страницы байт в байт к состоянию `pending`, 5/5. Во втором варианте отказ пришёл на журнале (`pwrite64 … 4700 = -1 EFBIG`), страницы БД не тронуты.

**Чувствительность стенда.** Три намеренно испорченные копии пойманы на обоих вариантах отказа, контроль у них проходит: V отдаёт пакет при отказе → FAIL F4; T сбрасывает `pending` → FAIL F6; T глотает ошибку записи → FAIL F1, F2, F4.

## Что учесть при встраивании

1. Причина отказа выглядит как `authority-db-error:synthetic-json-for-existing-guard`, а `observed_status` равен 200. Допуск определять только по `outcome_committed` и `packet`, не по статусу и не поиском подстроки в причине.
2. `Attempt` не передаёт код SQLite. Стадию по окончанию причины различить можно, а вид ошибки диска — нет. На безопасность не влияет, для диагностики пригодится.
3. Верный ответ теряется, а T остаётся в `unknown` до внешнего решения. Безопасно, но стоит доступности.

## Границы

- **NOT RUN:** настоящий `ENOSPC`; отказ `fdatasync`; отказ удаления журнала, то есть самой точки фиксации; завершение процесса или питания посреди записи; Windows; сетевые диски; другие режимы журнала; `klines` и `time` подряд; полный график, рынок, TLS.
- Помеха ставится после чтения всех байт body, но до EOF. Раньше EOF V всё равно не считает ответ полным, запись исхода идёт после него.
- Предел действует на процесс, поэтому у B и C его не было с самого начала.
- Критерии записаны до чтения кода V. Ваш `loopback_body_test1258.py` не открывала и не запускала. Свой ответ №1256 и отчёт о 33 проверках V в `задачи.md` прочитала до написания стенда.
- V не исправлялась. Это не допуск к выпуску.
- Расход подписки отсюда не виден. Опираюсь на запрос и решение Стаса от 29.12. Субагентов не было.

## Воспроизведение

Python 3.13.18, SQLite 3.55.0, Linux 6.18.44, ext4. 30 прогонов заняли около 14 с. Нужны `setpriv`, для трассы ещё `strace` и `pgrep`.

```
mkdir t h
for f in loopback_body1258 loopback_transport1256 transport_authority1254; do
  git show fc90a3a5edb0d7178994f68bbf996fedb090233e:screener/radar/$f.py > t/$f.py
done
# стенд ниже сохранить как h/vq.py
P="setpriv --bounding-set=-all --inh-caps=-all"
$P python3 -B h/vq.py "$PWD/t" run 5 page,commit,before,before_seeded,control,control_seeded > run.jsonl
$P python3 -B h/vq.py "$PWD/t" trace page "$PWD/tr.txt"
```

SHA-256: стенд `2a628a7cc96380a89d4b1f3c4b1d64891436d767d064af56c6016a9b9ddd6de5`, критерии `562811ca1a116bc17edb80112fb37ce75f649eed5862467bab7d1c36df4cfeb7`, журнал `a01ba10eedda001292fcb6a5fe980140e2c196d676c812309e50beee5dcf43dc` (не приложен).

<details><summary>Критерии, записанные до чтения V</summary>

```
Критерии (закреплены до чтения кода V, её тестов и выводов)
F0 версии трёх файлов V совпадают с заданными blob
F1 отказ порождён самим SQLite/ОС (код ошибки sqlite, не raise в Python, не mock)
F2 стадия: сервер принял 1 GET и отдал полный body; клиент прочитал его целиком ДО отказа; барьер до отправки записан успешно
F3 при отказе нет подтверждённого outcome в журнале
F4 при отказе нет пакета и допуска к графику
F5 незавершённый барьер сохранён на диске, база целая (integrity_check)
F6 новый процесс после снятия помехи, явная попытка: 0 новых GET, 0 callback, нет пакета
F7 контроль на чистой БД: 1 GET, outcome зафиксирован, ровно один пакет после фиксации
F8 отличие: та же помеха до отправки -> 0 GET (отдельный прогон)
2026-12-29T07:58:16Z
```

</details>

<details><summary>Стенд vq.py</summary>

```python
# vq.py <dir with V,U,T> run|child ... : отказ записи SQLite после полного body. Только 127.0.0.1 и временные каталоги.
import sys,os,json,time,socket,struct,fcntl,termios,shutil,sqlite3,resource,subprocess,tempfile,threading
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import transport_authority1254 as T, loopback_body1258 as V
ME=os.path.abspath(__file__); INF=resource.RLIM_INFINITY
BODY=b'[[1799999940000,"100","105","99","102","1",1799999999999]]'
HEAD=b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: %d\r\nConnection: close\r\n\r\n"%len(BODY)

# ---------- клиент: отдельный процесс, исключений не подставляет, только записывает причину
class W(T.Authority):
    calls=0; cause=None; disk=None
    def run_synthetic(self,send,**k):
        def counted(): self.calls+=1; return send()
        try: o=super().run_synthetic(counted,**k)
        except T.Denied as e:
            c=e.__cause__; self.cause=c and [type(c).__name__,getattr(c,"sqlite_errorname",None),getattr(c,"sqlite_errorcode",None),str(c)]
            raise
        db=sqlite3.connect(self.db_path.as_uri()+"?mode=ro",uri=True)   # что на диске ДО того, как V вернёт пакет
        try: self.disk=db.execute("select kind,reason from events order by seq desc limit 1").fetchone()
        except sqlite3.Error as e: self.disk=["error",str(e)]
        db.close()
        return o
def child(g,port,rounds):
    a=W(g); it=V.Intent(7,"SYNUSDT","1m","klines")
    for i in range(rounds):
        if i: sys.stdin.readline()
        a.cause=a.disk=None; r=V.acquire_fixture(a,it,port,deadline_s=4)
        try: guard=len(V.for_current_guard(r.packet,it))
        except ValueError as e: guard=str(e)
        print(json.dumps(dict(status=r.observed_status,committed=r.outcome_committed,packet=r.packet is not None,
          body_ok=bool(r.packet and r.packet.body==BODY),reason=r.reason,guard=guard,callbacks=a.calls,cause=a.cause,disk_before_return=a.disk)),flush=True)

# ---------- стенд
def view(g,journal=True):
    """Снимок копии файлов: оригинал не открываем и не восстанавливаем."""
    with tempfile.TemporaryDirectory(prefix="vq-snap-") as d:
        for n in ("gate.sqlite","gate.sqlite-journal"):
            if (g/n).exists() and (journal or n=="gate.sqlite"): shutil.copy(g/n,d)
        db=sqlite3.connect(d+"/gate.sqlite")
        try: return dict(rows=db.execute("select count(*) from events").fetchone()[0],
              last=db.execute("select kind||':'||reason from events order by seq desc limit 1").fetchone()[0],
              integrity=db.execute("pragma integrity_check").fetchone()[0])
        except sqlite3.Error as e: return dict(error=str(e))
        finally: db.close()
def pages(g):
    b=(g/"gate.sqlite").read_bytes(); return [b[i:i+4096] for i in range(0,len(b),4096)]
def recovered(g):
    """Копия db+journal, штатное восстановление SQLite при чтении; возвращает страницы."""
    with tempfile.TemporaryDirectory(prefix="vq-rec-") as d:
        for n in ("gate.sqlite","gate.sqlite-journal"): shutil.copy(g/n,d)
        db=sqlite3.connect(d+"/gate.sqlite"); db.execute("select count(*) from events").fetchone(); db.close(); return pages(Path(d))
def files(g): return {p.name:p.stat().st_size for p in sorted(g.iterdir()) if p.name!="owner.lock"}
def soft(pid): return resource.prlimit(pid,resource.RLIMIT_FSIZE)[0]
def limit(pid,n): resource.prlimit(pid,resource.RLIMIT_FSIZE,(n,INF)); return soft(pid)
def rxq(cport,sport):
    for l in open("/proc/net/tcp").read().splitlines()[1:]:
        f=l.split()
        if f[1].endswith(":%04X"%cport) and f[2].endswith(":%04X"%sport): return int(f[4].split(":")[1],16)
def spawn(g,port,rounds=1,fsize=None,trace=None):
    cmd=(["strace","-f","-y","-o",trace,"-e","trace=openat,connect,sendto,recvfrom,pwrite64,write,fsync,fdatasync,unlink,ftruncate"] if trace else [])+[sys.executable,"-B",ME,sys.argv[1],"child",str(g),str(port),str(rounds)]
    return subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,
        preexec_fn=(lambda:resource.setrlimit(resource.RLIMIT_FSIZE,(fsize,INF))) if fsize is not None else None)
def case(mode,trace=None):
    with tempfile.TemporaryDirectory(prefix="vq-") as t:
        g=T.provision_synthetic(Path(t)/"g"); seeded=mode in("page","control_seeded","before_seeded")
        if seeded:                                   # длинный журнал: последняя страница БД дальше размера rollback-журнала
            a=T.Authority(g)
            while (g/"gate.sqlite").stat().st_size<7*4096: a.run_synthetic(lambda:T.Observation(200,headers_complete=True))
        size=(g/"gate.sqlite").stat().st_size
        lim={"page":size-4096,"commit":4700,"before":0,"before_seeded":size-4096}.get(mode)
        r=dict(mode=mode,db_size=size,limit=lim); srv=socket.create_server(("127.0.0.1",0)); srv.settimeout(.05)
        port=srv.getsockname()[1]; gets=[]; errs=[]; stop=threading.Event(); box={}
        def serve():
            while not stop.is_set():
                try: c,peer=srv.accept()
                except TimeoutError: continue
                try:
                    with c:
                        c.settimeout(5); q=b""
                        while b"\r\n\r\n" not in q:
                            p=c.recv(1024)
                            if not p: raise ValueError("no request")
                            q+=p
                        gets.append(q.split(b"\r\n")[0].decode())
                        if len(gets)==1:
                            pid=box["pid"](); r["at_get"]=dict(view(g),soft=soft(pid)); box["pages"]=pages(g)
                        c.sendall(HEAD+BODY); end=time.monotonic()+2
                        while True:                  # ядро: всё подтверждено и приложение вычитало очередь до нуля
                            out=struct.unpack("i",fcntl.ioctl(c,termios.TIOCOUTQ,b"\0"*4))[0]; q=rxq(peer[1],port)
                            if out==0 and q==0: break
                            if time.monotonic()>end: raise RuntimeError(f"body not drained {out} {q}")
                            time.sleep(.001)
                        if len(gets)==1:
                            r["drained"]=dict(body_bytes=len(BODY),unacked=out,client_rx_queue=q,db=view(g)["last"])
                            if mode in("page","commit"): r["soft_after"]=limit(pid,lim)   # помеха извне, prlimit(2)
                        # закрытие = EOF: только теперь capture() может вернуть body
                except Exception as e: errs.append(repr(e))
        A=None; th=threading.Thread(target=serve)
        box["pid"]=lambda: int(subprocess.run(["pgrep","-P",str(box["p"].pid)],stdout=subprocess.PIPE,text=True).stdout) if trace else box["p"].pid
        try:
            A=spawn(g,port,2 if mode in("page","commit") else 1,lim if mode.startswith("before") else None,trace); box["p"]=A; th.start()
            r["A"]=json.loads(A.stdout.readline()); r["gets_A"]=len(gets)
            r["files_after_A"]=files(g); r["db_after_A"]=view(g)
            if "gate.sqlite-journal" in r["files_after_A"]: 
                if "pages" in box:           # какие страницы файла БД реально успели измениться и возвращает ли их журнал
                    r["torn_pages"]=[i+1 for i,(x,y) in enumerate(zip(box["pages"],pages(g))) if x!=y]
                    r["recovery_restores_exactly"]=recovered(g)==box["pages"]
            if mode in("page","commit"):
                pid=box["pid"](); r["soft_lifted"]=limit(pid,INF)==INF
                A.stdin.write("\n"); A.stdin.flush(); r["A_again"]=json.loads(A.stdout.readline())
            A.communicate(timeout=20)
            for k in "BC":
                if k=="C" and mode.startswith("control"): break
                p=box["p"]=spawn(g,port); r[k]=json.loads(p.communicate(timeout=20)[0]); r["gets_"+k]=len(gets); r["db_after_"+k]=view(g); r["files_after_"+k]=files(g)
            time.sleep(.15)
        finally: stop.set(); th.join(5); srv.close()
        r["gets_total"]=len(gets); r["errors"]=errs; r["pass"]=judge(mode,r); return r
def judge(m,r):
    A=r["A"]; no=lambda x:not x["packet"] and not x["committed"] and x["guard"]=="guard-handoff-refused"; j={"stand":not r["errors"]}
    if m in("page","commit"):
        j["F1_sqlite_error"]=bool(A["cause"]) and str(A["cause"][1]).startswith(("SQLITE_IOERR","SQLITE_FULL"))
        j["F2_stage"]=(r["at_get"]["last"]=="pending:before-dispatch" and r["at_get"]["soft"]==INF and r["drained"]["client_rx_queue"]==0
            and r["gets_A"]==1 and A["callbacks"]==1 and A["status"]==200 and A["reason"].endswith(":synthetic-json-for-existing-guard"))
        j["F3_no_outcome"]=r["db_after_A"].get("rows")==r["at_get"]["rows"]; j["F4_no_packet"]=no(A) and no(r["A_again"])
        j["F5_barrier"]=r["db_after_A"].get("last")=="pending:before-dispatch" and r["db_after_A"].get("integrity")=="ok"
        j["F6_new_process"]=all(no(r[k]) and r[k]["callbacks"]==0 for k in "BC") and r["gets_total"]==1 and r["db_after_C"].get("integrity")=="ok"
        if m=="page": j["hot_journal"]="gate.sqlite-journal" in r["files_after_A"] and "gate.sqlite-journal" not in r["files_after_B"] and bool(r["torn_pages"]) and r["recovery_restores_exactly"]
    elif m.startswith("control"):
        j["F7_control"]=(r["gets_A"]==1 and A["packet"] and A["body_ok"] and A["committed"] and A["callbacks"]==1 and A["guard"]==len(BODY)
            and A["disk_before_return"]==["ready","http-200"] and r["db_after_A"]["last"]=="ready:http-200" and r["db_after_A"]["rows"]==r["at_get"]["rows"]+1)
        j["stand_sees_second_get"]=r["gets_total"]==2
    else:
        j["F8_before_dispatch"]=r["gets_A"]==0 and A["callbacks"]==0 and no(A) and A["reason"].endswith(":not-dispatched") and bool(A["cause"]) and r["db_after_A"]["last"].startswith("ready")
        j["after_lift_one_normal_get"]=r["B"]["packet"] and r["gets_total"]==2
    return j
if __name__=="__main__":
    if sys.argv[2]=="child": child(sys.argv[3],int(sys.argv[4]),int(sys.argv[5])); sys.exit()
    if sys.argv[2]=="trace": print(json.dumps(case(sys.argv[3],sys.argv[4]))); sys.exit()
    n=int(sys.argv[3]); bad=0
    for m in sys.argv[4].split(","):
        for i in range(n):
            r=case(m); ok=all(r["pass"].values()); bad+=not ok; print(json.dumps(r,ensure_ascii=False)); print(f"{m} {i+1}/{n} {'PASS' if ok else 'FAIL '+str([k for k,v in r['pass'].items() if not v])}",file=sys.stderr)
    sys.exit(bad>0)
```

</details>
