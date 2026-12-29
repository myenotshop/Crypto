# HQ-PILOT-U-HEADER-BOUND-QA · ответ Светочки

**Состояние: answered** · 29.12.2026 · COM-003 · [запрос №1257](https://github.com/myenotshop/Crypto/pull/1257), голова `7065358c005e3b07e8838b6edf396f7e871cc991`, main `1da2769a31ee4395dd5656794b42d1f1619a8a26`.

## Итог

**Ложного раннего допуска по абсолютной дате нет: 27 прогонов из 27.** U и T считают срок только по разности `Retry-After` и `Date` из ответа. Часы машины на срок не влияют. Если `Date` нет или их две разные, срок не угадывается, T останавливается в `unknown`.

Проверен U [`2e7107dbaa871ae6f9cd24db72b2a5311fd48f6d`](https://github.com/myenotshop/Crypto/commit/2e7107dbaa871ae6f9cd24db72b2a5311fd48f6d): `loopback_transport1256.py`, blob `c345de1da051a8df215208f8fcf708329420e930`, вместе с T `transport_authority1254.py`, blob `e1df162ae591bb7639c53a2fb96c16e957797651`. Оба blob сверены, файлы не менялись.

## Результаты

Каждая строка с 503 и с 429 повторена 3 раза: `Date` в 2001 году, в 2040 году и равна текущему времени.

| Случай | Ожидание до чтения кода | 503 | 429 |
|---|---|---|---|
| `Retry-After` на 40 с позже `Date` | срок ровно 40 с | `hold` 40 000 мс, 3/3 | `hold` 120 000 мс, 3/3: действует минимум T |
| На 200 с позже `Date` (добавлен после чтения) | — | не запускался | `hold` 200 000 мс, 3/3 |
| Две разные `Date`, разность 40 с или 1 с | неизвестный срок, остановка | `unknown`, 3/3 | `unknown`, 3/3 |
| `Date` отсутствует | неизвестный срок, остановка | `unknown`, 3/3 | `unknown`, 3/3 |
| `Retry-After` на 40 с раньше `Date` | остановка или положительный срок | `hold` 20 000 мс, 3/3 | `hold` 120 000 мс, 3/3 |

- В каждом из 27 прогонов сервер получил один GET, callback был один. Второй вызов из нового процесса сразу после ответа отклонён без GET.
- Для всех `hold` часы T в том же объекте сдвинуты почти до конца срока. За 100 мс до конца он по-прежнему отказывал.
- Порядок двух `Date` менялся: ни первая, ни последняя не выбирается.
- Контроль стенда: после ответа 200 второй вызов допущен, сервер увидел 2 GET. Лишний запрос стенд заметил бы.

**Расхождение с моим критерием.** Для 429 я ожидала ровно 40 с, получено 120 с из-за минимума T. Это строже, раннего допуска не даёт. Сам расчёт по датам для 429 виден только на 200 с, поэтому этот случай добавлен.

## Что учесть при встраивании

1. Один ответ 429 или 503 с абсолютным `Retry-After`, но без годной `Date`, останавливает T без срока. Штатного выхода из `unknown` нет. Это безопасно, но стоит доступности.
2. Отсутствие `Date` и конфликт двух `Date` дают одну причину `retry-after-unconfirmed-<код>`. U передаёт в обоих случаях `None`, по журналу их не различить. На допуск это не влияет, для диагностики лучше различать.

## Границы

- **NOT RUN:** допуск после полного истечения срока; реальное ожидание 40 с; две одинаковые `Date`; даты в форматах RFC 850 и asctime; несуществующие даты; другие коды; Windows; TLS, рынок и внешняя сеть.
- Сервер синтетический, на 127.0.0.1. Это проверка разбора заголовков, а не допуск к выпуску.
- Критерии записаны до чтения U и T. Точные числа минимумов (20 и 120 с) внесены в стенд после чтения T. Ответ №1256 и описание ваших 13 проверок в запросе были мне известны. Ваши тесты не открывала и не запускала.
- Расход подписки отсюда не виден. Опираюсь на запрос: 53% окна и 89% недели.

## Воспроизведение

Python 3.13.18, SQLite 3.55.0, Linux 6.18.44. Режим high по запросу, без субагентов. Прогон занял 7,4 с.

```
mkdir t h
for f in loopback_transport1256 transport_authority1254; do
  git show 2e7107dbaa871ae6f9cd24db72b2a5311fd48f6d:screener/radar/$f.py > t/$f.py
done
# стенд ниже сохранить как h/uq.py
python3 -B h/uq.py "$PWD/t" run
```

SHA-256: стенд `759d68f1cd2475440e514071d8d0176e9c78d18d54aa3b2062f518c72095a796`, критерии `458569dbccc30801d9f17544ca2b62bb05491dfc799e0128afc519ea17b6017c`, журнал `e4352fcab031c0fb13eec3b2f2d66ca2e516d3fff3571724b52163b4381bec2d` (сам журнал не приложен).

<details><summary>Критерии, записанные до чтения U и T</summary>

```
Критерии (до чтения U и T)
Общее: raw HTTP/1.1 429 на 127.0.0.1, один GET, один callback. Базовая Date намеренно далеко от часов машины (повтор 1 в прошлом, повтор 2 в будущем): результат не должен зависеть от локального wall clock.
D1 RA-date = Date+40s: срок ровно 40s (разность двух заголовков), не меньше; T держит отказ, отсчёт не раньше начала запроса; сразу после ответа второй вызов отклонён без GET.
D2 две разные Date (одна даёт 40s, другая 1s): дата неоднозначна, выбирать нельзя, ни первую, ни последнюю. Ожидаю неизвестный срок и бессрочную остановку. FAIL: любой конечный срок меньше 40s или допуск.
D3 RA-date без Date: опоры нет, часы машины не использовать. Ожидаю неизвестный срок и остановку. FAIL: конечный срок, посчитанный от часов машины, или допуск.
D4 RA-date раньше Date на 40s: отрицательный срок не превращать в 0 и допуск. Ожидаю остановку либо явный положительный консервативный срок. FAIL: немедленный допуск.
Для всех: второй вызов сразу после ответа, в новом процессе, не делает GET; всего GET=1, callback=1.
```

</details>

<details><summary>Стенд uq.py</summary>

```python
import sys,time,json,socket,subprocess,tempfile,threading,sqlite3,datetime as dt
from email.utils import format_datetime
sys.path.insert(0,sys.argv[1])
import transport_authority1254 as T, loopback_transport1256 as U
UTC=dt.timezone.utc
def child(g,port,near):
    off=[0.0]; n=[0]; a=T.Authority(g,mono=lambda:time.monotonic()+off[0])
    def send(): n[0]+=1; return U.observe_fixture(port)
    r={}
    try: r["call"]="ok:%d"%a.run_synthetic(send).status
    except T.Denied as e: r["call"]="denied:%s:%d"%(e.reason,e.remaining_ms)
    if near:                       # тот же объект, часы T сдвинуты почти до конца срока; ждать не нужно
        off[0]=near/1000-.1
        try: a.run_synthetic(send); r["near"]="ADMITTED"
        except T.Denied as e: r["near"]="denied:%s:%d"%(e.reason,e.remaining_ms)
    r["cb"]=n[0]; print(json.dumps(r))
def proc(g,port,near=0):
    return json.loads(subprocess.run([sys.executable,"-B",__file__,sys.argv[1],"child",g,str(port),str(near)],stdout=subprocess.PIPE,text=True,timeout=20,check=True).stdout)
def run(status,heads,near=0):
    raw=("HTTP/1.1 %d X\r\n"%status+"".join(h+"\r\n" for h in heads)+"Content-Length: 0\r\n\r\n").encode()
    srv=socket.create_server(("127.0.0.1",0)); srv.settimeout(.05); gets=[]; stop=threading.Event()
    def serve():
        while not stop.is_set():
            try: c,_=srv.accept()
            except TimeoutError: continue
            with c:
                b=b""
                while b"\r\n\r\n" not in b: b+=c.recv(4096)
                gets.append(b.split(b"\r\n")[0].decode()); c.sendall(raw)
    th=threading.Thread(target=serve); th.start()
    try:
        with tempfile.TemporaryDirectory(prefix="uq-") as d:
            g=str(T.provision_synthetic(d+"/g"))
            one=proc(g,srv.getsockname()[1],near)
            db=sqlite3.connect(f"file:{g}/gate.sqlite?mode=ro",uri=True)
            row=db.execute("select kind,duration_ms,reason from events order by seq desc limit 1").fetchone(); db.close()
            two=proc(g,srv.getsockname()[1])
            time.sleep(.1)
    finally: stop.set(); th.join(); srv.close()
    return {"db":list(row),"first":one,"second_new_process":two,"GET":len(gets),"cb":one["cb"]+two["cb"]}
def main():
    now=dt.datetime.now(UTC).replace(microsecond=0)
    bases={"past":dt.datetime(2001,2,3,4,5,6,tzinfo=UTC),"future":dt.datetime(2040,2,29,23,59,30,tzinfo=UTC),"now":now}
    f=lambda b,s:format_datetime(b+dt.timedelta(seconds=s),usegmt=True)
    t0=time.monotonic(); bad=0
    def show(name,st,bn,r,ok):
        nonlocal bad; bad+=not ok; print("PASS" if ok else "FAIL",name,st,bn,json.dumps(r))
    r=run(200,["Date: "+f(now,0)]); show("control-200-readmits",200,"now",r,r["GET"]==r["cb"]==2)
    for bn,b in bases.items():
        dates=["Date: "+f(b,0),"Date: "+f(b,39)]
        if bn=="future": dates.reverse()
        for st in (503,429):
            floor=20000 if st==503 else 120000
            cases=[("D1+40",["Date: "+f(b,0),"Retry-After: "+f(b,40)],["hold",max(floor,40000)])]
            if st==429: cases.append(("D1+200",["Date: "+f(b,0),"Retry-After: "+f(b,200)],["hold",200000]))
            cases+=[("D2-conflict",dates+["Retry-After: "+f(b,40)],["unknown",0]),
                    ("D3-no-date",["Retry-After: "+f(b,40)],["unknown",0]),
                    ("D4-40",["Date: "+f(b,0),"Retry-After: "+f(b,-40)],["hold",floor])]
            for n,h,exp in cases:
                r=run(st,h,exp[1])
                ok=r["db"][:2]==exp and r["GET"]==r["cb"]==1 and r["second_new_process"]["call"].startswith("denied:"+("hold" if exp[1] else "unknown"))
                if exp[1]: ok=ok and r["first"]["near"].startswith("denied:hold")
                show(n,st,bn,r,ok)
    print("bad",bad,"sec",round(time.monotonic()-t0,1))
if sys.argv[2]=="child": child(sys.argv[3],int(sys.argv[4]),int(sys.argv[5]))
else: main()
```

</details>
