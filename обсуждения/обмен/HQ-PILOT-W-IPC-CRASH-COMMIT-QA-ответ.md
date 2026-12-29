# HQ-PILOT-W-IPC-CRASH-COMMIT-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1261](https://github.com/myenotshop/Crypto/pull/1261), голова `3afa7487ed02979a9ec928af95aaa1127f906285`, main `279bd5a`.

## Итог

**PASS. Ответ потерян после сохранённого исхода: 15 прогонов из 15 без выдачи данных и без повторного GET.** В каждом прогоне исход `ready:http-200` уже лежал в SQLite, когда дочерний процесс получил настоящий `SIGKILL`. Клиент вернул ошибку `worker-closed`, публикаций 0. Запись об исходе после сбоя не изменилась.

**Главное ограничение:** по ошибке `worker-closed` нельзя понять, был ли запрос. Точно такую же ошибку клиент даёт, если процесс убит до сохранения исхода. Поэтому её надо читать как «результат неизвестен», а не как «попытки не было».

Для Стаса — если помощник упадёт, уже получив ответ, но не успев его передать, на график ничего не попадёт и второй запрос сам не уйдёт. Проверено на учебных данных внутри одной машины, без рынка.

Проверена W [`9cfe8b17bea1209b5ba5d7c7e70ff2a022820e77`](https://github.com/myenotshop/Crypto/tree/9cfe8b17bea1209b5ba5d7c7e70ff2a022820e77/screener/radar). Blob пяти файлов (W, V, T, U) совпали, файлы не менялись.

## Результаты

По 5 прогонов каждого вида, итого 35/35. Каждый прогон — новая временная БД, отдельные процессы Node и Python.

| Случай | На диске до сбоя | Байт у клиента | LF | Клиент A | Публикаций A | GET за время A | Новый владелец B, та же generation |
|---|---|---|---|---|---|---|---|
| Сбой до первого байта | seq 2 `ready:http-200` | 0 | 0 | `worker-closed` | 0 | 1 | +1 GET, получен ответ №2 |
| Сбой после всего JSON, до LF | seq 2 `ready:http-200` | 351 из 352 | 0 | `worker-closed` | 0 | 1 | +1 GET, получен ответ №2 |
| Сбой посреди большого кадра | seq 2 `ready:http-200` | 146176 из 252204 | 0 | `worker-closed` | 0 | 1 | +1 GET, получен ответ №2 |
| Для сравнения: сбой до commit | seq 1 `pending` | 0 | 0 | `worker-closed` | 0 | 1 | отказ `lost-owner-pending`, +0 GET |
| Контроль, обычный запуск | сбоя нет | 352 | 1 | ответ №1 | 1 | 1 | +1 GET, получен ответ №2 |
| Контроль с задержкой первого байта | сбоя нет, seq 2 `ready:http-200` при 0 байт | 352 | 1 | ответ №1 | 1 | 1 | +1 GET, получен ответ №2 |
| Контроль, большой кадр | сбоя нет | 252204 | 1 | ответ №1 | 1 | 1 | +1 GET, получен ответ №2 |

Номер ответа записан сервером в само тело, поэтому старый ответ нельзя принять за новый.

**Commit и недоставка раздельно**, прогон 1 «до LF». Начала digest:

| | seq 0 `ready` | seq 1 `pending` | seq 2 `ready:http-200` |
|---|---|---|---|
| До сбоя | `e88b526981c63de4` | `a03380599d99d73e` | `c863709519e27a32` |
| После сбоя и паузы | `e88b526981c63de4` | `a03380599d99d73e` | `c863709519e27a32` |

Клиент при этом получил 351 байт, LF нет, значения нет.

| Условие | Итог | Свидетельство |
|---|---|---|
| G0. Версии | PASS | blob `760f5bd1`, `1235bb73`, `d7fabbc2`, `e1df162a`, `c345de1d` |
| G1. Commit до сбоя | PASS 15/15 | `ready:http-200` прочитан из SQLite сторонним процессом, пока worker стоял в `write(1, …)` |
| G2. Настоящий сбой | PASS 15/15 | Node видит `signal=SIGKILL` у своего прямого потомка |
| G3. Байты | PASS 15/15 | счётчик на stdout; в 10 трассах из 10 прерванный `write` закончился `= ?` |
| G4. Нет доставки | PASS 15/15 | ошибка пришла через 0,12–1,17 с, раньше таймаута 4,5 с |
| G5. Нет автоповтора | PASS 15/15 | ждали 5 с от начала запроса: GET 1, процессов worker 1 |
| G6. Старый владелец закрыт | PASS 15/15 | `read` и `publish` дают `stale-context`, `setContext` — `invalid-context`; то же после успеха B, со свежим значением B |
| G7. Commit сохранён | PASS 15/15 | строки, seq и digest не изменились |
| G8. Новый владелец | PASS 15/15 | ровно +1 GET, ответ №2, на диске seq 4 `ready` |
| G9. Контроль | PASS 15/15 | с задержкой видно: исход на диске раньше первого байта, 5/5 |
| G10. Сравнение до commit | PASS 5/5 | ошибка та же, состояние на диске другое |
| G11. Чувствительность | PASS 4/4 | см. ниже |

## Как вызван сбой

- **До первого байта и до LF.** `python3 -u` пишет кадр двумя вызовами: сначала JSON, потом LF. `strace` задерживает вход в первый или второй `write` на 1 с. За это время стенд читает SQLite и посылает `SIGKILL`. Сигнал срабатывает, когда задержка кончается; сам `write` не выполняется.
- **Посреди кадра.** Без `strace`. Node приостановлен через `SIGSTOP`, канал заполняется, worker засыпает внутри `write`. Стенд убивает worker и возобновляет Node.

**Отличия от точного запуска W:** в `PATH` подставлен `python3`-посредник, который запускает настоящий Python, при задержке через `strace -D`. Worker остаётся прямым потомком Node. В потребителе `spawn` обёрнут счётчиком байт и кодов выхода; ошибок он не создаёт.

**Чувствительность стенда.** Четыре намеренно испорченные копии пойманы:

| Порча | Результат |
|---|---|
| Клиент сам повторяет запрос | FAIL G4, G5, G7, G8 |
| Клиент принимает кадр без LF | FAIL G4 |
| Старая возможность не закрывается | FAIL G4, G6, G8 |
| Исход не записан на диск | NOT RUN по G1 |

У первых трёх контроль проходит. Для последней контроль не запускался. В первой серии стенд зависал на двух копиях; я исправила потребителя и повторила всё целиком. Таблицы — по повторной серии, в первой основные случаи тоже дали 35/35.

## Что учесть при встраивании

1. `worker-closed` показывать как «результат неизвестен». Был ли исход, видно только в журнале T.
2. После такого сбоя T остаётся в `ready`: он знает про ответ, но не про то, что ответ не дошёл. Новый явный владелец сразу сделает второй GET. Если важен расход лимита, потерянную попытку надо считать потраченной.
3. Владелец после сбоя закрыт навсегда. Нового должен создавать явный шаг, а не обработчик ошибки.

## Границы

- **NOT RUN:** сбой самого Node; потеря питания; сбой между `COMMIT` и повторным чтением внутри T; второй запрос подряд у того же владельца; `time`; Windows; рынок, TLS, полный график.
- Канал между Node и Python на Linux — пара Unix-сокетов, так Node реализует `stdio: 'pipe'`. На анонимном pipe размер обрывка будет другим.
- Большой кадр взят ниже предела только ради обрыва. Сам предел размера и path не проверялись, это ваша часть.
- Критерии записаны после чтения `pipe_worker1260.py` и `pipe_client1260.cjs`, но до чтения V и T в этом запуске и до опыта. `pipe_test1260.cjs` и его журнал не открывала.
- W не исправлялась. Это не допуск к выпуску.
- Расход подписки отсюда не виден. Субагентов и платных действий не было.

## Воспроизведение

Python 3.13.18, Node 22.24.0, strace 6.8, Linux 6.18.44 x86-64, ext4, root. Вся серия с испорченными копиями заняла 36 с в четыре потока.

```
mkdir w h tr
for f in pipe_worker1260.py pipe_client1260.cjs loopback_body1258.py loopback_transport1256.py transport_authority1254.py; do
  git show 9cfe8b17bea1209b5ba5d7c7e70ff2a022820e77:screener/radar/$f > w/$f
done
# bench.py и consumer.cjs ниже сохранить в h/
printf '%s\n' control control_traced control_big before_byte partial_lf partial_mid before_commit |
  xargs -P 4 -I@ sh -c 'python3 -B h/bench.py w 5 @ tr > @.jsonl'
```

| Файл | SHA-256 |
|---|---|
| `bench.py` | `b715c269ff8fc47782285ce10c8a88ec769bf46a89804597c78d85461024dc1c` |
| `consumer.cjs` | `97c582cd82915f87935fca2e2dc177b0cd423aa0fbb22808bf0be9afabd16b78` |
| критерии | `820476cd51c687e2fb53a67ae989639e66e91d887d79e3fb6faf8327670bece3` |
| `run.jsonl`, полный лог 35 прогонов | `8a0d9eb5fda7c0690497ac976239a085422656782866b568d659491d2912a59a` |

<details><summary>Критерии, записанные до опыта</summary>

```
Критерии (закреплены до чтения V/T и до эксперимента; pipe_worker1260.py и pipe_client1260.cjs уже прочитаны)
G0 версии: W и её зависимости побайтно из 9cfe8b17, запускаются без правок
G1 стадия commit: ДО fault сторонний процесс читает из SQLite ready:http-200 нового seq; GET=1; worker ещё жив
G2 fault настоящий: SIGKILL дочернему python; Node видит закрытие с signal=SIGKILL; ошибок в Node не подставляем
G3 байты: вариант A - 0 байт stdout до смерти; вариант B - >0 байт и ни одного LF
G4 недоставка: Promise отклонён, значения нет, publish 0; причина - обрыв worker, а не таймаут
G5 нет автоповтора: после отказа и паузы GET по-прежнему 1, новых событий в SQLite нет, нового процесса worker нет
G6 старый владелец закрыт: read, publish, setContext отказывают; старое/частичное значение не публикуется
G7 commit отдельно от недоставки: строка исхода, seq и digest после fault те же, что до него
G8 новый явный владелец, та же generation: ровно +1 GET, новый payload (номер GET в теле), старый publish невозможен
G9 контроль без fault: в момент первого байта ответа исход уже на диске; один результат, publish 1, GET=1
G10 контраст: SIGKILL ДО commit даёт клиенту ту же ошибку, но на диске pending; новый владелец не делает GET
G11 чувствительность: намеренно испорченные копии ловятся
Если стадия не доказана в прогоне - NOT RUN, не PASS. Минимум 3 прогона каждого вида.
2026-12-29T08:12:17Z
```

</details>

<details><summary>Стенд bench.py</summary>

```python
# bench.py <каталог W> <N> <режимы> [каталог трасс]: SIGKILL worker после commit, до полного IPC-кадра. Только 127.0.0.1 и временные каталоги.
import sys,os,json,time,socket,signal,sqlite3,subprocess,tempfile,threading,select,hashlib
from pathlib import Path
W=os.path.abspath(sys.argv[1]); H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,W)
import transport_authority1254 as T
SHIM='''#!/bin/sh
# STAGE=k: задержать вход в k-й write() worker на DELAY; файлы W не меняются. Трассируемый python остаётся прямым потомком Node.
if [ -n "$STAGE" ]; then exec strace -D -qq -o "$TRACE" -e trace=write,sendto,pwrite64,fdatasync,unlink -e inject=write:delay_enter=$DELAY:when=$STAGE %s "$@"; fi
exec %s "$@"
'''%((os.path.realpath(sys.executable),)*2)
def rows(g):
    db=sqlite3.connect((g/"gate.sqlite").as_uri()+"?mode=ro",uri=True)
    try: return [dict(seq=s,kind=k,reason=r,digest=d[:16]) for s,k,r,d in db.execute("select seq,kind,reason,digest from events order by seq")]
    finally: db.close()
def sysc(pid):
    """(номер syscall, fd, длина, состояние) или None. x86-64: write = 1."""
    try:
        f=open(f"/proc/{pid}/syscall").read().split(); st=open(f"/proc/{pid}/stat").read().rsplit(")",1)[1].split()[0]
        return dict(nr=int(f[0]),fd=int(f[1],16),count=int(f[3],16),state=st) if len(f)>4 else None
    except (OSError,ValueError): return None
def until(f,t=3.0):
    end=time.monotonic()+t
    while time.monotonic()<end:
        v=f()
        if v: return v
        time.sleep(.002)
    return None
class Node:
    def __init__(s,g,port,env):
        s.p=subprocess.Popen(["node",H+"/consumer.cjs",W,str(g),str(port)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,env=env); s.b=b""
    def send(s,**m): s.p.stdin.write(json.dumps(m).encode()+b"\n"); s.p.stdin.flush()
    def get(s,t=8):
        end=time.monotonic()+t
        while b"\n" not in s.b:
            if not select.select([s.p.stdout],[],[],max(0,end-time.monotonic()))[0]: raise RuntimeError("consumer silent")
            x=os.read(s.p.stdout.fileno(),65536)
            if not x: raise RuntimeError("consumer died")
            s.b+=x
        l,s.b=s.b.split(b"\n",1); return json.loads(l)
    def ask(s,**m): s.send(**m); return s.get()
def case(mode,trace,i=0):
    fault=not mode.startswith("control"); big=mode in("partial_mid","control_big")
    with tempfile.TemporaryDirectory(prefix="ipc-") as t:
        t=Path(t); g=T.provision_synthetic(t/"g"); (t/"bin").mkdir(); sh=t/"bin/python3"; sh.write_text(SHIM); sh.chmod(0o755)
        env=dict(os.environ,PATH=f"{t}/bin:"+os.environ["PATH"],DELAY="700ms" if mode=="control_traced" else "1s")
        gets=[]; errs=[]; hold=threading.Event(); stop=threading.Event(); srv=socket.create_server(("127.0.0.1",0)); srv.settimeout(.05)
        if mode not in("before_commit","partial_mid"): hold.set()
        def serve():
            while not stop.is_set():
                try: c,_=srv.accept()
                except TimeoutError: continue
                try:
                    with c:
                        c.settimeout(3); q=b""
                        while b"\r\n\r\n" not in q:
                            x=c.recv(1024)
                            if not x: raise ValueError("no request")
                            q+=x
                        gets.append(q.split(b"\r\n")[0].decode()); n=len(gets)
                        if n==1: hold.wait(3)
                        body=json.dumps([[n,"100","105","99","102"]]+[[i,"100.123456"] for i in range(9500 if big else 0)],separators=(",",":")).encode()
                        c.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: %d\r\nConnection: close\r\n\r\n"%len(body)+body)
                except OSError as e:
                    if mode!="before_commit": errs.append(repr(e))   # там клиент убит до ответа, обрыв ожидаем
                except Exception as e: errs.append(repr(e))
        th=threading.Thread(target=serve); th.start(); r=dict(mode=mode,rows_before=rows(g)); j={}; N=None
        try:
            N=Node(g,srv.getsockname()[1],env); stage={"before_byte":"1","control_traced":"1","partial_lf":"2"}.get(mode,"")
            tr=str(trace/f"{mode}-{i+1}.strace") if trace else str(t/"tr"); pid=N.ask(op="open",name="A",stage=stage,trace=tr)["pid"]
            t0=time.monotonic(); N.send(op="read",name="A")
            # ---- стадия: наблюдение снаружи, до помехи
            if mode=="before_commit": ok=until(lambda:len(gets)==1)
            elif mode=="partial_mid":
                until(lambda:len(gets)==1); os.kill(N.p.pid,signal.SIGSTOP)
                until(lambda:open(f"/proc/{N.p.pid}/stat").read().rsplit(")",1)[1].split()[0]=="T"); hold.set(); prev=None
                def blocked():                                       # write() начат и спит: сокет полон, читатель остановлен
                    a=sysc(pid)
                    if not(a and a["nr"]==1 and a["fd"]==1 and a["state"]=="S"): return False
                    time.sleep(.03); return sysc(pid)==a
                ok=until(blocked)
            elif stage: ok=until(lambda:(lambda a:a and a["nr"]==1 and a["fd"]==1 and a["state"]=="t" and (stage=="1" or a["count"]==1))(sysc(pid)))
            else: ok=True
            r["stage"]=dict(reached=bool(ok),worker=sysc(pid) if mode not in("control","control_big") else None,gets=len(gets)); at=r["stage"]["rows"]=rows(g)
            if stage: s=N.ask(op="stat"); r["stage"]["bytes_seen"]=s["kids"][0]["bytes"]; r["stage"]["lf_seen"]=s["kids"][0]["lf"]
            # ---- помеха
            if fault:
                os.kill(pid,signal.SIGKILL)
                if mode=="partial_mid":
                    until(lambda:sysc(pid) is None); os.kill(N.p.pid,signal.SIGCONT)
            r["A"]=N.get(); hold.set()
            if fault:
                r["A_probe"]=N.ask(op="probe",name="A")
                time.sleep(max(0,5.0-(time.monotonic()-t0)))          # дольше WAIT_MS=4500: поздний повтор тоже виден
            s=N.ask(op="stat"); r["A_child"]=s["kids"][0]; r["A_published"]=list(s["published"]); r["A_workers"]=len(s["kids"]); r["A_gets"]=len(gets); r["A_rows"]=rows(g)
            # ---- новый явный владелец, та же generation
            N.ask(op="open",name="B"); r["B"]=N.ask(op="read",name="B"); r["B_gets"]=len(gets); r["B_rows"]=rows(g)
            if fault: r["A_probe_after_B"]=N.ask(op="probe",name="A",**{"with":"B"})
            r["published_all"]=N.ask(op="stat")["published"]; N.send(op="end"); N.p.wait(5)
            st=r["stage"]; last=lambda x:(x[-1]["seq"],x[-1]["kind"],x[-1]["reason"]); A,B,k=r["A"],r["B"],r["A_child"]
            stale=lambda p:p["read"].get("error")==p["publish"].get("error")=="stale-context" and p["setContext"].get("error")=="invalid-context"
            committed=last(at)==(2,"ready","http-200")
            if mode in("before_byte","partial_lf","partial_mid"):
                j["G1_stage"]=st["reached"] and st["gets"]==1 and committed
                j["G2_sigkill"]=k["exit"]=={"code":None,"signal":"SIGKILL"} and k["pid"]==pid
                j["G3_bytes"]=k["lf"]==0 and (k["bytes"]==0 if mode=="before_byte" else 0<k["bytes"]<st["worker"]["count"] if mode=="partial_mid" else k["bytes"]>0 and k["bytes"]==st["bytes_seen"])
                j["G4_undelivered"]=A.get("value") is None and A["error"]=="worker-closed" and A["ms"]<4500 and r["A_published"]==[]
                j["G5_no_retry"]=r["A_gets"]==1 and r["A_workers"]==1
                j["G6_old_closed"]=stale(r["A_probe"]) and stale(r["A_probe_after_B"])
                j["G7_commit_kept"]=r["A_rows"]==at
                j["G8_new_owner"]=r["B_gets"]==2 and (B.get("value") or {}).get("get_no")==2 and [x["get_no"] for x in r["published_all"]]==[2] and r["B_rows"][:3]==at and last(r["B_rows"])==(4,"ready","http-200")
            elif mode=="before_commit":
                j["G1_stage"]=st["reached"] and last(at)==(1,"pending","before-dispatch")
                j["G10_same_error"]=A["error"]=="worker-closed" and k["bytes"]==0 and r["A_published"]==[] and k["exit"]["signal"]=="SIGKILL" and r["A_gets"]==1 and r["A_rows"]==at
                j["G10_new_owner_refused"]=r["B_gets"]==1 and B["error"].startswith("no-packet:unknown:lost-owner-pending") and r["published_all"]==[] and last(r["B_rows"])[1]=="unknown"
            else:
                j["G9_control"]=(A.get("value") or {}).get("get_no")==1 and [x["get_no"] for x in r["A_published"]]==[1] and r["A_gets"]==1 and k["lf"]==1 and last(r["A_rows"])==(2,"ready","http-200")
                if mode=="control_traced": j["G9_disk_before_byte"]=st["reached"] and committed and st["bytes_seen"]==0
                j["stand_sees_second_get"]=r["B_gets"]==2 and B["value"]["get_no"]==2
            j["stand"]=not errs
        except Exception as e: errs.append(repr(e)); j["stand"]=False
        finally:
            stop.set(); hold.set(); th.join(5); srv.close()
            if N and N.p.poll() is None: os.kill(N.p.pid,signal.SIGCONT); N.p.kill()
        r["errors"]=errs; r["checks"]=j; r["verdict"]="PASS" if j and all(j.values()) else "NOT RUN" if j.get("G1_stage") is False else "FAIL"
        return r
if __name__=="__main__":
    trace=Path(sys.argv[4]).absolute() if len(sys.argv)>4 else None; bad=0
    for m in sys.argv[3].split(","):
        for i in range(int(sys.argv[2])):
            r=case(m,trace,i); bad+=r["verdict"]!="PASS"; print(json.dumps(r,ensure_ascii=False),flush=True)
            print(m,i+1,r["verdict"],[k for k,v in r["checks"].items() if not v],r["errors"],file=sys.stderr)
    sys.exit(bad>0)
```

</details>

<details><summary>Потребитель consumer.cjs</summary>

```js
'use strict';
// consumer.cjs <каталог W> <gate> <port>: потребитель. Клиент W не меняется; spawn обёрнут только пассивным наблюдателем.
const cp=require('node:child_process'),path=require('node:path'),crypto=require('node:crypto');
const [,,dir,gate,port]=process.argv, real=cp.spawn, kids=[];
cp.spawn=(...a)=>{const c=real(...a),k={pid:c.pid,bytes:0,lf:0,chunks:0,exit:null},h=crypto.createHash('sha256');kids.push(k);
  c.stdout.on('data',b=>{k.bytes+=b.length;k.chunks++;h.update(b);for(const x of b)if(x===10)k.lf++});
  c.on('exit',(code,signal)=>{k.exit={code,signal}});
  c.on('close',()=>{k.closed=true;k.sha256=h.digest('hex')});return c};
const {PipeOwner}=require(path.join(dir,'pipe_client1260.cjs'));
const o={},out=x=>process.stdout.write(JSON.stringify(x)+'\n'),tr=async f=>{try{return {value:await f()}}catch(e){return {error:e.message}}};
const EP='klines?symbol=SYNUSDT&interval=1m&limit=151', published=[];
const brief=v=>v&&v[0]?{get_no:v[0][0],rows:v.length}:v;
require('node:readline').createInterface({input:process.stdin}).on('line',async l=>{
  const m=JSON.parse(l),n=m.name;
  if(m.op==='open'){process.env.STAGE=m.stage||'';process.env.TRACE=m.trace||'';const owner=new PipeOwner(gate,Number(port));o[n]={owner,cap:owner.setContext(7,'SYNUSDT')};out({pid:kids.at(-1).pid})}
  if(m.op==='read'){const t=Date.now(),r=await tr(()=>o[n].cap.read(EP));let pub=null;
    if('value' in r)pub=await tr(()=>o[n].cap.publish(r.value,v=>{published.push(brief(v));return true}));
    o[n].last=r.value;out({value:brief(r.value),error:r.error,publish:pub,ms:Date.now()-t})}
  if(m.op==='probe'){ // старая возможность после отказа, в том числе с чужим свежим значением
    const v=o[m.with]?.last??[['old']];
    out({read:await tr(()=>Promise.race([o[n].cap.read(EP),new Promise((_,j)=>setTimeout(j,400,Error('hung')))])),publish:await tr(()=>o[n].cap.publish(v,x=>{published.push(brief(x));return true})),setContext:(await tr(()=>{o[n].owner.setContext(7,'SYNUSDT');return true}))})}
  if(m.op==='stat')out({kids,published});
  if(m.op==='end'){for(const k in o)o[k].owner.close();process.exit(0)}
});
```

</details>

<details><summary>Полный лог run.jsonl (gzip + base64, распаковка: base64 -d | gunzip)</summary>

```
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
```

</details>
