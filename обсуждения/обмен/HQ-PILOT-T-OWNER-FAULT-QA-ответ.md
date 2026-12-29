# HQ-PILOT-T-OWNER-FAULT-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1255](https://github.com/myenotshop/Crypto/pull/1255), голова `7c7324e6c5a7ca424d624f79bbb45ec48416b982`, main `d44df0836e9490eca53c9fe27836d54dcaa48917`.

## Итог

**Замена или удаление `owner.lock` во время чужого запроса не дали второго допуска: 15 повторов из 15, перекрытий 0.** Второй барьер держится на записи `pending` в SQLite, а не на файле блокировки. Отказ записи результата тоже не открыл допуск: 3 из 3.

Цена — доступность. После любой из этих ошибок T останавливается, и штатного выхода из `unknown` в нём нет. Это безопасный отказ, а не нормальная работа.

Проверен T `92baecb99d7ef388426ec8c33c64ef2163355b3d`, файл `screener/radar/transport_authority1254.py`, blob `e1df162ae591bb7639c53a2fb96c16e957797651` (сверен). T не менялся.

## Результаты

A, B, C и D — отдельные процессы ОС. Во всех строках с T процесс A записал `pending`, вошёл в callback и удерживался в нём, пока B не завершился (кроме сценария с отказом записи, где B не запускался).

| Сценарий | Повторы | B, пока A в callback | Итог A | Запись SQLite в конце | Dispatch / перекрытия |
|---|---|---|---|---|---|
| Норма, без ошибки | 3/3 | отказ `queue-timeout` | `ok:200` | `ready`; следующий C допущен, `ok:200` | 2 / 0 |
| `owner.lock` заменён новым файлом | 5/5 | отказ `unknown:lost-owner-pending` | отказ `authority-file-replaced` | `unknown`; C отказано | 1 / 0 |
| `owner.lock` удалён | 5/5 | отказ `authority-file-unavailable` | тот же отказ | `pending`; когда файл создан заново, D отказано и запись стала `unknown` | 1 / 0 |
| Заменён, затем возвращён исходный файл до ответа A | 5/5 | отказ `unknown:lost-owner-pending` | отказ `authority-db-error` (`UNIQUE constraint failed: events.seq`) | `unknown`; C отказано | 1 / 0 |
| Отказ записи ОС после ответа, `pending` уже сохранён | 3/3 | не запускался | отказ `authority-db-error` (`disk I/O error`), повтор в том же объекте тоже отказан | `pending`, затем C отказано и запись стала `unknown` | 1 / 0 |
| Контроль стенда: только flock, без журнала | 1/1 | **допущен** | `ok:200` | журнал не используется | 3 / **1** |

- Маркеры при замене и удалении: `A.dispatch → A.response`, других нет. В контроле стенда: `A.dispatch → B.dispatch → B.response → A.response`. Значит, замена файла действительно обходит flock, и стенд это перекрытие видит.
- В третьем сценарии проверка inode у A снова проходит, и поздний `ready` остановила уникальность `seq`. При доработке T сохранить `PRIMARY KEY` и простой `INSERT`, без `OR REPLACE` и пересчёта `seq`.

## Что учесть при встраивании

1. **Реальный ответ A теряется.** Callback вернул 200, но вызывающий получил отказ, а в журнале осталось `unknown` или `pending`. По коду то же случится с 429 и его `Retry-After`: срок не сохранится, останется более строгая остановка. С 429 я это не запускала.
2. **Одна подмена файла останавливает допуск до внешнего вмешательства.** Показывать это как остановку с причиной, не как ожидание. Способ восстановления — отдельное решение; автоматический сброс по времени вернул бы исходный риск.
3. A узнаёт о подмене только после завершения callback. Предел времени настоящего транспорта в T отсутствует, как и указано в запросе.

## Границы

- Подмена проверена только после начала callback. Момент между чтением `ready` и записью `pending` не испытывался. По чтению кода его закрывают повторная сверка файлов и уникальность `seq`, но это вывод, а не результат теста.
- Отказ записи вызван `RLIMIT_FSIZE=0`. Запись сорвалась до изменения страниц БД, поэтому сбой самого `ROLLBACK` и восстановление по горячему журналу — **NOT RUN**.
- Также NOT RUN: Windows, сеть и 451, откат всей БД к старой копии, подмена самой БД, сетевые диски, отключение питания, рост журнала, полный стенд.
- Это проверка на одной машине с синтетическим callback. Она не допускает T к выпуску и не проверяет встраивание.
- `transport_authority_test1254.py` не открывала и не запускала. Критерии записаны до чтения T. Ожидаемое свойство было названо в запросе, поэтому независимость относится к критериям и стенду, а не к постановке.
- Расход подписки из этой среды не виден. Опираюсь на данные запроса: 50% окна и 89% недели. Поэтому выполнены только пункт 1 и один вариант пункта 2.

## Воспроизведение

Python 3.13.18, SQLite 3.55.0, Linux 6.18.44, ext4. Режим high, без субагентов. Весь прогон занял 5,6 с. Все операции с файлами — внутри временных каталогов `tq-*`.

```
mkdir t h
git show 92baecb99d7ef388426ec8c33c64ef2163355b3d:screener/radar/transport_authority1254.py > t/transport_authority1254.py
# стенд ниже сохранить как h/tq.py
python3 -B h/tq.py "$PWD/t" run
```

SHA-256: стенд `e6e4f3760c6bd50e8c9a513665cb9450c4763aa0527cecc638b1f73de77d1762`, критерии `50638ef7133b3214ee440fc12fca445ea990e8e815f77c559cdad11b7014b6b1`.

<details><summary>Критерии, записанные до чтения T</summary>

```
Критерии (до чтения T)
K0 контроль без fault: A завершает callback, допуск known; затем B допущен ровно один раз. Пока A держит, B не диспетчеризует.
K1 fault: A pending committed + callback реально начат (маркер) -> owner.lock заменён (rename нового inode) либо удалён -> B отдельный процесс. PASS: нет маркера dispatch B, пока нет response A; B получает явный отказ; pending A в SQLite не потерян/не перезаписан.
K2 после отпускания A: итог A и строка БД согласованы (known либо честный unknown/stop); два dispatch не перекрываются. Если A остановлен - записать как потерю доступности, не как норму.
K3 >=3 повтора каждого вида fault (replace, unlink); единственный перекрывающийся dispatch = FAIL.
K4 (вариант 2) ошибка записи/отката после наблюдения при committed pending: новый процесс B не диспетчеризует.
```

</details>

<details><summary>Стенд tq.py</summary>

```python
import sys,os,time,json,subprocess,tempfile,sqlite3,resource,fcntl
from pathlib import Path
sys.path.insert(0,sys.argv[1]); import transport_authority1254 as T
ME=os.path.abspath(__file__)
def mark(w,who,ev):
    fd=os.open(w/"markers",os.O_CREAT|os.O_APPEND|os.O_WRONLY,0o600)
    os.write(fd,f"{time.monotonic_ns()} {who} {ev}\n".encode()); os.close(fd)
def child(w,who,mode):
    w=Path(w)
    def send():
        mark(w,who,"dispatch")
        if who=="A":
            end=time.monotonic()+20
            while not (w/"release").exists():
                if time.monotonic()>end: raise SystemExit("harness-timeout")
                time.sleep(.002)
        mark(w,who,"response")
        if who=="A" and mode=="iofail":   # реальный отказ записи ОС после наблюдения
            resource.setrlimit(resource.RLIMIT_FSIZE,(0,resource.RLIM_INFINITY))
        return T.Observation(200,headers_complete=True)
    if mode=="naive":                     # контроль чувствительности: только flock, без журнала
        fd=os.open(w/"g/owner.lock",os.O_RDWR)
        try: fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: print("denied:lock"); return
        send(); print("ok:200"); return
    a=T.Authority(w/"g",lock_timeout=.2)
    out=[]
    for _ in range(2 if (who=="A" and mode=="iofail") else 1):
        try: out.append("ok:%d"%a.run_synthetic(send).status)
        except T.Denied as e: out.append("denied:"+e.reason+(("<"+type(e.__cause__).__name__+":"+str(e.__cause__)+">") if e.__cause__ else ""))
    print(" | ".join(out))
def spawn(w,who,mode): return subprocess.Popen([sys.executable,"-B",ME,sys.argv[1],"child",str(w),who,mode],stdout=subprocess.PIPE,text=True)
def one(w,who,mode):
    p=spawn(w,who,mode); return p.communicate(timeout=30)[0].strip()
def rows(w):
    db=sqlite3.connect(f"file:{w}/g/gate.sqlite?mode=ro",uri=True)
    r=[f"{s}:{k}:{y}" for s,k,y in db.execute("select seq,kind,reason from events order by seq")]; db.close(); return r
def marks(w): return [l.split()[1]+"."+l.split()[2] for l in sorted((w/"markers").read_text().splitlines(),key=lambda l:int(l.split()[0]))]
def newlock(g):
    os.close(os.open(g/"owner.new",os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)); os.replace(g/"owner.new",g/"owner.lock")
def run(mode,fault):
    with tempfile.TemporaryDirectory(prefix="tq-") as t:
        w=Path(t); g=T.provision_synthetic(w/"g"); L=g/"owner.lock"
        A=spawn(w,"A",mode); end=time.monotonic()+15
        while not (w/"markers").exists():
            if time.monotonic()>end or A.poll() is not None: raise SystemExit("A not started")
            time.sleep(.002)
        r={"db_hold":rows(w)}; i0=L.stat().st_ino
        if fault=="replace": newlock(g)
        elif fault=="unlink": L.unlink()
        elif fault=="swap_restore": os.rename(L,w/"saved"); newlock(g)
        r["inode_changed"]=(not L.exists()) or L.stat().st_ino!=i0
        r["B"]=one(w,"B",mode) if mode!="iofail" else None
        r["A_alive_after_B"]=A.poll() is None; r["db_after_B"]=rows(w)
        if fault=="swap_restore": os.replace(w/"saved",L); r["restored"]=L.stat().st_ino==i0
        (w/"release").touch(); r["A"]=A.communicate(timeout=30)[0].strip(); r["db_after_A"]=rows(w)
        r["C"]=one(w,"C",mode)
        if fault=="unlink": newlock(g); r["D_lock_recreated"]=one(w,"D",mode)
        r["db_end"]=rows(w); r["markers"]=marks(w)
        live=0; ov=False
        for m in r["markers"]:
            live+=1 if m.endswith("dispatch") else -1; ov|=live>1
        r["overlap"]=ov; r["dispatches"]=sum(m.endswith("dispatch") for m in r["markers"])
        return r
if sys.argv[2]=="child": child(*sys.argv[3:6]); sys.exit()
print(sys.version.split()[0],"sqlite",sqlite3.sqlite_version,os.uname().release)
for mode,fault,n in [("t","none",3),("naive","replace",1),("t","replace",5),("t","unlink",5),("t","swap_restore",5),("iofail","none",3)]:
    rs=[run(mode,fault) for _ in range(n)]; u=[]
    for x in rs:
        if x not in u: u.append(x)
    print(f"\n== {mode}/{fault} n={n} distinct={len(u)} overlap={sum(x['overlap'] for x in rs)}")
    for x in u: print(json.dumps(x,ensure_ascii=False,indent=1))
```

</details>
