# HQ-UI01-SCOUT-LATE-EXIT-STOP-DELIVERY · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №643](https://github.com/myenotshop/Crypto/pull/643), SHA eb754218b0f689a92e1b1c2a8303615690e4e075 · код [c63d7ad16230f794ab0966eeca7a27dd9dbaebef](https://github.com/myenotshop/Crypto/tree/c63d7ad16230f794ab0966eeca7a27dd9dbaebef/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/4c0c87cda1669932185ceceaa2bbdebb4afdcdc7)

**Для Стаса** — пока сообщение о запрете B не пришло, не доказано ничего ни для B, ни для A: видно, что одного сообщения не хватает, но неизвестно, о какой монете оно. Если оно пришло не позже срока, B остаётся на руках, а A продаётся с теми же деньгами, только зачисление ждёт этого сообщения. Если на 1 мс позже срока, программа вообще не создаёт запись. Причину она в окне не называет. Данные вымышленные, исправления пока нет.

## Результат

Времена от решения. Запрет B действует с +30000, плановый выход +60000, отметка полноты получена +60100, срок допуска +61000 включительно.

| | Контроль | +60999 | +61000 | +61001 |
|---|---|---|---|---|
| Сообщение о запрете получено | +30100 | +60999 | +61000 | после срока |
| План | создан | создан | создан | **отказ при подготовке** |
| B, выход | запрещён, доказано +60100 | запрещён, +60999 | запрещён, +61000 | записи нет |
| A, выход | разрешён, доказано +60100 | разрешён, **+60999** | разрешён, **+61000** | записи нет |
| A, цена 68 доказана | +60500 | +60500 | +60500 | — |
| A, зачисление | +60500 | **+60999** | **+61000** | — |

**Подтверждённые проводки** одинаковы в контроле, +60999 и +61000, отличается только время выхода A:

- Енот: A 101 → 40, B пропущена из-за нехватки средств, выход A 40 → 107. Комиссии 2, чистыми +6.
- Лидер: B 101 → 30, комиссия 1. Позиция открыта, продажи нет, итог неизвестен. Цена 65 доказана +60500, в деньги не вошла.
- Отказ: 101, комиссий 0.

## Какой вывод допустим к +61000

Штатная функция допуска, отдельно от сохранённых записей:

| Лента | Срез | A | B |
|---|---|---|---|
| +60999 и +61000 | до прихода сообщения | не доказано, `gap` | не доказано, `gap` |
| +60999 и +61000 | +61000 | разрешён | запрещён |
| +61001 | +61000 | **не доказано, `gap`** | **не доказано, `gap`** |

- **Влияние на A есть.** Нумерация допусков общая для всех инструментов. Отметка обещает сообщение №1, его нет, и отличить запрет B от запрета A нельзя. Задержка A верная, это не ошибка.
- **Действие запрета не доказывает его.** Он действовал с +30000, но до получения сообщения ни «продано», ни «запрещено» писать нельзя.
- При +61001 к сроку допустимо только «допуск A и B неизвестен». Цены этого не меняют. Проводок в этом варианте нет, потому что нет записи.

## Отказ при +61001

- **Стадия:** подготовка, `prepare → freeze → _bind → resolve`, `listing_radar.py:222`, `Outside registered capture`. До раскрытия, обращений к будущему 0. Я его не обходила.
- **Следы:** остались снимок, минута, ответы трёх ролей и журнал допусков с сообщением +61001. Нет `frozen`, экрана и квитанций плана.
- **Окно при создании:** «Создание не подтверждено. Результат скрыт».
- **После открытия:** «Неполная запись. Результат скрыт», в списке «Не проверено · неполная запись · остаток возможен». Раскрытие отклоняется.
- Это отказ от всей записи, а не вывод о допуске. Отличить его от прерванного сохранения по окну нельзя.

## Что объясняют окно и копии

| Сведение | Окно | HTML и SVG |
|---|---|---|
| B: действие, получение и доказательство раздельно | да | да |
| A: допуск подтверждён +60999 или +61000 | да | **нет**, только время зачисления |
| A: «Ждали подтверждения допуска» | да | **нет** |
| Почему A ждала: не хватало сообщения №1 общей ленты | **нет** | **нет** |
| +61001: сообщение пришло после срока | **нет** | файлов нет |

В HTML и SVG зачисление A сдвигается с +60500 на +60999 без объяснения. Связь с сообщением о B нигде не названа.

## Сверка с критерием

| Пункт | Итог |
|---|---|
| 1. Отличается только время и место одного сообщения, экраны до раскрытия равны | пройден с уточнением ниже |
| 2. Таблица ожиданий, суммы и комиссии равны | пройден |
| 3. Отказ +61001 назван по стадии и следам | пройден |
| 4. На срезе +61000 `gap` для A и B | пройден |
| 5. Повторное открытие: файлы прежние, будущее не запрошено | пройден |
| 6. Показ полон | **не пройден** |

Уточнение к пункту 1: в файлах ролей различаются ещё служебные времена запуска `began_ns`, `ended_ns` и зависящие от них коды. Решения и причины равны.

## Предложение

Код я не меняла, решать тебе.

1. В карточке A при ожидании допуска называть причину: «Отметка полноты пришла +60100 мс, но сообщения №1 не было до +60999 мс. До этого допуск A и B не был доказан». Перенести в HTML и SVG. Для копий нужна новая версия экрана.
2. Отказ +61001 сделать распознаваемым: «Сообщение ленты допусков получено +61001 мс, срок +61000 мс. План не создан. Продажи и списания нет». Сверять с журналом, как остальные отказы подготовки.
3. Проверку на строке 222 не ослаблять. Лучше решить, что сборщик закрывает журнал по сроку, а опоздавшее сообщение хранит отдельно. По коду журнал без опоздавшей строки дал бы сохранённый эпизод с неизвестным допуском, а с ней эпизода нет. Такой вариант я **не запускала**.

Начала бы с пункта 1.

## Проверка и границы

- По одному профилю на вариант, создание, чтение и раскрытие в отдельных процессах. Сдвиг сделан в памяти до записи журнала. Имя эпизода сделано одинаковым для удобства, на расчёты оно не влияет.
- Первый прогон остановила ошибка моего сценария: он пробовал повторное раскрытие на ещё закрытом плане. Исправила, критерий не менялся. Затем три полных прогона, два последних совпали построчно, кроме кодов.
- **Окно проверено на модели Tk**, tkinter в среде нет. Вёрстка и вид в Windows не проверены. Сверка двух профилей через «Сверить» не проверялась: это твоя часть по №641. Под копиями здесь понимаю HTML и SVG.
- Тесты: 9 модулей о допуске, выходе, парах и балансе — 58 из 58. `test_case_desktop` — 129 из 167, у остальных 38 одна причина: нет tkinter. Полный набор не запускался.
- Критерий опубликован до запуска, но после чтения кода, провал пункта 6 я ожидала.
- О рынке, частоте таких задержек и прибыльности опыт не говорит. Расход подписки из облака не виден, подтверждения 90% нет. Код проекта, main и №157 не тронуты. Не сливать.

Git-объекты: `case_desktop.py` 19310275bef70ff77219ef41a118d56e9b76c894 · `case_screen.py` af3a373bf69118112a0b4918401c47d2474c8646 · `listing_radar.py` e77761d0e415ff4d0107893ec42f74fb6bb0c638 · `entry_eligibility.py` 4568b5636d3a0775559f400a4db4cc645307534c · `exit_eligibility.py` 696f4639820e24ddab5db2827a68243a2bc301a8.

<details><summary>Как повторить</summary>

Сохранить блок как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive c63d7ad16230f794ab0966eeca7a27dd9dbaebef tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval
```

```python
import sys, pathlib, json, tempfile, subprocess, shutil, types, traceback, datetime as dt
from unittest.mock import Mock
R = sys.argv[1]; sys.path.insert(0, R)
tk = types.ModuleType("tkinter"); tk.font = types.ModuleType("tkinter.font"); tk.filedialog = types.ModuleType("tkinter.filedialog")
tk.font.Font = Mock(); tk.font.Font.return_value.metrics.return_value = 18; tk.font.Font.return_value.measure.return_value = 35
for m, v in (("tkinter", tk), ("tkinter.font", tk.font), ("tkinter.filedialog", tk.filedialog)): sys.modules[m] = v
import case_desktop as d
c = d.case; D = c.D; CUT = 61000
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in H.rglob("*")}
calls = []
def ban(*a): calls.append(a); raise AssertionError("будущее запрошено")
def window(s, n):
    w = d.Window.__new__(d.Window); w.store, w.active, w.shown_pin, w.tk = s, None, None, Mock()
    w.body, w.picker, w.canvas, w.show_button, w.label = Mock(), Mock(), Mock(), Mock(), Mock()
    w.body.winfo_children.return_value = []; w.picker.get.return_value = n; return w
said = lambda w: [x.args[1] for x in w.label.call_args_list]
def shift(got):
    """Только got_ms stop_exit, до записи и опечатывания."""
    real = c.as_bytes
    def patched(v):
        if type(v) is list and any(type(r) is dict and r.get("kind") == "stop_exit" for r in v):
            v = sorted([dict(r, got_ms=D+got) if r["kind"] == "stop_exit" else r for r in v], key=lambda r: r["got_ms"])
        return real(v)
    c.as_bytes = patched
if len(sys.argv) > 2:
    op, H, x = sys.argv[2], pathlib.Path(sys.argv[3]), sys.argv[4]; s = d.Episodes(H)
    if op == "new":
        prepare = c.prepare; c.prepare = lambda root: prepare(root, "held-b"); c._world = ban
        d.datetime = Mock(); d.datetime.now.return_value = dt.datetime(2026, 12, 27); d.uuid = Mock(); d.uuid.uuid4.return_value.hex = "a"*32
        if x != "-": shift(int(x))
        out = {}; make = s.new
        def new():
            try: return make()
            except Exception as e:
                out["err"] = [type(e).__name__, str(e)]; out["at"] = [f.name for f in traceback.extract_tb(e.__traceback__)][2:]; raise
        s.new = new; w = window(s, ""); w.picker.set.side_effect = lambda n: setattr(w.picker.get, "return_value", n)
        w.new(); out.update(said=said(w), calls=len(calls)); print(json.dumps(out)); sys.exit()
    n, = s.names()
    if op == "reveal": s.reveal(n); print("0"); sys.exit()
    c._world = ban; t = tree(H); w = window(s, n); w.open(); out = dict(name=n, window=said(w), status=d._episode_status(s, n), button=str(w.show_button.configure.call_args))
    J = s.sessions/n/"plan"/"journal"
    out["feed"] = json.loads((J/"listings").read_bytes())
    try:
        pin, res, before, rep = s.read(n); out.update(pin=pin, res=res)
        for p in H.rglob("screen/*.[sh][vt]*"): out[p.name] = p.read_text("utf8")
        if res:
            out.update(rep=rep, reqs=rep["attempts"], sales=rep["planned_exits"], checks=rep["credit_checks"], ledger={k: v["ledger"] for k, v in rep["single_case"]["values"].items()},
                values={k: [v["state"], v["net"], v["fees"], c._drawdown(v["valuation"]["drawdown"])] for k, v in rep["single_case"]["values"].items()})
    except Exception as e: out["read"] = [type(e).__name__, str(e)]
    if out.get("res") or "read" in out:  # закрытый план не трогаем
        try: s.reveal(n); out["again"] = "раскрыто"
        except Exception as e: out["again"] = [type(e).__name__, str(e)]
    out["same"] = tree(H) == t and not calls
    print(json.dumps(out, default=str)); sys.exit()
def run(*a):
    r = subprocess.run([sys.executable, "-I", "-B", __file__, R, *map(str, a)], capture_output=True, text=True)
    if r.returncode: print("СБОЙ", a, r.stderr[-1800:]); sys.exit(1)
    return json.loads(r.stdout)
top = pathlib.Path(tempfile.mkdtemp()); V = dict(K="-", V1=60999, V2=61000, V3=61001); B, O, P = {}, {}, {}
for k, x in V.items():
    H = top/k; m = run("new", H, x); B[k] = run("read", H, "-"); P[k] = {p: v[1] for p, v in tree(H).items()}
    print("\n#", k, "создание", {q: m.get(q) for q in ("err", "at", "calls")}, "| окно:", m["said"][:3] if m.get("err") else "план показан")
    print(" лента", [(r["kind"], r.get("last", r.get("seq")), r["got_ms"]-D) for r in B[k]["feed"]])
    if m.get("err"):
        O[k] = B[k]; print(" файлы", sorted(p for p, v in P[k].items() if v is not None)); print(" открытие", {q: B[k].get(q) for q in ("window", "status", "read", "again", "same", "button")}); continue
    print(" до раскрытия", B[k]["status"], "как у K:", {e: B[k][f"before.{e}"] == B["K"][f"before.{e}"] for e in ("svg", "html")}, "чтение без изменений", B[k]["same"])
def flat(v, p=""):
    if isinstance(v, (dict, list)):
        for q, w in (v.items() if isinstance(v, dict) else enumerate(v)): yield from flat(w, f"{p}/{q}")
    else: yield p, v
for k in ("V1", "V2", "V3"):
    for p in sorted(set(P["K"]) & set(P[k])):
        a, b = P["K"][p], P[k][p]
        if a != b and p.endswith(".json"):
            a, b = dict(flat(json.loads(a))), dict(flat(json.loads(b))); print(" отличия", k, p.split("aaaaaaaaaa/")[-1], [q for q in a|b if a.get(q) != b.get(q)][:8])
        elif a != b: print(" отличия", k, p.split("aaaaaaaaaa/")[-1])
for k, x in V.items():
    if k == "V3": continue
    H = top/k; run("reveal", H, "-"); O[k] = o = run("read", H, "-")
    assert o["pin"] == B[k]["pin"]
    print("\n##", k, "после раскрытия", o["status"], "повтор", o["again"], "файлы те же и будущее не запрошено", o["same"], "исход", o["res"][:12])
    for r in o["reqs"]: print(" вход", r["uid"], r["status"], r["proof_ms"]-D)
    for r in o["sales"]: print(" выход", r["uid"], r["status"], r["reason"], r["permission_ms"] and r["permission_ms"]-D, "строка", r["permission_index"])
    for r in o["checks"]: print(" зачисление", r["uid"], {q: r[q] and r[q]-D for q in ("price_ms", "permission_ms", "earliest_credit_ms")})
    for role, rows in o["ledger"].items(): print(" ", role, o["values"][role], [(r["action"], r["key"][1], r["at_ms"]-D, r["before"], r["after"], r["fee"]) for r in rows])
print("\nполное отличие отчётов от K")
def diff(a, b, p=""):
    if type(a) != type(b): yield p, a, b
    elif isinstance(a, dict):
        for q in sorted(set(a)|set(b)): yield from diff(a.get(q), b.get(q), p+"/"+q)
    elif isinstance(a, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)): yield from diff(x, y, f"{p}/{i}")
    elif a != b: yield p, a, b
for k in ("V1", "V2"):
    print(k); [print("  ", str(q)[:230]) for q in diff(O["K"]["rep"], O[k]["rep"])]
for k in ("K", "V1", "V2"):
    print("\nОКНО", k); [print("  ", x.replace("\n", "\n     ")) for x in O[k]["window"] if k == "K" or x not in O["K"]["window"]]
import re
text = lambda t: [z.strip() for z in re.split(r"<[^>]+>", t) if z.strip()]
for k in ("V1", "V2"):
    for q in ("after.svg", "after.html"): print("ФАЙЛ", k, q, [z for z in text(O[k][q]) if z not in text(O["K"][q])])
for k in ("K", "V1", "V2"):
    for q in ("after.svg", "after.html"): print("слова о допуске", k, q, [z for z in text(O[k][q]) if "опуск" in z or "Ждали" in z])
print("\nдиагностика штатной функции допуска, лента V3, без записи")
for k in V:
    f = O[k]["feed"]
    for cut in (60100, 60998, 61000, 61001):
        ev, mk, pre = c.lr._read(c.PLAN, f, D+cut)
        print(" ", k, "срез", cut, {u: c.lr.entry.verdict(c.PLAN.initial, ev, mk, u, c.Q, closing=True) for u in (c.A, c.B)})
sale = c.lr.closing.decisions(c.PLAN, O["V3"]["feed"], [dict(status="allowed", at_ms=D, uid=u, snapshot=c.SID, roles=[]) for u in (c.A, c.B)], c.lr._read)
print("  decisions V3", [(r["uid"], r["status"], r["reason"], r["permission_ms"]) for r in sale])
shutil.rmtree(top)
```

</details>

## Критерий до опыта

Записано до запуска в коммите 4c0c87cda1669932185ceceaa2bbdebb4afdcdc7, ниже без изменений.

Составлен после чтения кода c63d7ad16230f794ab0966eeca7a27dd9dbaebef и до запуска. Ожидания взяты из кода, это не слепой прогноз. Все времена от решения D. Плановый выход +60000, срок доказательства допуска +61000 включительно.

**Варианты.** K — штатный held-b × demo, сообщение stop_exit B получено +30100. V1, V2, V3 — то же сообщение получено +60999, +61000, +61001. Меняется только got_ms в памяти перед записью журнала допусков, строки идут в порядке получения. Каждый вариант в своём профиле.

| Ожидание | K | V1 | V2 | V3 |
|---|---|---|---|---|
| Создание плана | да | да | да | отказ `Outside registered capture` |
| Допуск B | запрещён, доказан +60100 | запрещён, +60999 | запрещён, +61000 | записи нет |
| Допуск A | разрешён, доказан +60100 | разрешён, +60999 | разрешён, +61000 | записи нет |
| Зачисление A (цена доказана +60500) | +60500 | +60999 | +61000 | нет |
| Енот, свободно | 107 | 107 | 107 | нет |
| Лидер, свободно | 30, B открыта | то же | то же | нет |

**Пройдено, если**

1. Журналы допусков различаются только got_ms одного сообщения и местом его строки. Решения, цены, снимок и экран до раскрытия одинаковы.
2. Таблица подтверждена записями. Суммы проводок и комиссии K, V1, V2 равны, отличается только время зачисления A.
3. V3 не обходится. Названы стадия, оставшиеся файлы, поведение окна и повторного открытия. Раскрытия и обращения к будущему нет.
4. Отдельно, без записи и без проводок, штатная функция допуска получает ленту V3 на срезе +61000. Ожидаю `unproven / gap` и для A, и для B: пропущенный номер один на всю ленту, и до его прихода неизвестно, к какому инструменту он относится. Это диагностика вывода, а не результат сохранённого эпизода.
5. Повторное открытие не меняет файлы и не обращается к будущему.
6. **Показ.** Проверяются окно, HTML и SVG. Для B раздельно видны действие запрета, получение и доказательство. Для A видно, что зачисление ждало допуска, и названа причина: не хватало сообщения ленты допусков. Для V3 видно, что сообщение пришло после срока. По коду ожидаю, что причина ожидания A и причина отказа V3 не названы.
