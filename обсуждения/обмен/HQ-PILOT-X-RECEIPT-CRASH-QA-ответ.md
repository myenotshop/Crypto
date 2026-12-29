# HQ-PILOT-X-RECEIPT-CRASH-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1263](https://github.com/myenotshop/Crypto/pull/1263), голова `748a878523fb922f4336f1d24ff845e120a06405`, main `685749e`.

## Итог

**PASS. После настоящего `SIGKILL` процесса Node старый снимок ни разу не вернулся как текущий: 30 прогонов из 30.** Новая сессия открывается с пустым графиком и сама GET не делает. Контроль без сбоя 5/5.

- **Сбой во время запроса, 20/20.** Обновление закрыто до явного подтверждения. Подтверждение пишет `unresolved_on_restart` с пометкой «неизвестно, а не „GET не было“». Дальше решает T: при `ready` идёт новая попытка с новыми данными, иначе отказ без GET.
- **Сбой после сохранённого `validated_candidate`, 10/10.** Кандидат остался только записью в журнале, на экран не попал.

**Главное ограничение:** `validated_candidate` не означает «показано». После сбоя до показа журнал receipt устроен так же, как после обычной доставки: те же шесть событий. Новая сессия о потере не сообщает и подтверждения не просит. Учебную отметку «увидел график» по этой записи ставить нельзя.

Для Стаса — если программа упадёт посреди загрузки, после перезапуска она не выдаст старый график за новый и не скажет, что запроса не было. Но по её журналу пока нельзя узнать, успел ли человек увидеть график. Проверено на учебных данных внутри одной машины, без рынка.

Проверена X [`c1a4d4160ec7f09877be7065919f6018b71b51c5`](https://github.com/myenotshop/Crypto/tree/c1a4d4160ec7f09877be7065919f6018b71b51c5/screener/radar). Шесть файлов X/W/V/U/T и HTML совпали по хешам до и после, не менялись.

## Результаты

По 5 прогонов на случай, у каждого свои временные базы. Внутри случая все 5 дали одну и ту же последовательность событий.

| Случай | Receipt в момент сбоя | T до сбоя → после конца worker | GET до сбоя | Явный refresh новой сессии |
|---|---|---|---|---|
| K1. Ждали `time`, сервер потом ответил | seq 2 `read_intent/time` | seq 1 `pending` → seq 2 `ready:http-200` | 1 | +2 GET, новая попытка |
| K2. Ждали `klines`, сервер молчал | seq 4 `read_intent/klines` | seq 3 `pending` → seq 4 `unknown:transport-opaque` | 2 | отказ дважды, +0 GET |
| K3. Как K2, затем отдельно убит свой worker | seq 4 `read_intent/klines` | seq 3 `pending` → без изменений | 2 | отказ дважды, +0 GET, T стал `unknown:lost-owner-pending` |
| K4. Новая сессия при живом старом worker | seq 2 `read_intent/time` | seq 1 `pending` → seq 2 `ready:http-200` | 1 | сначала `queue-timeout`, +0 GET; когда worker закончил, +2 GET |
| V1. COMMIT прошёл, повторного чтения ещё нет | seq 6 `validated_candidate` | seq 4 `ready` → без изменений | 2 | +2 GET, новая попытка |
| V2. Повторное чтение прошло, view не присвоен | seq 6 `validated_candidate` | seq 4 `ready` → без изменений | 2 | +2 GET, новая попытка |
| C. Обычная доставка и закрытие | seq 6 `validated_candidate` | seq 4 `ready` → без изменений | 2 | +2 GET, новая попытка |

«Новая попытка» — другой id, цена закрытия 103 вместо 102, время сервера на минуту позже, другой хеш кандидата.

| Условие | Итог | Свидетельство |
|---|---|---|
| G0. Версии | PASS 35/35 | `94e3463a`, `1235bb73`, `760f5bd1`, `d7fabbc2`, `c345de1d`, `e1df162a`, HTML `ca1cd119` |
| G1. Стадия до сигнала | PASS 30/30 | GET на сокете, receipt и T прочитаны другим процессом; для V ещё метка изнутри Node. Для C стадия не требуется |
| G2. Настоящая смерть | PASS 30/30 | родитель видит код −9 (`SIGKILL`), PID исчез, возврата результата в выводе нет |
| G3. Записи | PASS 30/30 | смерть Node ничего не дописала ни в receipt, ни в T |
| G4. Новая сессия | PASS 35/35 | `snapshot=null` до и после `setContext`; за 1,5 с (в K4 до подтверждения) 0 GET и 0 строк |
| G5. Подтверждение | PASS 20/20 | раньше него `historical-delivery-unresolved`; оно даёт ровно одну строку, 0 GET, T не меняет |
| G6. Решение T | PASS 35/35 | таблица выше |
| G7. Недоставка отдельно от записи | PASS 10/10 | строка `validated_candidate` цела, возврата не было |
| G8. Формулировка | PASS 35/35 | старая попытка нигде не названа невыполненной |
| G9. Контроль | PASS 5/5 | снимок возвращён, после закрытия и открытия `null` |
| G10. Чувствительность | PASS 5/5 | см. ниже |

**Worker не умирает вместе с Node.** После `SIGKILL` он был жив во всех 30 прогонах. Без дела он вышел за 6–11 мс. В K2 дождался своего срока, около 2 с, и сам записал `unknown`. В K1 дописал в T `ready`, хотя получать ответ было уже некому.

## Как вызван сбой

- **K1–K4 — без вмешательства в Node.** Стенд удерживает настоящий GET на 127.0.0.1, читает обе базы и посылает `SIGKILL` только процессу Node.
- **V1, V2 — с остановкой на стадии.** Файл X тот же; `node -r hook.cjs` оборачивает системную функцию и останавливает процесс. V1 ждёт после шестого `COMMIT`, V2 — в `Object.freeze` готового view. Это единственное отличие от точного запуска X, результаты вызовов не меняются.

**Чувствительность стенда.** Пять намеренно испорченных копий пойманы, по одному прогону каждого случая:

| Порча | Где поймана |
|---|---|
| Снят запрет при неразобранной истории | K1–K3 FAIL по G5; K4 NOT RUN, его стадия не наступила |
| После открытия кандидат из журнала показан как текущий | C, V1, V2 FAIL по G4 |
| Подтверждение и обновление идут сами | все семь FAIL по G4 |
| Потерянная попытка записана как «GET не было» | K1–K4 FAIL по G5, G8 |
| T считает `pending` готовым | K3 FAIL по G6 |

## Что учесть при встраивании

1. **Показ — отдельное событие.** Если нужна отметка «показано», её надо писать после отрисовки. Нынешний receipt этого не утверждает, и комментарий в X говорит то же.
2. **`read_intent` не равен GET.** При отказе T каждое нажатие добавляет `started`, `read_intent/time` и `failed_unknown_delivery`, а GET 0. Запись осторожная, но считать по ней расход лимита нельзя. Факт допуска смотреть в T.
3. **Подтверждение не завершает старый запрос.** Старый worker может ещё ждать ответа. Новая сессия тогда получает `queue-timeout` примерно через секунду.
4. **После K2 и K3 график сам не вернётся.** T остаётся в `unknown`, шага восстановления в проверенных файлах нет. Это безопасно, но экрану нужно понятное объяснение.
5. После подтверждения `view.state` остаётся `historical_delivery_unresolved` до следующего `refresh` или `setContext`. Снимка там нет, мешает только подпись.

## Границы

- **NOT RUN:** сбой между записью `read_intent` и отправкой GET; сбой внутри самого `COMMIT`; сбой после присвоения view; ответ на `klines` после смерти Node; потеря питания; Windows; рынок, TLS, экран.
- Критерии отправлены в GitHub до стенда и опыта: [коммит `e617d16`](https://github.com/myenotshop/Crypto/commit/e617d1681e7e355b52562a378f7ca90bd3369c4d). К этому времени я прочитала X, W, V, U, T и `graph_session_test1262.cjs` с журналом. Новую проверку последней записи не искала и не открывала.
- До чистовой серии был один пробный проход, 7/7. После него стенд стал читать T сразу после смерти Node и в V1, V2. Критерии не менялись.
- X не исправлялась. Это не допуск к выпуску.
- Расход подписки отсюда не виден. Субагентов и платных действий не было.

## Воспроизведение

Node 22.24.0 (SQLite 3.54.1), Python 3.13.18 (SQLite 3.55.0), Linux 6.18.44 x86-64, ext4. Серия заняла 19 с в четыре потока.

```
mkdir x h m
git archive c1a4d4160ec7f09877be7065919f6018b71b51c5 screener/radar | tar -x -C x
node x/screener/radar/chart-fixture1160.cjs x/screener/radar html
# bench.py, host.cjs, hook.cjs, mutants.py ниже сохранить в h/
printf '%s\n' C K1 K2 K3 K4 V1 V2 |
  xargs -P 4 -I@ sh -c 'python3 -B h/bench.py x/screener/radar html/Enot-SYNTHETIC.html 5 @ > run_@.jsonl'
python3 -B h/mutants.py x/screener/radar m
for m in m/*; do python3 -B h/bench.py $m html/Enot-SYNTHETIC.html 1 C,K1,K2,K3,K4,V1,V2; done > mutants.jsonl
```

| Файл | SHA-256 |
|---|---|
| `bench.py` | `d9bcd37e4ed39d8497120cd23259bf85e8d77a861bbbf579309eb3b2f94ef680` |
| `host.cjs` | `7b356f1f1e492945042ed32ab088a81fc4f5cfdfba23e552e4d54591c77d2e9a` |
| `hook.cjs` | `8a31b932476ca125477e2c5ab0638c8182c42a6d246a145d46804b10261bbb77` |
| `mutants.py` | `3d17bc01e7206102638cd952cced51829a155e2b3c7367d7b03bc37a7e635dd6` |
| критерии | `df143c65b4e1c3a42414f6e9f45726d8799f802d2bac2df2551bcdb80db533b7` |
| `run.jsonl`, полный лог 35 прогонов | `59c09e4aa007dd8868191ac8d6e099041242776ed9a6f13aa1a52c7676937c15` |
| `mutants.jsonl`, лог испорченных копий | `4a1b9982164bd8ae5ba260e6707ec6d5475b5ab6567405f6da4cd0f88b458c2b` |

<details><summary>Критерии, записанные до опыта</summary>

```
Критерии HQ-PILOT-X-RECEIPT-CRASH-QA. Записаны после чтения X/W/V/U/T и graph_session_test1262.cjs, до написания стенда и до любого запуска опыта.
Случаи, по 5 повторов, каждый с новыми временными базами, реальный 127.0.0.1:
 K1 receipt read_intent/time, GET time получен сервером и удержан; SIGKILL Node; затем сервер отвечает осиротевшему worker
 K2 receipt read_intent/klines, GET klines удержан; SIGKILL Node; сервер молчит до собственного срока worker
 K3 как K2, но после смерти Node отдельным SIGKILL убит и свой worker
 K4 как K1, но новая сессия открывается, пока старый worker ещё жив и ждёт ответа
 V1 validated_candidate: COMMIT вернулся, до повторного чтения внутри X; SIGKILL Node
 V2 validated_candidate: повторное чтение внутри X прошло, до присвоения view; SIGKILL Node
 C  контроль: обычная доставка, штатный close, новая сессия
G0 версии: blob шести файлов и SHA-256 HTML совпадают до и после серии; файлы X/W/V/U/T не правятся
G1 стадия доказана ДО сигнала снаружи: счёт GET на сокете; последняя строка receipt прочитана другим процессом; T прочитан отдельно; для V ещё метка изнутри Node и отсутствие метки возврата. Не доказана - NOT RUN, не PASS
G2 смерть настоящая: родитель видит signal=SIGKILL, PID исчез; судьба worker записана отдельно и не предполагается
G3 смерть Node ничего не дописала в receipt; T записан до сигнала, после смерти Node и после конца worker
G4 новая сессия, та же generation: view.snapshot=null до и после setContext; за 1,5 с наблюдения (K4: до подтверждения) 0 GET и 0 новых строк receipt
G5 K*: refresh до подтверждения отклонён historical-delivery-unresolved, 0 GET, 0 строк; acknowledgeUnknowns дописывает ровно одну строку unresolved_on_restart/delivery_unknown_not_no_get той же попытке; view=null, 0 GET, T не изменён
G6 K*: явный refresh после подтверждения. T pending/unknown или замок занят: отказ, 0 GET, view=null. T ready: ровно +2 GET, новый attempt id, новые цены и serverTime, другой хеш
G7 V*: недоставка (метки возврата нет) отдельно от сохранённой строки; новая сессия не показывает кандидата; подтверждать нечего, лишних строк нет; явный refresh даёт только новую попытку, как в G6
G8 старая попытка нигде не названа невыполненной: нет failed_no_candidate/superseded и нет слов о том, что GET не было
G9 контроль C: view=current_synthetic возвращён, 2 GET; после close и открытия snapshot=null, 0 GET
G10 чувствительность: намеренно испорченные копии X дают FAIL
Отдельно, без порога: отличается ли запись V1/V2 от записи доставленного снимка C.
Время записи: 2026-12-29T08:25:37Z
```

</details>

<details><summary>Стенд bench.py</summary>

```python
# bench.py <каталог X> <HTML> <N> <случаи>: SIGKILL процесса Node вокруг границ receipt. Только 127.0.0.1, временные базы и свои процессы.
import sys,os,json,time,socket,signal,sqlite3,subprocess,tempfile,threading,select,hashlib
from pathlib import Path
D=os.path.abspath(sys.argv[1]); HTML=os.path.abspath(sys.argv[2]); H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D)
import transport_authority1254 as T
FILES="graph_session1262.cjs pipe_client1260.cjs pipe_worker1260.py loopback_body1258.py loopback_transport1256.py transport_authority1254.py".split()
STEP=60000; NOW=1798531590000
def blob(f):
    b=open(f"{D}/{f}","rb").read(); return hashlib.sha1(b"blob %d\0"%len(b)+b).hexdigest()
def versions(): return {**{f:blob(f)[:12] for f in FILES},"html":hashlib.sha256(open(HTML,"rb").read()).hexdigest()[:12]}
def ro(p,q):
    db=sqlite3.connect(Path(p).as_uri()+"?mode=ro",uri=True)
    try: return [list(r) for r in db.execute(q)]
    finally: db.close()
def http(o):
    b=json.dumps(o).encode(); return b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: %d\r\nConnection: close\r\n\r\n"%len(b)+b
def t_(n): return http({"serverTime":NOW+n*STEP})
def k_(n):
    base=(NOW+n*STEP)//STEP*STEP
    return http([[base-(7-i)*STEP,str(100+n),str(105+n),str(99+n),str(102+n),"1",base-(7-i)*STEP+STEP-1] for i in range(8)])
def alive(pid):
    try: return open(f"/proc/{pid}/stat").read().rsplit(")",1)[1].split()[0] not in "ZX"
    except (FileNotFoundError,ProcessLookupError): return False
def kids(pid):
    r=[]
    for t in os.listdir(f"/proc/{pid}/task"): r+=open(f"/proc/{pid}/task/{t}/children").read().split()
    return [int(x) for x in r]
def until(f,t=5.0):
    end=time.monotonic()+t
    while time.monotonic()<end:
        v=f()
        if v: return v
        time.sleep(.003)
    return None
class Node:
    def __init__(s,args,env=None,pre=()):
        s.p=subprocess.Popen(["node","--no-warnings",*pre,H+"/host.cjs",D,*args],stdin=subprocess.PIPE,stdout=subprocess.PIPE,env=dict(os.environ,**(env or {}))); s.b=b""
    def send(s,op): s.p.stdin.write(op.encode()+b"\n"); s.p.stdin.flush()
    def pending(s): return bool(select.select([s.p.stdout],[],[],0)[0])
    def get(s,t=8):
        end=time.monotonic()+t
        while b"\n" not in s.b:
            if not select.select([s.p.stdout],[],[],max(0,end-time.monotonic()))[0]: raise RuntimeError("host silent")
            x=os.read(s.p.stdout.fileno(),65536)
            if not x: raise RuntimeError("host died")
            s.b+=x
        l,s.b=s.b.split(b"\n",1); return json.loads(l)
    def ask(s,op): s.send(op); return s.get()
def case(mode):
    K=mode[0]=="K"; V=mode[0]=="V"; j={}; errs=[]; gets=[]; r=dict(case=mode,versions=versions())
    with tempfile.TemporaryDirectory(prefix="xcrash-") as t:
        t=Path(t); g=T.provision_synthetic(t/"gate"); rec=t/"receipt.sqlite"
        subprocess.run(["node","--no-warnings","-e","require(process.argv[1]).provisionReceipt(process.argv[2])",D+"/graph_session1262.cjs",str(rec)],check=True)
        R=lambda:ro(rec,"select seq,attempt,generation,symbol,event,detail from receipts order by seq")
        G=lambda:[[s,k,why,d[:12]] for s,k,why,d in ro(g/"gate.sqlite","select seq,kind,reason,digest from events order by seq")]
        plan={"K1":[t_(0),t_(1),k_(1)],"K4":[t_(0),t_(1),k_(1)],"K2":[t_(0),k_(0)],"K3":[t_(0),k_(0)]}.get(mode,[t_(0),k_(0),t_(1),k_(1)])
        holdat={"K1":1,"K4":1,"K2":2,"K3":2}.get(mode,0); go=threading.Event(); stop=threading.Event(); srv=socket.create_server(("127.0.0.1",0)); srv.settimeout(.05)
        def one(c):
            try:
                with c:
                    c.settimeout(6); q=b""
                    while b"\r\n\r\n" not in q:
                        x=c.recv(1024)
                        if not x: raise ValueError("no request")
                        q+=x
                    # строка receipt читается здесь, пока Node ждёт ответа на этот GET
                    gets.append(dict(line=q.split(b"\r\n")[0].decode(),receipt=R()[-1][4:],ms=round((time.monotonic()-t0)*1000))); n=len(gets)
                    if n>len(plan): return
                    if n==holdat:
                        go.wait(6)
                        if mode in("K2","K3"): return          # сервер так и не ответил
                    c.sendall(plan[n-1])
            except Exception as e: errs.append(f"server:{e!r}")
        def serve():
            while not stop.is_set():
                try: c,_=srv.accept()
                except TimeoutError: continue
                threading.Thread(target=one,args=(c,),daemon=True).start()
        t0=time.monotonic(); th=threading.Thread(target=serve); th.start(); args=[str(rec),str(g),str(srv.getsockname()[1]),HTML]; A=B=None; worker=None; ev=r["steps"]=[]
        def log(name,receipt=True,gate=True,**x):
            e=dict(step=name,ms=round((time.monotonic()-t0)*1000),gets=len(gets),**x)
            if receipt: e["receipt"]=[z[4:] if i else z for i,z in enumerate(R())]; e["_r"]=R()
            if gate: e["T"]=G()
            ev.append(e); return e
        try:
            stage=t/"stage"; A=Node(args,dict(HOOK=mode,STAGE_FILE=str(stage)) if V else None,("-r",H+"/hook.cjs") if V else ())
            A.ask("open"); worker=kids(A.p.pid); assert len(worker)==1; worker=worker[0]; r["pids"]=dict(node=A.p.pid,worker=worker); A.ask("ctx"); A.send("refresh")
            if mode=="C":
                a=A.get(); s0=log("delivered",answer=a); A.ask("close"); r["exitA"]=A.p.wait(5); until(lambda:not alive(worker)); dead=log("closed",worker_alive=alive(worker))
                j["G1_stage"]=True; old=s0["_r"][0][1]
                j["G9_control"]=a["returned"]=="current_synthetic" and a["view"]["snapshot"]["attempt"]==old and a["view"]["snapshot"]["lastClose"]==102 and len(gets)==2 and s0["_r"][-1][4]=="validated_candidate" and r["exitA"]==0
            else:
                # ---- стадия, наблюдение снаружи до сигнала
                ok=until(lambda:stage.exists() and stage.read_text()==mode) if V else until(lambda:len(gets)==holdat)
                s0=log("stage",node_alive=alive(A.p.pid),worker_alive=alive(worker),hook=stage.read_text() if stage.exists() else None,returned=A.pending()); last=s0["_r"][-1][4:]; old=s0["_r"][0][1]
                j["G1_stage"]=bool(ok) and s0["node_alive"] and s0["worker_alive"] and not s0["returned"] and (
                    s0["gets"]==2 and last[0]=="validated_candidate" and s0["T"][-1][:2]==[4,"ready"] if V else
                    s0["gets"]==holdat and last==["read_intent","time" if holdat==1 else "klines"] and s0["T"][-1][:2]==[holdat*2-1,"pending"])
                # ---- помеха: SIGKILL только Node
                os.kill(A.p.pid,signal.SIGKILL); r["exitA"]=A.p.wait(5); r["tailA"]=A.p.stdout.read().decode()
                n1=log("node_dead",node_alive=alive(A.p.pid),worker_alive=alive(worker))
                j["G2_sigkill"]=r["exitA"]==-signal.SIGKILL and not n1["node_alive"] and not os.path.exists(f"/proc/{A.p.pid}") and r["tailA"]=="" and A.b==b""
                if mode=="K1": go.set()
                if mode=="K3": os.kill(worker,signal.SIGKILL)
                if mode!="K4":
                    gone=until(lambda:not alive(worker)); go.set(); dead=log("worker_dead",worker_alive=alive(worker)); assert gone
                    want={"K1":[2,"ready","http-200"],"K2":[4,"unknown","transport-opaque"],"K3":[3,"pending","before-dispatch"]}.get(mode,[4,"ready","http-200"])
                    j["G3_records"]=n1["_r"]==s0["_r"]==dead["_r"] and n1["T"]==s0["T"] and dead["T"][-1][:3]==want
                else: dead=n1; j["G3_records"]=n1["_r"]==s0["_r"] and n1["T"]==s0["T"]
            # ---- новая сессия, та же generation
            base=len(gets); B=Node(args); o=B.ask("open"); c=B.ask("ctx")
            if mode!="K4": time.sleep(1.5)
            w=B.ask("view"); s1=log("reopened",views=[o["view"],c["view"],w["view"]],errors=[o["error"],c["error"]])
            j["G4_reopen"]=s1["errors"]==[None,None] and all(v["snapshot"] is None and v["state"]=="no_current_snapshot" for v in s1["views"]) and s1["gets"]==base and s1["_r"]==dead["_r"] and s1["T"]==dead["T"]
            if K:
                p=B.ask("refresh"); s2=log("refresh_before_ack",answer=p)
                q=B.ask("ack"); s3=log("acknowledged",answer=q); x=s2["_r"][0]
                j["G5_ack"]=p["error"]=="historical-delivery-unresolved" and p["view"]["snapshot"] is None and s2["gets"]==base and s2["_r"]==s1["_r"] and q["error"] is None and q["view"]["snapshot"] is None and s3["gets"]==base and s3["T"]==s1["T"] and s3["_r"][:-1]==s2["_r"] and s3["_r"][-1]==[len(s2["_r"])+1,old,x[2],x[3],"unresolved_on_restart","delivery_unknown_not_no_get"]
            elif V:
                q=B.ask("ack"); s3=log("acknowledged",answer=q)
                j["G7_undelivered"]=r["tailA"]=="" and q["error"] is None and q["view"]["snapshot"] is None and s3["_r"]==s1["_r"]==s0["_r"] and s3["gets"]==base
            else: s3=s1
            f=B.ask("refresh"); s4=log("refresh",answer=f,old_worker_alive=alive(worker))
            def refused(f,s,prev,why): return f["error"]==why and f["returned"] is None and f["view"]["snapshot"] is None and s["gets"]==prev["gets"]
            def fresh(f,s,prev):
                n=f["view"]["snapshot"]; new=s["_r"][len(prev["_r"]):]
                return bool(n) and f["returned"]=="current_synthetic" and s["gets"]==prev["gets"]+2 and n["attempt"]!=old and {z[1] for z in new}=={n["attempt"]} and len(new)==6 and new[-1][4]=="validated_candidate" and new[-1][5] not in [z[5] for z in prev["_r"]] and (n["lastClose"],n["serverTime"],n["lastOpen"])==(103,NOW+STEP,(NOW//STEP)*STEP)
            if mode in("K2","K3"):
                f2=B.ask("refresh"); s5=log("refresh_again",answer=f2); why="transport-opaque" if mode=="K2" else "lost-owner-pending"
                j["G6_gate"]=all(refused(a,s,s3,f"no-packet:unknown:{why}:not-dispatched") for a,s in((f,s4),(f2,s5))) and s5["T"][-1][1]=="unknown"
            elif mode=="K4":
                if not(s4["old_worker_alive"] and s4["T"]==s0["T"]): j["G1_stage"]=False
                go.set(); until(lambda:not alive(worker)); s5=log("worker_dead",worker_alive=alive(worker)); f2=B.ask("refresh"); s6=log("refresh_again",answer=f2)
                j["G6_gate"]=refused(f,s4,s3,"no-packet:queue-timeout:not-dispatched") and not s5["worker_alive"] and s5["T"][-1][:3]==[2,"ready","http-200"] and s5["gets"]==s4["gets"] and s5["_r"]==s4["_r"] and fresh(f2,s6,s5)
            else: j["G6_gate"]=fresh(f,s4,s3)
            B.ask("close"); B.p.wait(5); end=R(); mine=[z[4:] for z in end if z[1]==old]; r["old_attempt_final"]=mine
            j["G8_wording"]=not any(z[0] in("failed_no_candidate","superseded") or "no_get" in z[1].replace("not_no_get","") for z in mine) and (not K or mine[-1]==["unresolved_on_restart","delivery_unknown_not_no_get"])
            j["stand"]=not errs and len(gets)<=len(plan) and all(x["line"]=="GET /fixture HTTP/1.1" for x in gets)
        except Exception as e: errs.append(repr(e)); j["stand"]=False
        finally:
            go.set(); stop.set(); th.join(5); srv.close()
            for n in(A,B):
                if n and n.p.poll() is None: n.p.kill(); n.p.wait()
            if worker: until(lambda:not alive(worker),3)
        j["G0_versions"]=versions()==r["versions"]
        for e in ev: e.pop("_r",None)
        r["get_log"]=gets; r["errors"]=errs; r["checks"]=j; r["verdict"]="NOT RUN" if j.get("G1_stage") is False else "PASS" if all(j.values()) else "FAIL"
        return r
if __name__=="__main__":
    bad=0
    for m in sys.argv[4].split(","):
        for i in range(int(sys.argv[3])):
            r=case(m); r["run"]=i+1; bad+=r["verdict"]!="PASS"; print(json.dumps(r,ensure_ascii=False,separators=(",",":")),flush=True)
            print(m,i+1,r["verdict"],[k for k,v in r["checks"].items() if not v],r["errors"],file=sys.stderr)
    sys.exit(bad>0)
```

</details>

<details><summary>Процесс Node host.cjs</summary>

```js
'use strict';
// host.cjs <каталог X> <receipt> <gate> <port> <html>: один процесс Node с точным GraphSession, команды построчно.
const fs=require('node:fs'),path=require('node:path');const [,,dir,receipt,gate,port,html]=process.argv;
const {GraphSession}=require(path.join(dir,'graph_session1262.cjs'));let s;
const out=x=>fs.writeSync(1,JSON.stringify(x)+'\n');
const view=()=>{const v=s.view;return {state:v.state,snapshot:v.snapshot&&{attempt:v.snapshot.attempt,serverTime:v.snapshot.serverTime,rows:v.snapshot.rows.length,lastOpen:v.snapshot.rows.at(-1)[0],lastClose:v.snapshot.rows.at(-1)[4]}}};
const ops={open:()=>{s=new GraphSession({receipt,gate,port:Number(port),html})},ctx:()=>s.setContext(5,'SYNUSDT'),view:()=>{},refresh:()=>s.refresh(),ack:()=>s.acknowledgeUnknowns(),close:()=>s.close()};
require('node:readline').createInterface({input:process.stdin}).on('line',async op=>{
 let error=null,returned=null;try{const r=await ops[op]();if(op==='refresh')returned=r.state}catch(e){error=e.message}
 out({op,error,returned,view:s?view():null});if(op==='close')process.exit(0)});
```

</details>

<details><summary>Остановка на стадии hook.cjs</summary>

```js
'use strict';
// node -r hook.cjs: только остановка на стадии; файл X не меняется, результаты вызовов те же.
// V1: 6-й COMMIT журнала receipt вернулся (started, 2 intent, 2 delivered, validated_candidate).
// V2: X после повторного чтения строит объект view, но ещё не присвоил его.
const fs=require('node:fs'),{DatabaseSync}=require('node:sqlite'),{HOOK,STAGE_FILE}=process.env;
const stop=()=>{const fd=fs.openSync(STAGE_FILE,'wx');fs.writeSync(fd,HOOK);fs.closeSync(fd);Atomics.wait(new Int32Array(new SharedArrayBuffer(4)),0,0)};
if(HOOK==='V1'){const exec=DatabaseSync.prototype.exec;let n=0;DatabaseSync.prototype.exec=function(q){const r=exec.call(this,q);if(q==='COMMIT'&&++n===6)stop();return r}}
if(HOOK==='V2'){const freeze=Object.freeze;Object.freeze=o=>{const r=freeze(o);if(o&&o.state==='current_synthetic')stop();return r}}
```

</details>

<details><summary>Испорченные копии mutants.py</summary>

```python
# mutants.py <каталог X> <куда>: намеренно испорченные копии для проверки чувствительности стенда.
import sys,shutil
from pathlib import Path
src,dst=map(Path,sys.argv[1:]); X="graph_session1262.cjs"; A="transport_authority1254.py"
M={
"M1_no_block":[(X,"if(outstanding){","if(false){"),(X,"if(event==='started'&&","if(false&&")],
"M2_restore_view":[(X,"catch(e){this.#receipt.close();throw e}\n }","catch(e){this.#receipt.close();throw e}\n  const l=this.history().at(-1);if(l&&l.phase===4)this.#view=Object.freeze({state:'current_synthetic',source:'synthetic_loopback',context:null,snapshot:{attempt:l.id,serverTime:0,rows:[[0,0,0,0,0]]}});\n }")],
"M3_auto_refresh":[(X,"interval:'1m'}));\n }","interval:'1m'}));\n  if(this.history().length){this.acknowledgeUnknowns();this.refresh().catch(()=>{})}\n }")],
"M4_says_no_get":[(X,"this.#receipt.add(a,'unresolved_on_restart','delivery_unknown_not_no_get')","this.#receipt.add(a,'failed_no_candidate','no_get')")],
"M5_pending_is_ready":[(A,'self._append(db,s,"unknown",0,"lost-owner-pending",did,lid)\n                raise Denied("unknown:lost-owner-pending")','s=self._append(db,s,"ready",0,"http-200",did,lid)')],
}
for n,ed in M.items():
    d=dst/n; shutil.copytree(src,d)
    for f,a,b in ed:
        t=(d/f).read_text(); assert t.count(a)==1,(n,a,t.count(a)); (d/f).write_text(t.replace(a,b))
```

</details>

<details><summary>Полный лог run.jsonl (gzip + base64, распаковка: base64 -d | gunzip)</summary>

```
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
e5T0djGNaQWP2vJAl7Z92H8BjvEU4i3GAgA=
```

</details>

<details><summary>Полный лог mutants.jsonl (gzip + base64, распаковка: base64 -d | gunzip)</summary>

```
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
```

</details>
