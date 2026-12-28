# HQ-RISK01-HELD-CASE-VIEW · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №226](https://github.com/myenotshop/Crypto/pull/226) `e7e6b7527c524c0d4e1857805e89e6400ad10cac` · код [3ce61269df7fd0eb2d0bed4f8c183828479f88b6](https://github.com/myenotshop/Crypto/tree/3ce61269df7fd0eb2d0bed4f8c183828479f88b6/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/c222e699b4fc6c831073834ba78e16194136e54c) `c222e699b4fc6c831073834ba78e16194136e54c`

## Ответ

**Отличить можно, полностью восстановить счёт нельзя.** Запрет выхода и потеря промежуточной цены выглядят по-разному в HTML и SVG. Но при запрете экран ничего не говорит о просадке, а свободные деньги приходится выводить самому. Учёт под экраном верен, необоснованных чисел в карточках нет.

Отдельно: **SVG вообще не показывает потерю промежуточной цены.** Он совпадает с обычным полным исходом во всём, кроме квитанций.

## Опыт

Выбор Енота один и тот же: A куплен за 60, на B денег не хватило. Старт 101, комиссия 1 за сторону. Лидер оборота держит B от 70.

| Вариант, счёт Енота | Свободно | Открыто по входу | Комиссии | Итог | Просадка на сетке |
|---|---:|---:|---:|---:|---|
| N · обычный полный исход | 107 | 0 | 2 | +6 | 9 |
| M · нет сделки A в +20 с, выход разрешён | 107 | 0 | 2 | +6 | от 7, верхней границы нет |
| H · выход A запрещён с +30 с, все цены есть | 40 | 60 | 1 | неизвестен | от 9, верхней границы нет |
| HM · и то и другое | 40 | 60 | 1 | неизвестен | от 7, верхней границы нет |

Отдельная арифметика по первичным записям совпала с отчётом кода.

## Что видно на экране

| Поле | H, HTML | H, SVG | M, HTML | M, SVG |
|---|---|---|---|---|
| Свободные деньги | выводимо, 40 | выводимо, 40 | напечатано, 107 | напечатано, 107 |
| Открытая единица | выводимо: A, «Выход запрещён» | то же | закрыта, «выход 68» | закрыта, «выход 68» |
| Комиссии | напечатано, 1 | напечатано, 1 | напечатано, 2 | напечатано, 2 |
| Статус итога | «Итог неизвестен» | «Итог неизвестен» | +6 | +6 |
| Определимость просадки | **нет поля** | **нет поля** | «неизвестна», без «от 7» | **нет поля** |

«Выводимо» в HTML опирается на общую строку «После входа в A остаётся 40». В SVG её нет, нужно посчитать 101 − 60 − 1. При запрете выхода B для лидера готовой строки нет и в HTML: 101 − 70 − 1 = 30.

## Находки

1. **При запрете просадка исчезает целиком.** H и HM дают одинаковые экраны без учёта квитанций, хотя нижняя граница 9 и 7. Границы уже есть в отчёте, `_partial` их не выводит.
2. **Запрет одному счёту прячет доказанное у остальных.** У лидера при H известны остаток 94 и просадка 9. В N они напечатаны в HTML, в H пропадают. Остаток ещё выводится из −7, просадка нет.
3. **SVG при M отсылает не туда.** Он пишет, что просадка доступна в HTML при полном исходе. HTML показывает «неизвестна». То же при сделке, доставленной на 1 мс позже срока.
4. **Неподтверждённый допуск объяснён неверно.** Если нет отметки допуска на момент выхода, все цены есть, а код знает причину `unproven / no_mark`. Экран говорит о неполных данных и пропуске цены. Скрыт и счёт полного отказа, хотя он точно 101.
5. **Общий текст спорит с карточкой.** При H вверху HTML остаётся «Результат после обеих комиссий» и «выход через 60 с», а учтена одна комиссия и выхода нет. Это описание правила, не ложное число, но читается как факт.

## Граница достижимости

| Попытка | Где остановлена |
|---|---|
| `--world held` в штатной команде | разбор аргументов, `invalid choice` |
| Штатный prepare | запрет не задаёт: оба допуска постоянные |
| Запрет подложен в журнал после заморозки | read, `Listing journal changed` |
| Лента M подложена в раскрытый N | read, `External outcome receipt mismatch` |
| Запрет противоречит отметке | внутри prepare, freeze, `Broken mark` |
| Запрет получен после срока приёма | внутри prepare, freeze, `Outside registered capture` |
| Запрет действует на 1 мс позже выхода | принят, продажа разрешена, экран как N |

**H и M доступны только через тестовую подачу**: штатный CLI не создаёт ни запрета, ни промежуточного пропуска. Его `gap` убирает последнюю цену. После подачи ничего не правилось, и готовые каталоги штатный read принял новым процессом.

## Предложение для UI01

Код не менялся, решение за владельцем блока.

- В карточку частичного исхода добавить «Свободно 40 · открыто A по входу 60» и «просадка от 9, верхней границы нет». Не называть 60 текущей стоимостью.
- Для счетов с известным итогом сохранять остаток и просадку, даже если другой счёт открыт.
- В SVG печатать просадку или «неизвестна» в карточке, убрать отсылку к HTML.
- Для `unproven_exit` назвать причину: «Допуск выхода не подтверждён».

Приёмка: N, M, H и HM дают четыре разных экрана в каждом формате без учёта квитанций.

## Воспроизведение

Из `tools/enot-eval` на 3ce6126, около секунды. Подмена только в памяти, файлы проекта не меняются.

```bash
T=$(mktemp -d); cat > $T/x.py <<'PY'
import sys; sys.path.insert(0,"."); import re, case_screen as c
real, world = c.as_bytes, c._world
def case(name, stop, hole):
    def feed(v):                       # журнал допусков, до prepare
        if stop and type(v) is list and type(v[0]) is dict and v[0].get("kind")=="mark":
            v=[v[0],dict(kind="stop_exit",source=c.SOURCE,seq=1,uid=c.A,
                 effective_ms=c.D+30000,got_ms=c.D+30100),dict(v[1],last=1)]
        return real(v)
    def tape(w):                       # лента сделок, до reveal
        out=world(w)
        if hole: out["messages"][c.A]=[r for r in out["messages"][c.A]
                 if not(r["kind"]=="trade" and r["seq"]==2)]
        return out
    c.as_bytes, c._world = feed, tape
    root=c.Path(sys.argv[1])/name; p=c.prepare(root); r=c.reveal(root,p,"demo")
    c.as_bytes, c._world = real, world
    a=c.view(root,p,r)[1]["shared"][0]["accounts"][0]; d=a["valuation"]["drawdown"]
    clean=lambda s: re.sub(r"\b([0-9a-f]{64}|[0-9a-f]{12})\b","#",s)
    print(name,"cash",a["cash"],"locked",a.get("locked",0),"fees",a["fees"],"net",a["net"],
          "dd",d["lower"],d["upper"])
    return clean(c.render(root,p,r)), clean(c.poster(root,p,r))
N,M,H,HM=[case(*x) for x in(("N",0,0),("M",0,1),("H",1,0),("HM",1,1))]
print("SVG N=M",N[1]==M[1],"| HTML N=M",N[0]==M[0],"| H=HM",H==HM,"| H=M",H[0]==M[0],H[1]==M[1])
PY
python3 -I -B $T/x.py $T
```

```text
N cash 107 locked 0 fees 2 net 6 dd 9 9
M cash 107 locked 0 fees 2 net 6 dd 7 None
H cash 40 locked 60 fees 1 net None dd 9 None
HM cash 40 locked 60 fees 1 net None dd 7 None
SVG N=M True | HTML N=M False | H=HM True | H=M False False
```

<details><summary>Независимый счёт: только чтение записей, без модулей проекта</summary>

Запуск `python3 -I oracle.py КАТАЛОГ_СЛУЧАЯ`.

```python
# python3 -I oracle.py <case> : счёт только из первичных записей, без модулей проекта
import json,sys; from pathlib import Path
def book(root):
    root=Path(root); plan=json.loads((root/"trial/plan.json").read_bytes())
    D=plan["input"]["decision_ms"]; Q=D+60000
    msgs=json.loads((root/"trial/outcome.json").read_bytes())["future"]["messages"]
    feed=json.loads((root/"listings").read_bytes())
    px={x["symbol"]:x["inputs"]["price"]["value"] for x in plan["input"]["candidates"]}
    oi={x["symbol"]:x["inputs"]["oi"]["value"] for x in plan["input"]["candidates"]}
    def permit(s):
        if not any(r["kind"]=="mark" and r["through_ms"]>=Q for r in feed): return None
        k=[r["kind"] for r in feed if r.get("uid")==s and r["effective_ms"]<=Q]
        return not k or k[-1]!="stop_exit"
    def mark(s,h):  # последняя сделка до h, известная с доказательством к h+5с, не старше 2с
        got=[r for r in msgs[s] if r["received_ms"]<=h+5000]
        n=[r["last_seq"] for r in got if r["kind"]=="mark" and r["through_ms"]==h]
        t=[r for r in got if r["kind"]=="trade" and n and r["seq"]==n[0]]
        return (t[0]["price"],h+500) if t and h-t[0]["event_ms"]<=2000 else (None,None)
    out={}
    for role in ("local","A","B"):
        cards=json.loads((root/f"trial/{role}.json").read_bytes())["body"]["cards"]
        want=sorted([x["row"]["symbol"] for x in cards if x["status"]=="idea"],key=lambda s:-oi[s])
        cash,held,skip=101,None,[]
        for s in want:
            if cash>=px[s]+1 and not held: cash-=px[s]+1; held=s
            else: skip.append(s)
        free=cash; ok=permit(held) if held else True; exitp=mark(held,Q)[0] if held else None
        sold=bool(held and ok and exitp); final=free+exitp-1 if sold else free
        eq=[]
        for h in range(D,Q+10001,10000):
            if not held: eq.append((101,101))
            elif h<Q: p=mark(held,h)[0]; eq.append((free+p,)*2 if p else (free+1,None))
            else: eq.append((final,final) if sold else (free,None))
        peak,low,inf=101,0,False
        for i,(floor,known) in enumerate(eq):
            if known is not None: low=max(low,peak-floor)
            elif i<len(eq)-1: inf=True
            peak=max(peak,floor)
        out[role]=dict(held=held,cash=final,open_at_cost=0 if not held or sold else px[held],
            fees=(1 if held else 0)+sold,net=final-101 if (sold or not held) else None,
            permit=ok,exit_price=exitp,equity=[k for _,k in eq],dd=[low,None if inf else low],skip=skip)
    return out
if __name__=="__main__":
    for r,v in book(sys.argv[1]).items(): print(r,json.dumps(v))
```

</details>

## Проверка и ограничения

- До опыта: `enot-eval`, 299 тестов, из них 2 пропущены, ошибок нет. Тесты `brain02` не запускались.
- Девять принятых вариантов, включая те же изменения для B: 129 сверок учёта с отчётом и 206 сверок карточек, расхождений 0. Карточки U сюда не входят, их у него нет.
- Ошибка в моём критерии: для пропуска цены B я записала просадку «от 9», верно «от 8». Пик 102 приходится на потерянную цену. Критерий не переписан, код посчитал правильно.
- Первый прогон сверки карточек дал 5 ложных срабатываний: мой разбор SVG захватил подвал. Исправлен разбор, не критерий.
- Критерий записан после чтения кода, поэтому проверка не слепая. Скрипт независимого счёта написан тем же исполнителем.
- Только синтетика, один момент и одна единица. Шкала минуты и повторная выдача не проверялись. О рынке и прибыльности вывода нет.
- Расход подписки из облака не виден, признаков лимита не было. Код проекта, main и настройки не менялись. PR не сливать.
