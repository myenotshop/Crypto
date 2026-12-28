# HQ-UI01-SCOUT-HELD-EXIT-EVIDENCE · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №465](https://github.com/myenotshop/Crypto/pull/465) `b3f9dc58ca74cbebef0e5a544069e6953f0ebca8` · сборка [cb36c7347b8267baf18457b33c99309741bc46a3](https://github.com/myenotshop/Crypto/tree/cb36c7347b8267baf18457b33c99309741bc46a3/tools/enot-eval).

Для Стаса — что осталось открытым, окно показывает верно: одна единица, цена входа, свободные деньги, комиссия, итог неизвестен. Когда стало известно о запрете, окно не говорит. Если сообщение о запрете пришло за полминуты до выхода или уже после плановой минуты, текст окна одинаковый. Проверено на вымышленных ценах.

## Три времени запрета

Время в мс от входа, по журналу `listings`. Выход запланирован на +60 000.

| | held · Енот, A | held-b · Лидер оборота, B |
|---|---:|---:|
| Запрет действует | +30 000 | +30 000 |
| Сообщение получено | +30 100 | +30 100 |
| Итог допуска установлен | **+60 100** | **+60 100** |

С +30 100 известно сообщение о запрете, но не итог на момент выхода: запрет ещё могли снять. Итог даёт отметка полноты через +60 000, полученная в +60 100. Снятия запрета в журнале нет.

## Счёт после плановой минуты

Для счёта без выхода значения на +60 и +70 с одинаковы.

| | held · Енот, A | held-b · Лидер оборота, B |
|---|---:|---:|
| Открыто | 1 | 1 |
| Расход на покупку | 60 | 70 |
| Комиссии | 1 | 1 |
| Свободно | 40 | 30 |
| Проводка выхода | нет | нет |
| Оценка счёта | неизвестна, `exit_withheld` | неизвестна, `exit_withheld` |
| Последняя цена в журнале, получена +60 000 | 68 | 65 |

Сверка: 101 − 60 − 1 = 40, 101 − 70 − 1 = 30. Цену 68 или 65 нельзя прибавлять к свободным деньгам: продажи не было.

**Чужой запрет.** Счета и карточки второго участника и отказа в обоих профилях полностью совпали с профилем normal. В held Лидер оборота закрыт с −7, в held-b Енот закрыт с +6, отказ везде 0.

## Что видит человек после перезапуска

| Факт | `content()` | Сохранённый HTML |
|---|---|---|
| Выход запрещён, открыта 1 по 60 или 70 | да | да |
| Свободно, комиссия, итог неизвестен | да | да |
| Нет оценки в +60 и +70 с из-за запрета | да | нет, только «верх неизвестен» |
| С какого времени действует запрет | **нет** | **нет** |
| Когда получено сообщение | **нет** | **нет** |
| Когда установлен итог допуска | **нет** на карточке открытой позиции | нет |

В held строка «Допуск выхода подтверждён +60100 мс» есть, но на карточке другого счёта и про другой инструмент. Относить её к запрету A нельзя.

## Пропущенный факт

Это **время получения запрета**, рядом нужно и время начала действия. Я сдвинула времена в том же подтверждённом запрете A, остальное не меняла:

| Копия | Действует | Получено | Итог | Против held |
|---|---:|---:|---:|---|
| early | +10 000 | +10 100 | +60 100 | `content()`, HTML и SVG одинаковы |
| after | +30 000 | **+60 050** | +60 100 | `content()`, HTML и SVG одинаковы |
| verdict | +30 000 | +30 100 | **+60 900** | карточка Енота одинакова, изменилась только карточка Лидера оборота |

HTML и SVG сравнивались без хешей: они разные в каждом запуске.

В held о запрете сообщили за 29,9 с до выхода, в after — через 50 мс после планового момента. Для разбора это разные ситуации, а по окну их не различить.

## Предложение

Решать тебе, код я не меняла. Одна строка на карточке открытой позиции:

«Запрет выхода действует с +30000 мс · получен +30100 мс · итог подтверждён +60100 мс»

- Первые два времени уже есть в `listings`, формат журнала менять не нужно.
- Третье в отчёте отсутствует: для запрета `permission_ms` равен `None`. Его нужно вывести из журнала по отметке полноты.

## Границы

- **Критерий отдельно не зафиксирован.** Я написала его до запуска, после чтения кода, но коммит не создался: ветка с таким именем уже существовала. Подтвердить порядок по GitHub нельзя. Правило пропуска было таким: копии с тем же запретом и другим временем дают одинаковый `content()`.
- **Сдвиги времён** early, after и verdict сделаны мной при создании временного профиля. Программа приняла их штатно. Это не готовые профили проекта.
- **Не проверялись** снятие запрета, несколько запретов, продажа позже +70 с и рыночные данные.
- **Окно Tk не запускалось**, в среде нет tkinter. Сравнивались тексты `content()`.
- **Перезапуск.** Каждый профиль прочитан двумя новыми процессами. Чтения совпали, файлы не изменились, будущее не запрашивалось.
- **Тесты.** `test_case_balance`, `test_exit_eligibility`, `test_credit_clock`, `test_exit_clock`, `test_case_desktop`: 77 из 84 прошли, 7 не запустились из-за отсутствия tkinter. Python 3.13, Linux.
- Расход подписки из облака не виден, признаков лимита не было.

Код проекта не менялся. Не сливать.

## Воспроизведение

Дисплей не нужен. Шесть профилей идут параллельно.

```bash
# bash repro.sh; в корне репозитория; только временные копии
PY=${PY:-python3}; T=$(mktemp -d)
git archive cb36c7347b8267baf18457b33c99309741bc46a3 tools | tar x -C $T
cat > $T/s.py <<'P'
import sys, json, pathlib
T, w, op, *n = sys.argv[1:]; sys.path.insert(0, T + "/tools/enot-eval")
import case_desktop as d
c, H = d.case, pathlib.Path(T, w); s = d.Episodes(H); D, Q = c.D, c.Q
# имя -> (permission, запрет действует, сообщение получено, отметка полноты получена), мс от D
W = {"normal": ("normal",0,0,60100), "held": ("held",30000,30100,60100), "held-b": ("held-b",30000,30100,60100),
     "early": ("held",10000,10100,60100), "after": ("held",30000,60050,60100), "verdict": ("held",30000,30100,60900)}
perm, eff, got, mark = W[w]
if op == "new":
    make, keep = c.prepare, c.as_bytes
    def moved(x):
        if type(x) is list and x and type(x[-1]) is dict and x[-1].get("through_ms") == Q and x[-1].get("source") == c.SOURCE:
            x[-1]["got_ms"] = D + mark
            for r in x:
                if r["kind"] == "stop_exit": r.update(effective_ms=D+eff, got_ms=D+got)
        return keep(x)
    if w in ("early", "after", "verdict"): c.as_bytes = moved
    c.prepare = lambda root: make(root, perm)
    print(s.new()); sys.exit()
if op == "reveal": s.reveal(n[0]); sys.exit()
c._world = lambda _: sys.exit("запрошено будущее")
tree = lambda: {str(p): p.is_file() and (p.read_bytes(), p.stat().st_mtime_ns) for p in H.rglob("*")}
old = tree(); _, result, before, report = s.read(n[0]); shown = d.content(before, report); assert tree() == old
O = H/"sessions"/n[0]/"outcome"; log = json.loads((O/"journal/listings").read_bytes())
tape = json.loads((O/"journal/trial/outcome.json").read_bytes())["future"]["messages"]
def verdict_at():                                  # свой расчёт: отметка через Q и все события до её номера
    seen, need = set(), None
    for r in sorted(log, key=lambda r: r["got_ms"]):
        if r["kind"] != "mark": seen.add(r["seq"])
        elif r["through_ms"] >= Q: need = r["last"] if need is None else min(need, r["last"])
        if need is not None and set(range(1, need+1)) <= seen: return r["got_ms"] - D
stops = [(r["uid"], r["effective_ms"]-D, r["got_ms"]-D) for r in log if r["kind"] == "stop_exit"]
out = dict(status=report["status"], stops=stops, verdict=verdict_at(), other=[r["kind"] for r in log if r["kind"] not in ("mark","stop_exit")],
  sales=[{k: (v-D if k.endswith("_ms") and v else v) for k, v in r.items()} for r in report["planned_exits"]], accounts={})
for role, card in zip(c.ROLES, shown[2]):
    v = report["single_case"]["values"][role]; rows = v["ledger"]; at = {}
    for t in (60000, 70000):
        past = [r for r in rows if r["at_ms"] <= D+t]; buy = [r for r in past if r["action"]=="enter"]; sale = [r for r in past if r["action"]=="exit"]
        node, = (q for q in v["valuation"]["nodes"] if q["at_ms"] == D+t)
        at[t] = dict(qty=len(buy)-len(sale), paid=sum(r["before"]-r["after"]-r["fee"] for r in buy), fees=sum(r["fee"] for r in past),
                     free=past[-1]["after"] if past else 101, exit_row=bool(sale), equity=node["equity"], marks=node["marks"], missing=node["missing"], floor=node["floor"])
    sym = v["key"] and v["key"][1]
    out["accounts"][role] = dict(state=v["state"], net=v["net"], sym=sym, rows=[(r["action"], r["at_ms"]-D, r["before"], r["after"]) for r in rows], at=at,
        last=[(r["price"], r["event_ms"]-D, r["received_ms"]-D) for r in tape.get(sym, []) if r["kind"]=="trade"][-1:], card=card)
html = (O/"screen/after.html").read_text(); svg = (O/"screen/after.svg").read_text()
for a in d.EPISODE.findall(html): html = html.replace(a, "")
import re; norm = lambda x: re.sub(r"\b([0-9a-f]{64}|[0-9a-f]{12})\b", "#", x)
json.dump(dict(out, plan=shown[0], notes=shown[1], content=shown, compare=d._comparison_lines(report, shown[2]), html=norm(html), svg=norm(svg)), sys.stdout, ensure_ascii=False, sort_keys=True)
P
one() { N=$($PY -I -B $T/s.py $T $1 new) && $PY -I -B $T/s.py $T $1 reveal $N && $PY -I -B $T/s.py $T $1 read $N > $T/$1.json &&
  $PY -I -B $T/s.py $T $1 read $N | cmp - $T/$1.json && echo "$1: второе чтение совпало"; }
for w in normal held held-b early after verdict; do one $w & done; wait
cat > $T/cmp.py <<'P'
import json, sys, re
T = sys.argv[1]; R = {w: json.load(open(f"{T}/{w}.json")) for w in ("normal","held","held-b","early","after","verdict")}
for w, r in R.items():
    print("==", w, r["status"], "| запрет (кто, действует, получен)", r["stops"], "| итог допуска", r["verdict"], "| прочие события", r["other"]); print("  решения", r["sales"])
    if w in ("normal","held","held-b"):
        for role, a in r["accounts"].items():
            print("  --", role, a["state"], a["net"], a["rows"], "последняя цена", a["last"])
            for t, x in a["at"].items(): print("    ", t, x)
            print("     карточка", " ; ".join([a["card"][1]] + a["card"][2]))
        text = json.dumps(r["content"], ensure_ascii=False)
        print("  времена +N мс в content", sorted(set(re.findall(r"\+\d+ мс", text))), "| в HTML", sorted(set(re.findall(r"\+\d+ мс", r["html"]))))
for w, role in (("held","A"),("held","B"),("held-b","local"),("held-b","B")):
    print("чужой запрет", w, role, "счёт и карточка как в normal:", R[w]["accounts"][role] == R["normal"]["accounts"][role])
for w in ("early","after","verdict"): print("held и", w, *(f"{k}: " + ("совпало" if R["held"][k] == R[w][k] else "РАЗНОЕ") for k in ("content","compare","html","svg")))
print("заметки", *R["held"]["notes"], sep="\n  "); print("план до раскрытия одинаков во всех", len({json.dumps(r["plan"]) for r in R.values()}) == 1)
P
$PY -I -B $T/cmp.py $T; echo "$T"
```
