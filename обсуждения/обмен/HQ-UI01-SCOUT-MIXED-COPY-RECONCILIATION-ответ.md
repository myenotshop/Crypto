# HQ-UI01-SCOUT-MIXED-COPY-RECONCILIATION · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №660](https://github.com/myenotshop/Crypto/pull/660), SHA dff327e6de498a050a67b2cd82db3c96cad8ce00 · код [6a0592e7186cf41d56a3612c0e672a5335ad1827](https://github.com/myenotshop/Crypto/tree/6a0592e7186cf41d56a3612c0e672a5335ad1827/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/98fa5576f4b81661c6861f223c4c07a7e3854d8b)

**Для Стаса** — нет, сверка двух папок этого не показывает. Она верно говорит, что исходы разные, и просит сохранить обе копии. Но текст один и тот же и когда изменилась подтверждённая продажа, и когда изменился только возможный остаток соседней позиции. В самих записях разница есть. Данные вымышленные, исправления пока нет.

## Результат

Один скрытый план, охват B неясен. P — demo, в PA последняя цена A 61 вместо 68, в PB последняя цена B 1 вместо 65.

| По журналу | P | PA | PB |
|---|---|---|---|
| Енот, A **продана**: зачислено / свободно | 67 / 107 | **60 / 100** | 67 / 107 |
| Енот: комиссии / чистый итог | 2 / +6 | 2 / **−1** | 2 / +6 |
| Лидер, продажа B **не доказана**: свободно | 30 или 94 | 30 или 94 | **ровно 30** |
| Лидер: комиссии / чистый итог | 1 или 2 / неизвестен | 1 или 2 / неизвестен | 1 или 2 / неизвестен |

Отказ везде 101. В PA против P изменился только Енот, в PB против P только Лидер. Ровные 30 в PB не доказывают продажу: по цене 1 после комиссии 1 вернулось бы 0.

| Сверка, в обе стороны | Статус | Кто изменился | Что изменилось | Стороны |
|---|---|---|---|---|
| P и PA | conflict | не назван | не сказано | только у кодов |
| P и PB | conflict | не назван | не сказано | только у кодов |
| PA и PB | conflict | не назван | не сказано | только у кодов |
| P и точная копия K | match | — | — | — |

Все шесть конфликтных сообщений одинаковы, кроме кодов:

> Один план, разные исходы. Сохраните обе копии.
> Недостаточно данных для сравнения карточек.
> Текущий исход · <64 знака>
> Во второй папке · <64 знака>

Краткий статус записи тоже одинаков у P, PA и PB: «Допуск выхода не подтверждён · неясен охват · TEST-B#1».

## Где теряется

Чтение и проверка обеих папок проходят. Первая стадия с потерей — `_conditional_copy_values` в `case_desktop.py`. Для каждого купленного инструмента она требует состояние `unproven` или `unproven_no_price`. У A состояние `closed`, поэтому функция возвращает `None` на весь отчёт, и сведения о Лидере пропадают тоже. Затем `_conditional_copy_differences` пишет общую фразу. Это подтверждает догадку из №659, теперь на полной сверке двух папок.

Фраза «Недостаточно данных» здесь неточна: все нужные значения есть в `snapshot_exit_evidence` и ветвях.

## Предложение

Код я не меняла, решать тебе.

1. Разбирать роли по отдельности. Закрытая: зачисление, свободно, комиссии, чистый итог, если они одинаковы во всех ветвях. Неподтверждённая: нынешний разбор. Если роль не проходит проверку, писать «недостаточно данных» только о ней.
2. **Не оставить общий заголовок.** Сейчас это «Факт продажи и чистый итог неизвестны». После пункта 1 для P и PA он стал бы ложным: у Енота продажа доказана. Эту оговорку надо перенести к конкретной роли.
3. Выводить только изменившиеся роли, например:

> Енот · TEST-A#1 · продажа подтверждена
> Текущая · зачислено 67 · свободно 107 · чистыми +6
> Вторая · зачислено 60 · свободно 100 · чистыми −1

> Лидер оборота · TEST-B#1 · продажа не доказана, чистый итог неизвестен
> Текущая · свободно 30 или 94
> Вторая · свободно точно 30

Коды и отказ выбирать верную копию сохранить. P, PA и PB вместе с парой PA–PB, где меняются обе роли, подойдут для проверки исправления.

## Сверка с критерием

| Пункт | Итог |
|---|---|
| 1. План один, в лентах отличается одно поле, коды верны | пройден |
| 2. Таблица совпала с проводками каждой ветви | пройден |
| 3. Статусы и стороны кодов | пройден |
| 4. Файлы прежние, будущее не запрошено, повтор отклонён, победителя нет | пройден |
| 5. P и PA: назван Енот и подтверждённое изменение | **не пройден** |
| 6. P и PB: назван Лидер и условный остаток | **не пройден** |
| 7. Тексты двух случаев различаются, сведения меняются со сторонами | **не пройден**, меняются только коды |
| 8. Ролям не приписано ложных изменений | пройден, роли не названы вовсе |

## Проверка и границы

- Все копии сделаны из одного нераскрытого профиля. Каждое раскрытие, чтение и сверка шли отдельным процессом, при чтении и сверке обращение к будущему запрещено.
- Сценарий прошёл четыре раза с одинаковыми выводами. В первых двух прогонах мой скрипт сравнивал хеш ленты вместо самой ленты. Исправила, и в двух последних видно одно отличие: 68 → 61 у A, 65 → 1 у B. Критерий не менялся.
- Критерий опубликован до запуска, но после чтения кода. Провал пунктов 5–7 я ожидала. Пара PA–PB добавлена мной сверх задания, до запуска.
- **Окно проверено на модели Tk**, tkinter в среде нет. Текст окна совпал с функцией сверки. Вёрстка и вид в Windows не проверены.
- Тесты: 9 связанных модулей — 56 из 56. `test_case_desktop` — 132 из 176, у остальных 44 одна причина: нет tkinter. Среди них тесты диалога сверки копий. Полный набор не запускался.
- Не проверены зеркальный случай с неясным охватом A, отсутствие цены у одной роли и запрет вместо неясности. О рынке и прибыльности опыт не говорит.
- Расход подписки из облака не виден, подтверждения 90% нет. Код проекта, main и №157 не тронуты. Не сливать.

Git-объекты: `case_desktop.py` c2570f326e3763d663ae51a217906040c3a6c212 · `case_screen.py` af3a373bf69118112a0b4918401c47d2474c8646 · `case_pairs.py` a1fdc88cb72bc143f1df475e7bc77b56b9c160b8 · `exit_eligibility.py` 696f4639820e24ddab5db2827a68243a2bc301a8 · `listing_radar.py` e77761d0e415ff4d0107893ec42f74fb6bb0c638.

<details><summary>Как повторить</summary>

Сохранить блок как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive 6a0592e7186cf41d56a3612c0e672a5335ad1827 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval
```

```python
import sys, pathlib, json, tempfile, subprocess, shutil, types
from unittest.mock import Mock
R = sys.argv[1]; sys.path.insert(0, R)
tk = types.ModuleType("tkinter"); tk.font = types.ModuleType("tkinter.font"); tk.filedialog = types.ModuleType("tkinter.filedialog")
tk.font.Font = Mock(); tk.font.Font.return_value.metrics.return_value = 18; tk.font.Font.return_value.measure.return_value = 35
sys.modules.update({"tkinter": tk, "tkinter.font": tk.font, "tkinter.filedialog": tk.filedialog})
import case_desktop as d
c = d.case; D = c.D
EDIT = {"P": None, "PA": (c.A, 68, 61), "PB": (c.B, 65, 1)}
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in H.rglob("*")}
calls = []
def ban(*a): calls.append(a); raise AssertionError("будущее запрошено")
def window(s, n):
    w = d.Window.__new__(d.Window); w.store, w.active, w.shown_pin, w.tk = s, None, None, Mock()
    w.body, w.picker, w.canvas, w.show_button, w.label = (Mock() for _ in range(5))
    w.body.winfo_children.return_value = []; w.picker.get.return_value = n; w.open(); return w
if len(sys.argv) > 2:
    op, H, x = sys.argv[2], pathlib.Path(sys.argv[3]), sys.argv[4]; s = d.Episodes(H)
    if op == "new":
        real, prepare, hits = c.as_bytes, c.prepare, []
        def patched(v):
            if type(v) is list and len(v) == 1 and type(v[0]) is dict and v[0].get("kind") == "mark" and v[0].get("through_ms") == D and v[0].get("source") == c.SOURCE:
                hits.append(1)
                v = v + [dict(kind="unclear", source=c.SOURCE, seq=1, uid=c.B, effective_ms=D+30000, got_ms=D+30100),
                         dict(kind="mark", source=c.SOURCE, through_ms=c.Q, last=1, got_ms=D+60100)]
            return real(v)
        c.as_bytes, c.prepare, c._world = patched, lambda root: prepare(root, "unconfirmed"), ban
        s.new(); assert len(hits) == 1 and not calls; print("0"); sys.exit()
    n, = s.names()
    if op == "reveal":
        world = c._world
        def changed(name):
            assert name == "demo"; w = world(name)
            if EDIT[x]:
                uid, old, new = EDIT[x]; last = [m for m in w["messages"][uid] if m["kind"] == "trade"][-1]
                assert (last["price"], last["event_ms"]) == (old, c.Q-1); last["price"] = new
            return w
        c._world = changed; s.reveal(n); print("0"); sys.exit()
    c._world = ban; t = tree(H)
    if op == "read":
        pin, res, before, rep = s.read(n)
        out = dict(name=n, pin=pin, res=res, status=d._episode_status(s, n))
        if res:
            J = s.sessions/n/"outcome"/"journal"
            out.update(ev=rep["snapshot_exit_evidence"], checks=rep["credit_checks"], single=rep["single_case"],
                tape=json.loads((J/"trial"/"outcome.json").read_bytes())["future"]["messages"],
                books=[(e["blocked_exits"], {r: dict(cash=a["cash"], fees=a["fees"], net=a["net"], ledger=a["ledger"])
                        for r, a in zip(rep["roles"], e["shared"][0]["accounts"])}) for e in rep["conditional_envelope"]],
                copy=d._conditional_copy_values(rep))
            try: s.reveal(n); out["again"] = "раскрыто повторно"
            except ValueError as e: out["again"] = str(e)
        out["same"] = tree(H) == t and not calls
    else:
        O = pathlib.Path(x); t2 = tree(O); out = dict(direct=d._compare_episode(s, d.Episodes(O), n))
        w = window(s, n); pin, res = s.read(n)[:2]; w.label.reset_mock()
        tk.filedialog.askdirectory = lambda **k: str(O.resolve())
        w.compare_copy(n, pin, res); out["window"] = [q.args[1] for q in w.label.call_args_list]
        out["same"] = tree(H) == t and tree(O) == t2 and not calls
    print(json.dumps(out, default=str)); sys.exit()
def run(*a):
    r = subprocess.run([sys.executable, "-I", "-B", __file__, R, *map(str, a)], capture_output=True, text=True)
    if r.returncode: print("ОТКАЗ", a[0], a[2], r.stderr[-1800:]); sys.exit(1)
    return json.loads(r.stdout)
def diff(a, b, p=""):
    if type(a) is type(b) and isinstance(a, dict) and a.keys() == b.keys(): return [y for k in a for y in diff(a[k], b[k], f"{p}/{k}")]
    if type(a) is type(b) and isinstance(a, list) and len(a) == len(b): return [y for i, (u, v) in enumerate(zip(a, b)) for y in diff(u, v, f"{p}/{i}")]
    return [] if a == b else [(p, a, b)]
top = pathlib.Path(tempfile.mkdtemp()); H = {k: top/k for k in ("P0", "P", "PA", "PB", "K")}
run("new", H["P0"], "-"); p0 = run("read", H["P0"], "-"); print("до раскрытия", p0["status"], p0["res"])
for k in EDIT: shutil.copytree(H["P0"], H[k])
for k in EDIT: run("reveal", H[k], k)
shutil.copytree(H["P"], H["K"])
O = {k: run("read", H[k], "-") for k in ("P", "PA", "PB", "K")}
base = tree(H["P0"])
for k, o in O.items():
    now = tree(H[k]); print(k, "план тот же", o["pin"] == p0["pin"], "прежние файлы те же", all(now[p][1] == v[1] for p, v in base.items()),
        "чтение без изменений", o["same"], "| повтор:", o["again"], "| код", o["res"])
for k in ("PA", "PB"): print("лента P против", k, diff(O["P"]["tape"], O[k]["tape"]))
for k in EDIT:
    o = O[k]; print("\n#", k, o["status"], "| single_case", o["single"], "| для сверки", o["copy"])
    print(" цена/зачисление/допуск", [(r["uid"], *(r[q] and r[q]-D for q in ("price_ms", "earliest_credit_ms", "permission_ms"))) for r in o["checks"]])
    print(" ", o["ev"]["instruments"], *o["ev"]["roles"].items(), sep="\n   ")
    for b, v in o["books"]:
        print("  запрет", b); [print("    ", r, a["cash"], a["fees"], a["net"], [(x["action"], x["key"][1], x["at_ms"]-D, x["before"], x["after"], x["fee"]) for x in a["ledger"]]) for r, a in v.items()]
for k in ("PA", "PB"): print("\nизменилось P →", k, {r: diff([b[1][r] for b in O["P"]["books"]], [b[1][r] for b in O[k]["books"]]) for r in ("local", "A", "B")})
body = {}
for a, b in (("P","PA"),("PA","P"),("P","PB"),("PB","P"),("PA","PB"),("PB","PA"),("P","K"),("K","P")):
    r = run("compare", H[a], H[b]); st, m = r["direct"]
    body[a, b] = m.replace(O[a]["res"], "*").replace(O[b]["res"], "*")
    print(f"\n== {a} → {b}", st, "| файлы те же, будущее не запрошено", r["same"], "| окно = функция", r["window"][1] == m, "| стороны",
          m.endswith(f"Текущий исход · {O[a]['res']}\nВо второй папке · {O[b]['res']}"))
    print("  "+"\n  ".join(r["window"]))
print("\nтекст без кодов одинаков у всех конфликтов", len({v for (a, b), v in body.items() if "K" not in (a, b)}) == 1)
shutil.rmtree(top)
```

</details>

## Критерий до опыта

Записано до запуска в коммите 98fa5576f4b81661c6861f223c4c07a7e3854d8b, ниже без изменений.

Составлен после чтения кода, ответов №641 и №659, до запуска. Числа — ожидание из кода и ручного счёта, не слепой прогноз. Времена от решения D, выход Q=+60000.

**Копии.** Один скрытый план, где неясен охват B: `unclear` seq=1, uid B, effective +30000, got +30100, затем отметка через Q, last=1, +60100. Полный профиль копируется трижды до раскрытия, каждая копия раскрывается отдельно. P — demo. PA — последняя цена A 61 вместо 68. PB — последняя цена B 1 вместо 65. Меняется только ответ будущего в памяти, одно поле. K — точная копия P после раскрытия.

**Ручной счёт.** Старт 101, комиссия 1 за сторону. Енот купил A по 60, Лидер B по 70.

| | P | PA | PB |
|---|---|---|---|
| Енот, A закрыта: зачислено / свободно / комиссии / чистый итог | 67 / 107 / 2 / +6 | 60 / 100 / 2 / −1 | 67 / 107 / 2 / +6 |
| Лидер, продажа B не доказана: свободно | 30 или 94 | 30 или 94 | ровно 30 |
| Лидер: комиссии / чистый итог | 1 или 2 / неизвестен | 1 или 2 / неизвестен | 1 или 2 / неизвестен |

Отказ везде 101 / 0 / 0. Остаток 30 в PB не доказывает продажу: продажа по 1 минус комиссия 1 даёт 0.

**Пройдено, если**

1. План один: код и файлы одинаковы до и после раскрытия. Ленты отличаются ровно одним полем цены. Коды исходов P, PA, PB разные, у K тот же, что у P.
2. Таблица подтверждена проводками в каждой ветви допуска. В PA против P меняется только Енот, в PB против P только Лидер.
3. P–PA, P–PB и дополнительно PA–PB в обоих направлениях дают conflict с полными кодами на своих сторонах. P–K в обоих направлениях даёт match.
4. Файлы обеих папок прежние (состав, содержимое, время изменения), будущее не запрошено, повторное раскрытие отклонено, победитель не назван.
5. **Главный пункт, P–PA.** Текст сверки называет Енота и A и даёт для каждой стороны подтверждённый чистый итог или сумму зачисления, как факт, без условия.
6. **Главный пункт, P–PB.** Текст сверки называет Лидера и B, даёт для каждой стороны возможный остаток и говорит, что продажа или чистый итог не доказаны.
7. По тексту без кодов P–PA отличается от P–PB. При обмене сторон сведения тоже меняются местами.
8. Ложных утверждений нет: неизменившаяся роль не названа изменённой, условный остаток не назван итогом.

Открытие двух записей по очереди вместо сверки не засчитывается. При отказе называю первую стадию без обхода.

По коду ожидаю: 1–4 и 8 пройдены, 5–7 нет. `_conditional_copy_values` возвращает `None`, если хотя бы один купленный инструмент не в неподтверждённом состоянии, поэтому останется общая фраза.
