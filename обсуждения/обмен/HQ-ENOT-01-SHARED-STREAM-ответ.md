# HQ-ENOT-01-SHARED-STREAM · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №184](https://github.com/myenotshop/Crypto/pull/184), запрос `b4a48defb63564a057207f048e2a4acf097f5d4d`. Проверена изолированная копия `tools` на `f6faafb46f736962b0ea6e8684c9adc667418613`. Только синтетика, код проекта не менялся.

**Вывод.** Да, сейчас группа может получить зачёт на исходах, которых не даёт ни одна общая лента. В примере обе возможные ленты дают −4, а смесь порций даёт +16 со статусом `same_in_all_runs`. Повторное чтение в новом процессе возвращает то же. Причина: `tick_horizon.read` проверяет каждую порцию отдельно, а `linked._restore` и `evaluate` порции между собой не сравнивают.

Нужна одна сверка на всю группу до расчёта денег. Чтобы она не отказывала зря, у порции должно быть закреплено начало полного окна приёма: `from_ms = D + 58000`.

## Критерий

Записан до первого запуска.

Порции одного потока совместимы, если существуют одна лента и один журнал приёмника, из которых получаются все порции:

- **Лента:** номера подряд с 0, время не убывает, сделка неизменна, метка точная.
- **Журнал:** строка — это сообщение и время его получения. Потери и повторы допустимы.
- **Порция:** все строки журнала, полученные с `from_ms` по `cut_ms` включительно. Более ранние строки можно приложить, но их отсутствие ничего не доказывает.

Расхождением считается завершённый статус `evaluate` при несовместимых порциях.

## Контрпример

H — горизонт первого решения, второе принято на 1000 мс позже. Обе покупки по 40, комиссия 1 с каждой стороны, срез через 35000 мс после своего горизонта.

| Сделка | Лента X | Лента Y |
|---|---:|---:|
| 8 в H−1, получена в H+40 | 50 | 30 |
| 9 в H+500, получена в H+540 | 30 | 50 |
| 10 в H+1000, получена в H+1040 | 45 | 45 |

Все прогоны ниже прошли через `freeze`, `release_next`, `evaluate` и повторное чтение в отдельном процессе.

| Порции | Статус сейчас | net | Сверка группы |
|---|---|---:|---|
| Обе из X | `same_in_all_runs` | −4 | совместимо |
| Обе из Y | `same_in_all_runs` | −4 | совместимо |
| **Первая из X, вторая из Y** | `same_in_all_runs` | **+16** | **отказ, `content`** |
| Граница H получена в H+100 в обеих | `same_in_all_runs` | 16 | совместимо |
| Граница H получена в H+34000 в обеих | `same_in_all_runs` | 8 | совместимо |
| **В первой H+100, во второй H+34000** | `same_in_all_runs` | **16** | **отказ, `receipt`** |
| Сделка 9 пришла через 1 мс после среза первой, есть только во второй | `incomplete` | — | совместимо, первая остаётся `no_boundary` |
| Второе решение через 90000 мс, старые строки не повторены | `same_in_all_runs` | 16 | совместимо |
| Две независимые монеты, одинаковые номера и разные цены | `same_in_all_runs` | 64 | совместимо, потоки не сравниваются |

В случае `receipt` цены совпадают, расходится только время получения. От него зависит, хватит ли денег на третье решение в D+90000. Второе решение там `wait`, без покупки, но его порция всё равно обнаруживает противоречие. Поэтому сверять надо все решения группы, а не только входы.

## Что нужно знать о полноте

| Что известно | Что можно утверждать |
|---|---|
| Ничего | Отказ только по содержанию: одна сделка с разной ценой или временем, обратный порядок, несовместимая метка. Отсутствие строки и другое время получения не доказывают ничего, порция могла передать лишь повторную доставку |
| Порция полна с `from_ms` по `cut_ms` | Дополнительно: если строка другой порции получена внутри этого окна, она обязана быть и здесь с тем же временем |

**Почему D + 58000.** Это H − 2000. Подходящая по возрасту сделка произошла не раньше H − 2000, значит, и получена не раньше. Подтверждение границы получено не раньше H. Поэтому такое окно даёт ту же цену и то же время доказательства, что и весь журнал. Может отличаться лишь название отказа: `gap` вместо `stale`.

При ожидании 35000 мс окна пересекаются, если решения отстоят не больше чем на 37000 мс. Дальше сверяется только содержание.

**Ложный отказ.** Требование «общие по времени строки должны совпасть» без начала окна забраковало 5361 из 6000 заведомо совместимых групп. Оно же отклонило бы пример с решением через 90000 мс.

**Подсказка из будущего.** Склеивать порции для расчёта нельзя. В 388 из тех же 6000 групп это изменило бы цену или время исхода, потому что ранняя порция получила бы строки после своего среза.

Доли зависят от выбранных мной задержек и потерь, на рынок их не переносить.

## Минимальное правило

1. До `freeze` закрепить в `plan["tape"]` поле `from_ms = D + 58000`. Источник обязуется передать все строки потока, полученные с `from_ms` по `cut_ms`, включая повторы.
2. Перед расчётом собрать порции всех решений группы по потоку. Строки после собственного среза каждой порции отбросить до проверки содержимого.
3. Объединение строк проверить существующим `read` на противоречия. Любое означает отказ `content`.
4. Каждую строку объединения, попавшую в окно порции, найти в этой порции. Если её нет, отказ `receipt`.
5. При отказе не выдавать ни `diagnostic`, ни `partial`, сразу для всех ролей. Причину и исходные порции сохранить.
6. Сверка только отклоняет. Цену, время и причину отдельного исхода она не меняет.

Сверять надо всю группу, а не соседние решения. Есть пример, где пары 1–2 и 2–3 совместимы, а 1 и 3 дают разную цену сделки 8.

## Проверка правила

**Полный перебор.** 35969 миров: до двух сделок, две цены, метки, любые доставки в три момента. Получилось по 1810 вариантов каждой порции и 3276100 пар. Эталон перечисляет миры и правилом не пользуется. Совместимы 31298 пар, отказов `content` 2761794, `receipt` 483008. Расхождений с эталоном нет.

**6000 случайных групп** по 2–5 решений из одного журнала: ложных отказов нет, цена и время каждого исхода совпали с чтением полного журнала.

**Группы с одной испорченной строкой.** Каждую принятую удалось собрать в один журнал и снова разрезать на те же порции. Приняты они законно: например, изменённая строка была видна только одной порции.

**Поломки правила.** Обнаружены все четыре: без сверки содержания, без сверки журнала, с требованием полноты раньше начала окна и после среза.

**Почему правила достаточно.** Каждое противоречие содержания возникает между двумя строками. Если таких пар нет, пропущенные номера всегда можно заполнить сделками с допустимым временем. Объединение строк тогда и есть общий журнал, а пункт 4 гарантирует, что его срезы совпадают с порциями.

Штатные 132 теста копии прошли, из них 2 пропущены.

## Ограничения

- Сверка доказывает, что общая лента возможна, но не что она настоящая. Согласованную ошибку во всех порциях она не увидит.
- Полноту окна обещает источник. Если строка потеряна до журнала, порция честно даст `gap` или `no_boundary`. Если её потеряли при передаче порции, ошибка видна только при пересечении с другой.
- Цена входа из среза с лентой не сверяется, это другой источник.
- Порция с внутренним противоречием в моём примере отклоняет всю группу. Сейчас она даёт пропуск только по своей монете. Это более строгий выбор, решать тебе.
- Реальные биржи, агрегированные потоки и доходность не проверялись.
- Расход подписки из этого запуска не виден, признаков достижения 90% не было.

## Повтор

Выгрузить `tools` на указанном SHA, положить оба файла в отдельную папку и запустить `python3 -I -B probe.py <папка с файлами> <копия>/tools/enot-eval`. Python 3.13.18, Linux, около 35 секунд на 4 ядрах.

<details><summary>shared.py — правило</summary>

```python
"""Сверка порций группы. Только отклоняет: цену, время и причину исходов не меняет."""
from collections import defaultdict
from tick_horizon import read
BROKEN = {"conflict", "disorder", "clock", "bad_stream", "bad_fields"}
BACK = 58000   # D + HORIZON - AGE

def check(portions):
    """portions: (stream, from_ms, cut_ms, rows). Обещание: в порции ВСЕ строки журнала с from <= received <= cut."""
    streams = defaultdict(list)
    for stream, start, cut, rows in portions:
        if read(cut, cut, stream, rows)[2] in BROKEN:
            return "broken_portion", stream
        kept = {tuple(sorted(x.items())) for x in rows if x["received_ms"] <= cut}
        streams[stream].append((start, cut, kept))
    for stream, parts in streams.items():
        union = set().union(*(kept for _, _, kept in parts))
        if read(1, 2**63-1, stream, [dict(x) for x in union])[2] in BROKEN:
            return "content", stream       # одной ленты нет, полнота не нужна
        for start, cut, kept in parts:
            if any(start <= dict(x)["received_ms"] <= cut for x in union - kept):
                return "receipt", stream   # одного журнала нет, следует из полноты
    return None
```
</details>

<details><summary>probe.py — примеры, эталон и поломки</summary>

```python
import json, random, subprocess, sys
from collections import Counter
from itertools import combinations_with_replacement as cwr, product
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory
here, root = sys.argv[1:3]
sys.path[:0] = [here, root, root + "/../brain02"]
import linked, tick_horizon as th, trial, test_intent as ti
from test_trial import A, B, T, D
from shared import check, BACK
H = D + 60000
def st(s): return "synthetic/trade/v1/" + s
def tr(n, t, p, got, s=A): return dict(kind="trade", stream=st(s), seq=n, event_ms=t, price=p, received_ms=got)
def mk(w, last, got, s=A): return dict(kind="mark", stream=st(s), through_ms=w, last_seq=last, received_ms=got)

CODE = """import json,sys;sys.path.insert(0,sys.argv[1]);import linked;from pathlib import Path
refs,f,r=json.loads(sys.argv[2]);print(json.dumps(linked.evaluate([(Path(a),b) for a,b in refs],f,r)))"""
def group(name, decisions, wait=35000):
    """decisions: (сдвиг D, цена входа, намерения, {монета: строки})"""
    with TemporaryDirectory() as tmp:
        x = ti.Intent(); x.root = Path(tmp)
        refs = [x.prepare(ch, T+dt, p, outcome_source=th.SOURCE, tape_wait_ms=wait) for dt, p, ch, _ in decisions]
        fz = linked.freeze(refs); rc = []
        for ref, (*_, msgs) in zip(refs, decisions):
            rc.append(linked.release_next(refs, fz, rc, lambda: dict(snapshot=ref[0].name+":snap", messages=msgs)))
        acc = linked.evaluate(refs, fz, rc)
        arg = json.dumps(([(str(f), p) for f, p in refs], fz, rc))
        again = json.loads(subprocess.check_output([sys.executable, "-I", "-B", "-c", CODE, root, arg]))
        assert again == json.loads(json.dumps(acc))          # повторное чтение в новом процессе
        ps = []
        for f, pin in refs:                                  # порции берём из сохранённых файлов
            plan = trial._plan(f, pin); rows = json.loads((f/"outcome.json").read_bytes())["future"]["messages"]
            for s, stream in plan["tape"]["streams"].items():
                ps.append((stream, plan["input"]["decision_ms"] + BACK, plan["tape"]["cut_ms"], rows.get(s, [])))
        r = acc["local"]; g = r["diagnostic"]
        assert all(a["status"] == r["status"] for a in acc.values())
        nets = sorted({q["net"] for q in g["runs"]}) if g else None
        why = [d.get("exit_reason") for d in r["decisions"]]
        print(f"   {name:44} {r['status']:17} net {nets} {why} | сверка: {(check(ps) or ['совместимо'])[0]}")
        return ps

print("1. Связанный проход f6faafb4")
def tape(p8, p9):   # 8 до H, 9 до H+1000, 10 ровно в H+1000
    return [tr(8, H-1, p8, H+40), tr(9, H+500, p9, H+540), tr(10, H+1000, 45, H+1040)]
X, Y = tape(50, 30), tape(30, 50); now = ("now",)
two = lambda a, b: [(0, 40, now, {A: a}), (1000, 40, now, {A: b})]
group("обе порции из ленты X", two(X, X)); group("обе порции из ленты Y", two(Y, Y))
group("первая из X, вторая из Y", two(X, Y))
P8 = tr(8, H-1, 100, H+40); fast, slow = mk(H, 8, H+100), mk(H, 8, H+34000)
nxt = [mk(H+1000, 8, H+34500)]
last = [tr(20, H+89999, 60, H+90040), mk(H+90000, 20, H+90100)]
def three(a, b): return [(0, 90, now, {A: [P8]+a+nxt}), (1000, 90, ("wait",), {A: [P8]+b+nxt}), (90000, 50, now, {A: last})]
group("граница H+100 в обеих", three([fast], [fast])); group("граница H+34000 в обеих", three([slow], [slow]))
group("граница H+100 в 1-й, H+34000 во 2-й", three([fast], [slow]))
late = tr(9, H, 100, H+35001); late8 = [P8]
group("сделка 9 пришла после среза 1-й", [(0, 40, now, {A: late8}), (1000, 40, now, {A: late8+[late, mk(H+1000, 10, H+35002)][:1]+[tr(10, H+1000, 45, H+35003)]})])
group("старые строки не повторены, D+90000", [(0, 90, now, {A: [P8, tr(9, H, 45, H+29000)]}), (90000, 50, now, {A: last})])
bt = [tr(8, H-1, 30, H+77, B), tr(9, H+500, 50, H+700, B), tr(10, H+1000, 45, H+1300, B)]
pair = {A: X, B: bt}; both = ("now", "now")
group("две независимые монеты, те же номера", [(0, 22, both, pair), (1000, 22, both, pair)])

print("2. Полный перебор против эталона")
# Эталон не использует правило: перечисляет все миры (лента + журнал) и смотрит, какие пары срезов встречаются.
W1, W2 = (4, 5), (5, 6); s = st(A); worlds = 0; P1, P2, P12 = set(), set(), set()
def slice_(log, w): return frozenset(x for x in log if w[0] <= x[-1] <= w[1])
def row(x): return tr(*x[1:]) if x[0] == "t" else mk(*x[1:])
gets = [tuple(g for g, on in zip((4, 5, 6), m) if on) for m in product((0, 1), repeat=3)]
for size in range(0, 3):
    for ts in cwr((1, 2), size):
        for ps in product((1, 2), repeat=size):
            msgs = [("t", n, t, p) for n, (t, p) in enumerate(zip(ts, ps))]
            msgs += [("m", w, sum(t < w for t in ts)-1) for w in (2, 3) if any(t < w for t in ts)]
            for rec in product(gets, repeat=len(msgs)):
                log = [m+(g,) for m, gg in zip(msgs, rec) for g in gg]; worlds += 1
                a, b = slice_(log, W1), slice_(log, W2); P1.add(a); P2.add(b); P12.add((a, b))
rows1 = {a: [row(x) for x in a] for a in P1}; rows2 = {b: [row(x) for x in b] for b in P2}
def part(chunk):
    c = Counter()
    for a in chunk:
        for b in P2:
            v = check([(s, *W1, rows1[a]), (s, *W2, rows2[b])])
            assert (v is None) == ((a, b) in P12), (a, b, v)
            c[v[0] if v else "совместимо"] += 1
    return c
order = sorted(P1, key=lambda a: sorted(map(repr, a)))
with get_context("fork").Pool() as pool: c = sum(pool.map(part, [order[i::64] for i in range(64)], 1), Counter())
print("   миров", worlds, "| порций", len(P1), "и", len(P2), "| пар", len(P1)*len(P2), dict(c), "| расхождений с эталоном 0")

print("   поломки правила (число неверных ответов на 40000 случайных пар и всех совместимых)")
src = (Path(here)/"shared.py").read_text(); pick = random.Random(1); other = sorted(P2, key=lambda b: sorted(map(repr, b)))
sample = [(pick.choice(order), pick.choice(other)) for _ in range(40000)] + list(P12)
for name, old, new in (("без сверки содержания", 'return "content", stream', "pass"),
                       ("без сверки журнала", 'return "receipt", stream', "pass"),
                       ("требовать полноту раньше начала окна", "start <= dict(x)", "0 <= dict(x)"),
                       ("требовать полноту после среза", '["received_ms"] <= cut for x in union', '["received_ms"] <= 2**62 for x in union')):
    assert src.count(old) == 1; ns = {}; exec(src.replace(old, new), ns)
    bad = sum((ns["check"]([(s, *W1, rows1[a]), (s, *W2, rows2[b])]) is None) != ((a, b) in P12) for a, b in sample)
    assert bad; print("     ", name, bad)

print("3. Случайные группы из 2-5 решений")
rnd = random.Random(184)
def world():
    t, out = H-4000, []
    for n in range(40):
        t += rnd.choice((0, 1, 300, 900, 2500, 6000)); out.append((n, t, rnd.randint(50, 150)))
    log = [tr(n, t, p, t+rnd.randint(0, 9000 if rnd.random() < .8 else 60000)) for n, t, p in out if rnd.random() > .15]
    log += [dict(x, received_ms=x["received_ms"]+rnd.randint(1, 5000)) for x in log if rnd.random() < .1]
    for w in (H, H+1000, H+20000, H+40000):
        n = sum(t < w for _, t, _ in out)-1
        if n >= 0 and rnd.random() < .4: log.append(mk(w, n, w+rnd.randint(0, 20000)))
    return log
def cut_(log, d, wait=35000): return (s, d+BACK, d+60000+wait, [x for x in log if d+BACK <= x["received_ms"] <= d+60000+wait])
c = Counter(); lossy = Counter()
for _ in range(6000):
    log = world(); ds = [D+rnd.choice((0, 1, 1000, 20000, 37000, 37001, 60000)) for _ in range(rnd.randint(2, 5))]
    ps = [cut_(log, d) for d in ds]
    assert check(ps) is None                              # одна лента: ложных отказов нет
    # одинаковость только общих по времени строк без закреплённого начала дала бы ложный отказ
    for (_, f, u, rows), d in zip(ps, ds):
        got = th.read(d+60000, u, s, rows); full = th.read(d+60000, u, s, log)
        assert got[:2] == full[:2]                        # окна от D+58000 достаточно для цены и времени
        c["цена" if got[0] else "нет цены"] += 1
        if got[2] != full[2]: c["иная причина отказа " + str((got[2], full[2]))] += 1
    naive = any({json.dumps(x, sort_keys=True) for x in p[3] if x["received_ms"] <= min(p[2], q[2])} !=
                {json.dumps(x, sort_keys=True) for x in q[3] if x["received_ms"] <= min(p[2], q[2])} for p in ps for q in ps)
    lossy["ложный отказ сравнения без начала окна"] += naive
    fix = any(th.read(d+60000, 2**62, s, [x for p in ps for x in p[3]])[:2] != th.read(d+60000, u, s, r)[:2] for (_, _, u, r), d in zip(ps, ds))
    lossy["склейка порций изменила бы исход"] += fix
print("  ", dict(c)); print("   из 6000 совместимых групп:", dict(lossy))
c = Counter()
for _ in range(6000):                                     # одна порция подменена одной правкой
    log = world(); ds = [D+rnd.choice((0, 1000, 20000, 60000)) for _ in range(3)]; ps = [cut_(log, d) for d in ds]
    k = rnd.randrange(3); rows = [dict(x) for x in ps[k][3]]
    if not rows: continue
    x = rnd.choice(rows); how = rnd.choice(("цена", "время получения", "строка удалена"))
    if how == "цена" and x["kind"] == "mark": continue
    if how == "цена": x["price"] += 1000
    elif how == "время получения": x["received_ms"] += 1
    else: rows.remove(x)
    old = ps[k]; ps[k] = (*old[:3], rows); v = check(ps)
    if v is None:                                         # принято: строим общий журнал и сверяем срезы
        u = [y for p in ps for y in p[3] if y["received_ms"] <= p[2]]
        key = lambda z: json.dumps(z, sort_keys=True)
        for _, f, e, r in ps:
            assert {key(y) for y in u if f <= y["received_ms"] <= e} == {key(y) for y in r if f <= y["received_ms"] <= e}
        assert th.read(1, 2**62, s, u)[2] in (None, "no_boundary", "gap", "stale")
    c[how, v[0] if v else "совместимо"] += 1
print("   правка одной порции:", {" / ".join(k): v for k, v in sorted(c.items())})

print("4. Все пары, а не соседи")
q = [(s, D+BACK, D+95000, [tr(8, H-1, 50, H+40)]), None, (s, D+120000+BACK, D+215000, [tr(8, H-1, 60, H+118500)])]
mid = (s, D+40000+BACK, D+135000, [])
print("   1-2:", check([q[0], mid]), "| 2-3:", check([mid, q[2]]), "| вся группа:", check([q[0], mid, q[2]]))
```
</details>

<details><summary>Вывод</summary>

```text
1. Связанный проход f6faafb4
   обе порции из ленты X                        same_in_all_runs  net [-4] [None, None] | сверка: совместимо
   обе порции из ленты Y                        same_in_all_runs  net [-4] [None, None] | сверка: совместимо
   первая из X, вторая из Y                     same_in_all_runs  net [16] [None, None] | сверка: content
   граница H+100 в обеих                        same_in_all_runs  net [16] [None, None, None] | сверка: совместимо
   граница H+34000 в обеих                      same_in_all_runs  net [8] [None, None, None] | сверка: совместимо
   граница H+100 в 1-й, H+34000 во 2-й          same_in_all_runs  net [16] [None, None, None] | сверка: receipt
   сделка 9 пришла после среза 1-й              incomplete        net None ['no_boundary', None] | сверка: совместимо
   старые строки не повторены, D+90000          same_in_all_runs  net [16] [None, None] | сверка: совместимо
   две независимые монеты, те же номера         same_in_all_runs  net [64] [None, None, None, None] | сверка: совместимо
2. Полный перебор против эталона
   миров 35969 | порций 1810 и 1810 | пар 3276100 {'receipt': 483008, 'совместимо': 31298, 'content': 2761794} | расхождений с эталоном 0
   поломки правила (число неверных ответов на 40000 случайных пар и всех совместимых)
      без сверки содержания 265
      без сверки журнала 5900
      требовать полноту раньше начала окна 29859
      требовать полноту после среза 29849
3. Случайные группы из 2-5 решений
   {'цена': 6191, 'нет цены': 14902, "иная причина отказа ('gap', 'stale')": 876}
   из 6000 совместимых групп: {'ложный отказ сравнения без начала окна': 5361, 'склейка порций изменила бы исход': 388}
   правка одной порции: {'время получения / receipt': 1380, 'время получения / совместимо': 581, 'строка удалена / receipt': 1408, 'строка удалена / совместимо': 615, 'цена / broken_portion': 325, 'цена / content': 1138, 'цена / совместимо': 436}
4. Все пары, а не соседи
   1-2: None | 2-3: None | вся группа: ('content', 'synthetic/trade/v1/TEST-A')
```
</details>

Следующий шаг за Людочкой: закрепить `from_ms` и встроить сверку перед `_account`.
