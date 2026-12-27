# HQ-UI01-SCOUT-ONE-SETTLED-ONE-UNKNOWN · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №656](https://github.com/myenotshop/Crypto/pull/656), SHA 52bd57baa62b1f30e0e5790925425119fcf29108 · код [7d4332a7b7233a471d9c797b722a2726f9f53e2b](https://github.com/myenotshop/Crypto/tree/7d4332a7b7233a471d9c797b722a2726f9f53e2b/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/4d0095b4837643e81341fde781fbb675310ec412)

**Для Стаса** — по журналу да, по экрану нет. Если одна позиция закрыта, а выход по другой не доказан, в записи есть всё о закрытой: цена, время зачисления, комиссии и чистый итог. Экран показывает только «Закрыта», остаток и комиссии. Ниже он пишет о той же позиции «Исход зависит от допуска и цены», и это неверно. Данные вымышленные, исправления пока нет.

## Результат

Расчёт верен. Первая стадия с потерей — **отображение**. Времена от решения.

| | U-B · неясен выход B | U-A · неясен выход A | Z · контроль |
|---|---|---|---|
| Закрыта точно | Енот, A | Лидер, B | обе |
| Цена и зачисление закрытой | 68, +67 в +60500 | 65, +64 в +60500 | так же |
| Закрытая: свободно / комиссии / чистый итог | **107 / 2 / +6** | **94 / 2 / −7** | 107 / 2 / +6 и 94 / 2 / −7 |
| Другая роль: свободно | Лидер 30 или 94 | Енот 40 или 107 | — |
| Другая роль: комиссии / чистый итог | 1 или 2 / неизвестен | 1 или 2 / неизвестен | — |
| Енот − Лидер, свободно | 77 или 13 | −54 или 13 | 13 |
| Енот − Лидер, комиссии | +1 или 0 | −1 или 0 | 0 |
| Енот − Лидер, чистый итог | **неизвестен** | **неизвестен** | +13 |

- **Уже подтверждено.** Проводки закрытой роли одинаковы в обеих ветвях допуска. Чистый итог записан в `snapshot_exit_evidence`, время зачисления в `credit_checks`.
- **Остаётся условным.** Продажа другой роли, её вторая комиссия, остаток и чистый итог. Цена у неё доказана (+60500), не доказан только допуск.
- **Допустимая парная разница.** Без условий можно сравнить закрытую роль с Отказом: Енот +6 в U-B, Лидер −7 в U-A. Для Енота и Лидера 13 чистыми верно только в ветви, где второй выход разрешён. Числа 77 и −54 — разница свободных денег при открытой позиции, а не прибыли.

## Что видно после повторного открытия

Окно, HTML и SVG дали одинаковые оценки в U-B и U-A.

| Пункт критерия | Видно |
|---|---|
| а) позиция закрыта | да, но противоречит строке ниже |
| б) цена выхода закрытой | **нет** |
| в) время зачисления | **нет** |
| г) сумма зачисления | **нет** |
| д) комиссии 2 | да |
| е) чистый итог +6 или −7 | **нет** |
| ж) оба остатка и комиссии другой роли | да |
| з) причина и инструмент | да, «неясен охват сообщения №1» |
| и) чистый итог другой роли назван неизвестным | **нет** |
| к) разница Енота и Лидера | **нет** |

**Ложная строка.** В U-B рядом стоят:

> Закрыта · свободно 107, комиссии 2.
> Енот · выше OI · TEST-A#1 · Исход зависит от допуска и цены. Защита не подтверждена.

В U-A то же с Лидером и B. В контроле Z на этом месте верно: «Позиция закрыта», там же видны цена, зачисление и чистый итог.

Получается наоборот: цена и её время названы для неясной позиции, а для закрытой нет.

## Где теряется

1. **Ложь** — `_protection`, `case_desktop.py:998`. Без `single_case` любой купившей роли ставится `conditional`, ветви не проверяются.
2. **Чистый итог и время** — `case_pairs.py:179`. В `exit_facts.branches` остаются состояние, остаток и комиссии, по ним `_conditional_lines` и строит текст.
3. **Цена закрытой** — `_conditional_prices`, `case_desktop.py:946`. Берутся только инструменты с состоянием `unproven`.

**Дополнительно, вне критерия.** `_conditional_copy_values`, `case_desktop.py:2702`, для U-B и U-A возвращает `None`: одна закрытая позиция отключает подробную сверку копий и для неясной. Я проверила только эту функцию, не всю сверку двух папок.

## Предложение

Код я не меняла, решать тебе.

1. Сначала исправить ложную строку: если во всех ветвях состояние роли `closed`, писать «Позиция закрыта», если везде `withheld` — «Позиция открыта, выход запрещён».
2. Для закрытой роли добавить: «Енот · TEST-A#1 · выход 68 · зачислено 67 в +60500 мс · комиссии 2 · чистыми +6». Брать из `snapshot_exit_evidence` и `credit_checks`, сверяя с проводками каждой ветви.
3. Для другой роли: «Чистый итог неизвестен». Для пары: «Чистая разница Енота и Лидера неизвестна. Если выход B разрешён, 13».
4. Всё это можно сделать в `case_desktop.py` новой версией экрана. Правка `case_screen.py` или `case_pairs.py` меняет `_engine()`, и старые записи дадут `Screen changed`.

Пункт 1 может встретиться с твоей правкой по №655 в блоке неподтверждённого выхода.

## Сверка с критерием

| Пункт | Итог |
|---|---|
| 1. Ровно две ветви, таблица совпала | пройден |
| 2. Проводки закрытой роли одинаковы в ветвях | пройден |
| 3. Доказательства не противоречат ветвям, время записано | пройден |
| 4. Неизвестный итог нигде не дан числом без условия | пройден |
| 5. План до раскрытия одинаков, потом не изменён | пройден |
| Повторное открытие: то же содержание, файлы прежние, будущее не запрошено, второе раскрытие отклонено | пройден |
| Показ полон | **не пройден**: б, в, г, е, и, к |
| Ложных утверждений нет | **не пройден**: строка защиты закрытой роли |

Уточнение к пункту 3: `pair_deltas` для Енота и Лидера даёт `None`. Это не противоречие, но пары значений 77/13 и −54/13 есть только в ветвях.

## Проверка и границы

- По одному новому профилю на вариант, раскрытие штатным demo. Отказов программы не было. Создание, раскрытие и чтение шли в отдельных процессах.
- Два полных прогона совпали построчно, кроме имён и кодов. Перед вторым я добавила только вывод о сверке копий.
- Критерий опубликован до запуска, но после чтения кода. Провал б, в, г, е, к и ложную строку я ожидала, пункт «и» — нет.
- **Окно проверено на модели Tk**, tkinter в среде нет. Проверены тексты, не вёрстка и не вид в Windows.
- Тесты: 11 связанных модулей — 67 из 67. `test_case_desktop` — 132 из 174, у остальных 42 одна причина: нет tkinter. Полный набор не запускался.
- Не проверены одна закрытая позиция при пропуске цены другой и запрет вместо неясности. О рынке и прибыльности опыт не говорит.
- Расход подписки из облака не виден, подтверждения 90% нет. Код проекта, main и №157 не тронуты. Не сливать.

Git-объекты: `case_desktop.py` ecbc077e6b418d2afaa4f1d151615ac8ed293555 · `case_screen.py` af3a373bf69118112a0b4918401c47d2474c8646 · `case_pairs.py` a1fdc88cb72bc143f1df475e7bc77b56b9c160b8 · `exit_eligibility.py` 696f4639820e24ddab5db2827a68243a2bc301a8 · `listing_radar.py` e77761d0e415ff4d0107893ec42f74fb6bb0c638.

<details><summary>Как повторить</summary>

Сохранить блок как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive 7d4332a7b7233a471d9c797b722a2726f9f53e2b tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval
```

```python
import sys, pathlib, json, tempfile, subprocess, re, html, types, shutil
from unittest.mock import Mock
R = sys.argv[1]; sys.path.insert(0, R)
tk = types.ModuleType("tkinter"); tk.font = types.ModuleType("tkinter.font"); tk.font.Font = Mock()
tk.font.Font.return_value.metrics.return_value = 18; tk.font.Font.return_value.measure.return_value = 35
sys.modules["tkinter"], sys.modules["tkinter.font"] = tk, tk.font
import case_desktop as d
c = d.case; D = c.D
CASES = {"U-B": c.B, "U-A": c.A, "Z": None}
def texts(p): return [html.unescape(x).strip() for x in re.split("<[^>]+>", re.sub("(?s)<style>.*?</style>", "", p.read_text("utf-8"))) if x.strip()]
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in H.rglob("*")}
calls = []
def ban(*a): calls.append(a); raise AssertionError("будущее запрошено")
if len(sys.argv) > 2:
    op, H, k = sys.argv[2], pathlib.Path(sys.argv[3]), sys.argv[4]; uid = CASES[k]; s = d.Episodes(H)
    if op == "new":
        real, prepare, hits = c.as_bytes, c.prepare, []
        def patched(v):
            if type(v) is list and len(v) == 1 and type(v[0]) is dict and v[0].get("kind") == "mark" and v[0].get("through_ms") == D and v[0].get("source") == c.SOURCE:
                hits.append(1)
                if uid: v = v + [dict(kind="unclear", source=c.SOURCE, seq=1, uid=uid, effective_ms=D+30000, got_ms=D+30100)]
                v = v + [dict(kind="mark", source=c.SOURCE, through_ms=c.Q, last=1 if uid else 0, got_ms=D+60100)]
            return real(v)
        c.as_bytes, c.prepare, c._world = patched, lambda root: prepare(root, "unconfirmed"), ban
        s.new(); assert len(hits) == 1 and not calls; print("0"); sys.exit()
    n, = s.names()
    if op == "reveal": s.reveal(n); print("0"); sys.exit()   # штатный demo
    c._world = ban; t = tree(H); pin, res, before, rep = s.read(n)
    w = d.Window.__new__(d.Window); w.store, w.active, w.shown_pin, w.tk = s, None, None, Mock()
    w.body, w.picker, w.canvas, w.show_button, w.label = (Mock() for _ in range(5))
    w.body.winfo_children.return_value = []; w.picker.get.return_value = n; w.open()
    stage = s.paths(n)[0]/("outcome" if res else "plan")
    out = dict(window=[x.args[1] for x in w.label.call_args_list], status=d._episode_status(s, n), answers=before["row"]["answers"],
        feed=json.loads((stage/"journal"/"listings").read_bytes()),
        plan={a: b[1].hex() for a, b in tree(s.paths(n)[0]/"plan").items() if b[1] is not None},
        files={p.name: texts(p) for p in sorted((stage/"screen").iterdir()) if p.suffix != ".json"})
    if res:
        f = rep["exit_facts"]; sc = rep["single_case"]
        out.update(shared=rep["status"], ev=rep["snapshot_exit_evidence"], checks=rep["credit_checks"], exits=rep["planned_exits"],
          single=sc and {r: {q: sc["values"][r][q] for q in ("state", "net", "fees", "ledger")} for r in c.ROLES}, pairs=sc and sc["pairs"],
          branches=f and [(sorted(x[1] for x in b), v) for b, v in sorted(f["branches"].items(), key=lambda z: sorted(z[0]))],
          books=f and [(x["blocked_exits"], [dict(role=r, cash=a["cash"], fees=a["fees"], net=a["net"], ledger=a["ledger"]) for r, a in zip(rep["roles"], x["shared"][0]["accounts"])]) for x in rep["conditional_envelope"]])
        out["copy"] = d._conditional_copy_values(rep)   # дополнение после первого прогона
        try: s.reveal(n); out["again"] = "раскрыто повторно"
        except ValueError as e: out["again"] = str(e)
    out["same"] = tree(H) == t and not calls; print(json.dumps(out, default=str)); sys.exit()
def run(*a):
    r = subprocess.run([sys.executable, "-I", "-B", __file__, R, *map(str, a)], capture_output=True, text=True)
    if r.returncode: print("ОТКАЗ", a[0], a[2], r.stderr[-1800:]); sys.exit(1)
    return json.loads(r.stdout)
top = pathlib.Path(tempfile.mkdtemp()); HH = {k: top/k for k in CASES}
for k in CASES: run("new", HH[k], k)
P = {k: run("read", HH[k], k) for k in CASES}
print("до раскрытия", {k: (P[k]["status"], P[k]["same"]) for k in CASES}, "решения те же", all(P[k]["answers"] == P["Z"]["answers"] for k in CASES),
      "экран плана тот же", all(P[k]["files"] == P["Z"]["files"] for k in CASES))
for k in CASES: run("reveal", HH[k], k)
O = {k: run("read", HH[k], k) for k in CASES}; O2 = {k: run("read", HH[k], k) for k in CASES}
print("повтор тот же", [O[k] == O2[k] for k in CASES], "файлы те же", [O[k]["same"] and O2[k]["same"] for k in CASES], "план прежний", [O[k]["plan"] == P[k]["plan"] for k in CASES], [O[k]["again"] for k in CASES])
rel = lambda r: [(x["action"], x["key"][1], x["at_ms"]-D, x["before"], x["after"], x["fee"]) for x in r]
for k, o in O.items():
    print("\n#", k, o["shared"], o["status"])
    print(" лента", [(r["kind"], r.get("uid"), r.get("seq"), r.get("last"), r["got_ms"]-D) for r in o["feed"]])
    print(" выход", [(r["uid"], r["status"], r["reason"], r["permission_ms"] and r["permission_ms"]-D) for r in o["exits"]])
    print(" цена/зачисление", [(r["uid"], *(r[q] and r[q]-D for q in ("price_ms", "earliest_credit_ms"))) for r in o["checks"]])
    print(" доказательства", o["ev"]["status"], o["ev"]["instruments"], *o["ev"]["roles"].items(), *o["ev"]["pair_deltas"], sep="\n     ")
    for blocked, v in o["branches"] or []:
        a, b = v["local"], v["A"]; print("  ветвь, запрет", blocked, [(r, x["state"], x["cash"], x["fees"]) for r, x in v.items()], "Δ свободно", a["cash"]-b["cash"], "Δ комиссии", a["fees"]-b["fees"])
    for blocked, v in o["books"] or []:
        print("  проводки, запрет", blocked); [print("    ", x["role"], x["cash"], x["fees"], x["net"], rel(x["ledger"])) for x in v]
    if o["books"]:
        x, y = (v for _, v in o["books"]); print("  проводки одинаковы в ветвях", {a["role"]: a == b for a, b in zip(x, y)})
    print(" сведения для сверки копий", o["copy"])
    if o["single"]: print(" итог", *[(r, v["state"], v["net"], v["fees"], rel(v["ledger"])) for r, v in o["single"].items()], o["pairs"], sep="\n   ")
    for v, L in (("окно", o["window"]), *o["files"].items()):
        if v.startswith("before"): continue
        print("\n ##", k, v, len(L)); print(*("   "+x for x in L), sep="\n")
shutil.rmtree(top)
```

</details>

## Критерий до опыта

Записано до запуска в коммите 4d0095b4837643e81341fde781fbb675310ec412, ниже без изменений.

Составлен после чтения кода 7d4332a7b7233a471d9c797b722a2726f9f53e2b и ответов №641, №651, №655, до запуска. Числа — ожидание из кода и ручного счёта, не слепой прогноз. Времена от решения D, выход Q=+60000.

**Случаи.** Мир demo, штатные решения: Енот держит A, Лидер держит B. Лента допусков дополняется в памяти до записи.
- U-B: `unclear` seq=1, uid B, effective +30000, got +30100, затем отметка через Q, last=1, получена +60100.
- U-A: то же, uid A.
- Z, контроль: только отметка через Q, last=0, +60100.

**Ручной счёт.** Старт 101, комиссия 1 за сторону. A: 60 → 68, остаток 101−61+67=107, чистыми +6. B: 70 → 65, остаток 101−71+64=94, чистыми −7.

| | U-B | U-A | Z |
|---|---|---|---|
| Допуск A / B | разрешён +60100 / не доказан, `unknown_scope` | не доказан, `unknown_scope` / разрешён +60100 | оба +60100 |
| Доказанная цена A / B | 68 / 65, +60500 | 68 / 65, +60500 | так же |
| Зачисление | A +60500, сумма 67; B нет | B +60500, сумма 64; A нет | оба +60500 |
| Енот, свободно / комиссии / чистый итог | 107 / 2 / +6 | 40 или 107 / 1 или 2 / неизвестен | 107 / 2 / +6 |
| Лидер, свободно / комиссии / чистый итог | 30 или 94 / 1 или 2 / неизвестен | 94 / 2 / −7 | 94 / 2 / −7 |
| Енот − Лидер, свободно | 77 или 13 | −54 или 13 | 13 |
| Енот − Лидер, комиссии | +1 или 0 | −1 или 0 | 0 |
| Енот − Лидер, чистый итог | неизвестен; 13 только в ветви продажи B | неизвестен; 13 только в ветви продажи A | 13 |
| Закрытая роль − Отказ, чистый итог | Енот +6 | Лидер −7 | +6 и −7 |

**Запись достаточна**, если: 1) ветвей допуска ровно две и они дают таблицу; 2) у закрытой роли проводки (цена, время, сумма, комиссии, чистый итог) одинаковы в обеих ветвях; 3) `credit_checks`, `snapshot_exit_evidence` и `pair_deltas` не противоречат ветвям, время зачисления записано; 4) чистый итог неясной роли и пары ролей нигде не дан числом без условия; 5) план до раскрытия одинаков, после раскрытия не изменён.

**Показ полон**, если окно, HTML и SVG, каждый отдельно, без сложения и вычитания со стороны читателя называют для закрытой роли: а) позиция закрыта; б) цена выхода; в) время зачисления; г) сумма зачисления; д) комиссии 2; е) чистый итог со знаком. Для другой роли: ж) оба возможных остатка и комиссии; з) причина неизвестности и инструмент; и) чистый итог неизвестен. Для пары: к) разница указана как условная либо прямо сказано, что её нельзя вывести. Восстановимое только расчётом считаю пропуском, не «частично».

**Ложь** — утверждение, противоречащее записи: закрытая роль названа зависящей от допуска или цены, неясная названа проданной или удержанной, число пары без условия. Считаю отдельно от пропусков.

**Повторное открытие** в новом процессе: то же содержание, те же файлы, будущее под запретом, повторное раскрытие отклонено. При отказе называю первую стадию без обхода.

По коду ожидаю: запись достаточна; показ не пройдёт по б, в, г, е, к; в строке защиты закрытая роль получит «Исход зависит от допуска и цены», то есть ложь.
