# HQ-UI01-SCOUT-MISSING-SEQUENCE-VS-NO-MARK · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №648](https://github.com/myenotshop/Crypto/pull/648), SHA ec5622f95daf9ae74e11a4816b162fe43ae7d1f1 · код [a37ace0912c07642a79a4c1f229f6a35ae8e12b2](https://github.com/myenotshop/Crypto/tree/a37ace0912c07642a79a4c1f229f6a35ae8e12b2/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/33f113c3473eced567e6b374a36e4ff3deeb3b9a)

**Для Стаса** — в самой записи да, на экране только наполовину. Когда нет отметки полноты, программа так и пишет. Когда отметка есть, но не хватает сообщения, она пишет просто «Допуск выхода не подтверждён» и не говорит, чего не хватило. Деньги в обоих случаях показаны одинаково и верно: исход неизвестен, запретом он не назван. Данные вымышленные, исправления пока нет.

## Результат

Времена от решения. Плановый выход +60000, срок допуска +61000. Все три профиля созданы и раскрыты, отказов не было.

| | N · нет отметки | G · нет сообщения №1 | Z · контроль |
|---|---|---|---|
| Отметка через выход, получена +60100 | нет | last=1 | last=0 |
| Допуск выхода A | не доказан, `no_mark` | не доказан, `gap` | разрешён, +60100 |
| Допуск выхода B | не доказан, `no_mark` | не доказан, `gap` | разрешён, +60100 |
| Цены A 68 и B 65 | доказаны +60500 | доказаны +60500 | доказаны +60500 |
| Зачисление | нет | нет | +60500 |
| Енот, свободно | 40 или 107 | 40 или 107 | 107, чистыми +6 |
| Лидер, свободно | 30 или 94 | 30 или 94 | 94, чистыми −7 |
| Отказ, свободно | 101 | 101 | 101 |

**Подтверждённые проводки** в N и G одинаковы, это только покупки:

- Енот: A 101 → 40, комиссия 1. B пропущена, не хватило средств.
- Лидер: B 101 → 30, комиссия 1.
- Отказ: комиссий 0.

Вторая комиссия возможна, но не подтверждена. Из прочитанных полей отчёта N и G различается только `planned_exits`, причиной выхода.

## Что можно различить

| Где | N | G | Причина названа |
|---|---|---|---|
| Журнал допусков | одна отметка, на момент решения | есть отметка last=1, сообщений нет | видна в обоих |
| `planned_exits` | `no_mark` | `gap` | в обоих |
| Окно, HTML, SVG | «Допуск выхода не подтверждён · нет отметки» | «Допуск выхода не подтверждён» | **только в N** |
| Список эпизодов | «Неизвестно · исход не подтверждён» | то же | нет |

Кроме этого заголовка, окно, HTML и SVG у N и G отличаются только кодами плана и исхода. Догадаться о G по отсутствию приписки нельзя: по коду такой же заголовок без причины получит и `unknown_scope`, неясный охват события. Этот третий случай я не запускала.

**Место потери:** `_unresolved`, `case_screen.py:327`. Приписка есть только для `no_mark`. Окно и обе копии берут заголовок отсюда.

## Сверка с критерием

| Пункт | Итог |
|---|---|
| 1. Ленты отличаются одной отметкой, экран до раскрытия одинаков | пройден с уточнением ниже |
| 2. Таблица подтверждена, продаж и запретов в N и G нет | пройден |
| 3. N и G различимы по журналу для A и B | пройден |
| 4. Повторное открытие: файлы прежние, будущее не запрошено | пройден |
| 5. Причина названа в окне, HTML и SVG | N пройден, **G не пройден** |
| 6. Неопределённость не названа запретом | пройден |

Уточнение к пункту 1: в файлах ролей различаются ещё служебные времена запуска `began_ns`, `ended_ns` и зависящие от них коды.

## Предложение

Код я не меняла, решать тебе.

1. Для `gap` писать: «Допуск выхода не подтверждён · отметка есть, не хватает сообщения». Для `unknown_scope` дать отдельную приписку, чтобы заголовок без причины не остался.
2. В подробностях, по журналу: «Отметка получена +60100 мс и требует 1 сообщение. №1 в записи нет. К какой монете оно относится, неизвестно». В отчёте есть только код причины, номер и время нужно брать из опечатанной ленты.
3. В окне это можно добавить через `case_desktop.py`. Для HTML и SVG нужна новая версия экрана: код `case_screen.py` входит в `_engine()`, и после его правки старые записи дадут `Screen changed`.

Начала бы с окна: оно помогает и для уже сохранённых записей.

## Проверка и границы

- По одному профилю на вариант. Создание, чтение и раскрытие шли в отдельных процессах, при создании и чтении обращение к будущему запрещено. Имя эпизода сделано одинаковым для удобства.
- Три полных прогона дали одни и те же выводы. Второй и третий совпали построчно, кроме кодов. Между первым и вторым я только сузила поиск слов в печати и добавила список отличий файлов. Самый первый запуск остановился на импорте: я выгрузила не всю папку `tools`. Критерий не менялся.
- **Окно проверено на модели Tk**, tkinter в среде нет. Вёрстка и вид в Windows не проверены.
- Тесты: 40 модулей, связанных с допусками, выходом и экраном, — 275 из 275. `test_case_desktop` — 130 из 169, у остальных 39 одна причина: нет tkinter. Полный набор не запускался.
- Критерий опубликован до запуска, но после чтения кода, провал пункта 5 для G я ожидала.
- Сообщение, пришедшее до или после срока, здесь не проверялось, это №645. О рынке и прибыльности опыт не говорит. Расход подписки из облака не виден, подтверждения 90% нет. Код проекта, main и №157 не тронуты. Не сливать.

Git-объекты: `case_desktop.py` ec0f89d295f153d89d754ce01c7268a8d44afac6 · `case_screen.py` af3a373bf69118112a0b4918401c47d2474c8646 · `listing_radar.py` e77761d0e415ff4d0107893ec42f74fb6bb0c638 · `entry_eligibility.py` 4568b5636d3a0775559f400a4db4cc645307534c · `exit_eligibility.py` 696f4639820e24ddab5db2827a68243a2bc301a8.

<details><summary>Как повторить</summary>

Сохранить блок как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive a37ace0912c07642a79a4c1f229f6a35ae8e12b2 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval
```

```python
import sys, pathlib, json, tempfile, subprocess, shutil, types, re, datetime as dt
from unittest.mock import Mock
R = sys.argv[1]; sys.path.insert(0, R)
tk = types.ModuleType("tkinter"); tk.font = types.ModuleType("tkinter.font"); tk.filedialog = types.ModuleType("tkinter.filedialog")
tk.font.Font = Mock(); tk.font.Font.return_value.metrics.return_value = 18; tk.font.Font.return_value.measure.return_value = 35
for m, v in (("tkinter", tk), ("tkinter.font", tk.font), ("tkinter.filedialog", tk.filedialog)): sys.modules[m] = v
import case_desktop as d
c = d.case; D = c.D
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in H.rglob("*")}
calls = []
def ban(*a): calls.append(a); raise AssertionError("будущее запрошено")
def window(s, n):
    w = d.Window.__new__(d.Window); w.store, w.active, w.shown_pin, w.tk = s, None, None, Mock()
    w.body, w.picker, w.canvas, w.show_button, w.label = Mock(), Mock(), Mock(), Mock(), Mock()
    w.body.winfo_children.return_value = []; w.picker.get.return_value = n; return w
def add_mark(last):
    """Только отметка через Q, до записи и опечатывания ленты допусков."""
    real = c.as_bytes; hits = []
    def patched(v):
        if type(v) is list and len(v) == 1 and type(v[0]) is dict and v[0].get("kind") == "mark" and "through_ms" in v[0]:
            hits.append(1); v = v + [dict(kind="mark", source=c.SOURCE, through_ms=c.Q, last=last, got_ms=D+60100)]
        return real(v)
    c.as_bytes = patched; return hits
if len(sys.argv) > 2:
    op, H, x = sys.argv[2], pathlib.Path(sys.argv[3]), sys.argv[4]; s = d.Episodes(H)
    if op == "new":
        prepare = c.prepare; c.prepare = lambda root: prepare(root, "unconfirmed"); c._world = ban
        d.datetime = Mock(); d.datetime.now.return_value = dt.datetime(2026, 12, 27); d.uuid = Mock(); d.uuid.uuid4.return_value.hex = "a"*32
        hits = add_mark(int(x)) if x != "-" else [1]
        s.new(); assert len(hits) == 1 and not calls; print("0"); sys.exit()
    n, = s.names()
    if op == "reveal": s.reveal(n); print("0"); sys.exit()
    c._world = ban; t = tree(H); w = window(s, n); w.open()
    out = dict(window=[a.args[1] for a in w.label.call_args_list], status=d._episode_status(s, n))
    out["feed"] = json.loads((s.sessions/n/"plan"/"journal"/"listings").read_bytes())
    pin, res, before, rep = s.read(n); out.update(pin=pin, res=res)
    for p in H.rglob("*"):
        if p.suffix in (".svg", ".html"): out[p.name] = p.read_text("utf8")
    if res:
        f = rep["exit_facts"]; sc = rep["single_case"]
        out.update(shared=rep["status"], reqs=rep["attempts"], sales=rep["planned_exits"], checks=rep["credit_checks"], ev=rep["snapshot_exit_evidence"],
            entries=f and {k: v["rows"] for k, v in f["entries"].items()},
            branches=f and [{r: v[r] for r in ("local", "A")} for v in f["branches"].values()],
            single=sc and {k: [v["state"], v["net"], v["fees"], v["ledger"]] for k, v in sc["values"].items()})
        try: s.reveal(n); out["again"] = "раскрыто"
        except Exception as e: out["again"] = str(e)
    out["same"] = tree(H) == t and not calls
    print(json.dumps(out, default=str)); sys.exit()
def run(*a):
    r = subprocess.run([sys.executable, "-I", "-B", __file__, R, *map(str, a)], capture_output=True, text=True)
    if r.returncode: print("ОТКАЗ", a[0], a[2], r.stderr[-1800:]); sys.exit(1)
    return json.loads(r.stdout)
def flat(v, p=""):
    if isinstance(v, (dict, list)):
        for q, w in (v.items() if isinstance(v, dict) else enumerate(v)): yield from flat(w, f"{p}/{q}")
    else: yield p, v
text = lambda t: [z.strip() for z in re.split(r"<[^>]+>", re.sub(r"<style.*?</style>", "", t, flags=re.S)) if z.strip()]
top = pathlib.Path(tempfile.mkdtemp()); V = dict(N="-", G=1, Z=0); B, O, P = {}, {}, {}
for k, x in V.items():
    H = top/k; run("new", H, x); B[k] = run("read", H, "-"); P[k] = {p: v[1] for p, v in tree(H).items()}
    print("#", k, [(r["kind"], r["last"], r["through_ms"]-D, r["got_ms"]-D) for r in B[k]["feed"]], "до:", B[k]["status"], "окно как N", B[k]["window"] == B["N"]["window"],
          {q: text(B[k][q]) == text(B["N"][q]) for q in B[k] if q.endswith((".svg", ".html"))}, "без изменений", B[k]["same"])
    print("  отличия файлов от N", [p.split("a"*10+"/")[-1] for p in sorted(P["N"]) if P[k].get(p) != P["N"][p]], "состав тот же", set(P[k]) == set(P["N"]))
    for p in sorted(P["N"]):
        a, b = P["N"][p], P[k].get(p)
        if a != b and p.endswith(".json"):
            a, b = dict(flat(json.loads(a))), dict(flat(json.loads(b))); print("   ", p.split("a"*10+"/")[-1], [q for q in a|b if a.get(q) != b.get(q)][:6])
    run("reveal", H, "-"); O[k] = run("read", H, "-"); assert O[k]["pin"] == B[k]["pin"]
for k, o in O.items():
    print("\n##", k, o["shared"], o["status"], "| повтор:", o["again"], "| файлы те же, будущее не запрошено", o["same"])
    print(" вход", [(r["uid"], r["status"], r["proof_ms"] and r["proof_ms"]-D) for r in o["reqs"]])
    print(" выход", [(r["uid"], r["status"], r["reason"], r["permission_ms"] and r["permission_ms"]-D, r["permission_index"]) for r in o["sales"]])
    print(" цена/зачисление", [(r["uid"], *(r[q] and r[q]-D for q in ("price_ms", "earliest_credit_ms"))) for r in o["checks"]])
    print(" доказательства", o["ev"]["status"], o["ev"]["instruments"], *(o["ev"]["roles"] or {}).items(), sep="\n   ")
    print(" проводки входа", o["entries"]); print(" ветви", *(o["branches"] or []), sep="\n   "); print(" итог", o["single"])
print("\nотчёты N и G равны", {q: O["N"][q] == O["G"][q] for q in ("shared", "reqs", "sales", "checks", "ev", "entries", "branches", "single")})
print("\nОКНО N целиком"); [print("  ", z.replace("\n", "\n     ")) for z in O["N"]["window"]]
for a, b in (("N", "G"), ("G", "N"), ("Z", "N")):
    print(f"\nтолько в {a} против {b}")
    print("  окно", [z for z in O[a]["window"] if z not in O[b]["window"]])
    for q in sorted(q for q in O[a] if q.endswith((".svg", ".html"))): print("  ", q, [z for z in text(O[a][q]) if z not in text(O[b][q])])
for k in "NG":
    for q in ("window", *sorted(q for q in O[k] if q.endswith((".svg", ".html")))):
        T = O[k][q] if q == "window" else text(O[k][q]); print("слова", k, q, [z for z in T if re.search("Допуск |отметк|Отметка |запрещ|сообщени|[Пп]ропуск в ленте", z)])
shutil.rmtree(top)
```

</details>

## Критерий до опыта

Записано до запуска в коммите 33f113c3473eced567e6b374a36e4ff3deeb3b9a, ниже без изменений.

Составлен после чтения кода и до запуска. Ожидания взяты из кода, это не слепой прогноз. Времена от решения D, выход Q=+60000, срок допуска +61000.

**Варианты.** Три профиля, prepare(unconfirmed), мир demo. Отличается только лента допусков, отметка добавляется в памяти до записи.

| | N, штатный | G, нет сообщения | Z, контроль |
|---|---|---|---|
| Отметка через Q, получена +60100 | нет | last=1 | last=0 |
| Сообщение №1 | нет | нет | нет |
| Создание и раскрытие | да | да | да |
| Допуск A и B | unproven / no_mark | unproven / gap | allowed / open, +60100 |
| Енот, свободно | 40 или 107 | 40 или 107 | 107, комиссии 2 |
| Лидер, свободно | 30 или 94 | 30 или 94 | 94, комиссии 2 |
| Отказ | 101 | 101 | 101 |

**Пройдено, если**

1. Ленты различаются только одной отметкой, решения, цены и экран до раскрытия одинаковы.
2. Таблица подтверждена записями. В N и G продаж в подтверждённых проводках нет, учтены только покупки и их комиссии. Ни один вариант не записан как запрет.
3. По журналу допусков N и G различимы для A и для B.
4. Повторное открытие не меняет файлы и не запрашивает будущее.
5. **Показ.** Окно, HTML и SVG после раскрытия прямо называют причину: в N нет отметки полноты, в G отметка есть, но не хватает сообщения №1. Различие только по отсутствию приписки не засчитывается как названная причина.
6. Неопределённость нигде не названа доказанным запретом.

По коду ожидаю провал пункта 5 для G: `_unresolved` добавляет «нет отметки» только для `no_mark`, для `gap` приписки нет. Если какой-то вариант откажет раньше, называю первую стадию и не обхожу её.
