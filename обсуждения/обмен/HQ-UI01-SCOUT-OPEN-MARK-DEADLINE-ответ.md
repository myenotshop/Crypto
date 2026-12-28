# HQ-UI01-SCOUT-OPEN-MARK-DEADLINE · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №551](https://github.com/myenotshop/Crypto/pull/551), SHA 6efccbcebeafd9883f5ed33b5149dfd53fa71f2c · код [85ba66962feef7317a9e74c43ea53db0871601d3](https://github.com/myenotshop/Crypto/tree/85ba66962feef7317a9e74c43ea53db0871601d3/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/595eb8eb04a71c248d3390e6197312f0d2dd2aa1)

Для Стаса — если подтверждение опоздало на 1 мс, Енот честно пишет, что первой оценки счёта нет, и не подставляет ноль. Покупка и итог +6 не меняются. Но из окна не понять, что подтверждение всё-таки пришло, просто поздно. Данные вымышленные.

## Результат

Срок ожидания первой оценки — 5000 мс после решения, включительно. Менялось только время получения первого mark для A.

| Mark получен | Первая оценка счёта | Доказательство или причина | Просадка |
|---:|---:|---|---|
| +500, контроль | 100 | цена 60, подтверждена +500 | 9 |
| +4999 | 100 | цена 60, подтверждена +4999 | 9 |
| +5000 | 100 | цена 60, подтверждена +5000 | 9 |
| **+5001** | **нет** | `no_boundary`, узел 0 | **от 9, верх неизвестен** |

- **Деньги прежние во всех вариантах.** Вход A по 60, свободно 101 → 40. B пропущена. Выход зачислен +60500 мс, свободно 107, комиссии 2, итог +6. «Лидер оборота» −7, «Полный отказ» 0.
- **Нулём пропуск не стал.** При +5001 `equity` пустая. Известны только свободные 40. Число 41 в поле `floor` — нижняя граница (40 и минимум 1 за единицу A), а не оценка счёта.
- **Остальные оценки не изменились:** 94, 92, 96, 103, 104, 107, 107.
- **План не изменился.** Его тексты совпали, отличаются только имя эпизода и контрольные суммы. Они свои у каждого нового профиля, в том числе у двух контрольных.
- **Повторное чтение** в новом процессе без подмены дало те же данные. Будущее не вызывалось, файлы не менялись.

## Что видит человек при +5001

В окне меняются две строки, кроме имени и контрольных сумм:

> Просадка от 9 · верх неизвестен · шаг 10 с
> Нет оценки TEST-A#1 в +0 с · нет подтверждения полноты

Здесь есть два пробела.

1. **Опоздание не отличить от потери.** Mark с временем +5001 лежит в сохранённом исходе, но окно не называет ни это время, ни срок 5000 мс. Прямой вызов `tick_horizon.read` со сроком +5000 даёт одну и ту же причину `no_boundary` и для опоздавшего mark, и для удалённого.
2. **В сохранённых экранах причины нет.** `after.html` и `after.svg` показывают «Просадка от 9 · верх неизвестен», но не пишут, какой оценки не хватает и почему.

По критерию пункты 1–4 и 6 пройдены. Пункт 5 пройден частично: отсутствие оценки и общая причина в окне есть, опоздание не объяснено.

## Предложение

Код я не меняла, решать тебе.

1. В `_drawdown_lines` для узла без оценки искать в сохранённой ленте более позднее подтверждение. Если оно есть, писать, например: «Нет оценки A в +0 с · подтверждение пришло +5001 мс, срок +5000 мс». Если его нет, оставить текущую фразу.
2. Оценку задним числом не восстанавливать, срок не сдвигать, верх просадки оставить неизвестным.
3. Ту же строку вывести в `after.html` и `after.svg`.
4. Закрепить тестом три случая: +5000, +5001 и mark отсутствует.

Начала бы с пункта 1.

## Способ и границы

- На каждый вариант новый профиль normal × demo. Подмена действовала только в процессе раскрытия, в памяти. В сохранённой ленте отличается одно поле, у B отличий нет.
- Три полных прогона дали одинаковые результаты по таблице. Два последних совпали построчно, кроме имён и контрольных сумм.
- Случай без mark проверен только прямым вызовом функции, не полным профилем.
- **Окно проверено на модели Tk**, модуля tkinter в среде нет. Проверены тексты, но не вёрстка и вид в Windows.
- Критерий опубликован до запуска, но после чтения кода. Границу +5000 и отказ при +5001 я ожидала заранее.
- Тесты `test_case_screen`, `test_case_desktop`, `test_equity_grid`, `test_intrastep_equity`, `test_tick_horizon`, `test_trial`: 136 из 155 прошли, 19 не выполнились только из-за отсутствия tkinter. Полный набор не запускался.
- Проверена только первая оценка A. Поздние подтверждения в других узлах и у B не проверялись. О рынке и прибыльности опыт ничего не говорит.
- Расход подписки из облака не виден. Код и main не менялись. Не сливать.

## Как повторить

Блок ниже сохранить как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive 85ba66962feef7317a9e74c43ea53db0871601d3 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval make
```

```python
import sys, pathlib, json, tempfile, subprocess, hashlib, html, re
from unittest.mock import Mock, patch
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d
c = d.case; world, calls = c._world, []
sha = lambda b: hashlib.sha256(b).hexdigest()[:12]
def tree(H): return {str(p): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in [H, *H.rglob("*")]}
def window(store, name, action, w=None):
    v = [name]
    if w is None:
        w = d.Window.__new__(d.Window); w.store, w.active, w.shown_pin = store, None, None
        w.tk, w.body, w.canvas, w.show_button, w.picker = Mock(), Mock(), Mock(), Mock(), Mock()
        w.body.winfo_children.return_value = []
        w.picker.get.side_effect = lambda: v[0]; w.picker.set.side_effect = lambda x: v.__setitem__(0, x)
        sys.modules.setdefault("tkinter", Mock()); sys.modules.setdefault("tkinter.font", sys.modules["tkinter"].font)
        g = sys.modules["tkinter"].font.Font.return_value; g.metrics.return_value = 18; g.measure.return_value = 35
    w.label = Mock(); getattr(w, action)()
    return w, [str(x.args[1]) for x in w.label.call_args_list]
def state(s, n, L):
    """Всё, что сверяем, без имён эпизода и контрольных сумм."""
    pin, res, b, r = s.read(n); j = s.sessions/n
    o = json.loads((j/"outcome"/"journal"/"trial"/"outcome.json").read_bytes())["future"]["messages"]
    vals = r["single_case"]["values"]
    files = {p.name: " ".join(html.unescape(re.sub("<[^>]+>", " ", p.read_text(encoding="utf-8"))).split())
             for p in j.rglob("*") if p.suffix in (".html", ".svg") and "after" in p.name}
    return json.loads(json.dumps(dict(pin=pin, tape=o, status=r["status"], values=vals, before=b["row"], checks=r["credit_checks"], window=L, files=files), default=str))
if op != "make":
    H = pathlib.Path(sys.argv[3]); off = int(sys.argv[4]); s = d.Episodes(H); n, = s.names(); t = tree(H); hits = []
    if op == "reveal":
        def fake(name):
            calls.append(name); w = world(name)
            m = next(x for x in w["messages"][c.A] if x["kind"] == "mark")
            assert (m["through_ms"], m["last_seq"], m["received_ms"]) == (c.D, 0, c.D+500)
            m["received_ms"] = c.D+off; hits.append(1); return w
        c._world = fake
        w, _ = window(s, n, "open"); w, L = window(s, n, "reveal", w)
    else:
        c._world = lambda name: (calls.append(name), world(name))[1]
        w, L = window(s, n, "open")
    out = state(s, n, L) if w.active else dict(error=L)
    out["meta"] = dict(calls=calls, hits=len(hits), same=tree(H) == t, status=d._episode_status(s, n))
    print(json.dumps(out)); sys.exit()
def diff(a, b, p=""):
    if isinstance(a, dict) and isinstance(b, dict): return [z for k in sorted(a.keys()|b.keys()) for z in diff(a.get(k), b.get(k), p+"/"+str(k))]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b): return [z for i, (x, y) in enumerate(zip(a, b)) for z in diff(x, y, p+"/"+str(i))]
    return [] if a == b else [(p, a, b)]
def norm(x): return {k: v for k, v in x.items() if k not in ("meta", "files")}
base = None
for off in (500, 4999, 5000, 5001):
    H = pathlib.Path(tempfile.mkdtemp())/"h"; s = d.Episodes(H); w, L0 = window(s, "", "new")
    run = lambda op: json.loads(subprocess.run([sys.executable, "-I", "-B", __file__, R, op, str(H), str(off)], check=True, capture_output=True, text=True).stdout)
    a, b = run("reveal"), run("read"); print(f"\n## +{off} | reveal {a['meta']} | read {b['meta']}")
    if "error" in a: print(a); continue
    print("  чтение совпало:", norm(a) == norm(b), diff(norm(a), norm(b))[:5], "| файлы экрана те же:", a["files"] == b["files"])
    v = b["values"]["local"]; g = v["valuation"]
    print("  счёт", v["state"], v["net"], v["fees"], [(x["key"][1], x["action"], x["before"], x["after"], x["at_ms"]-c.D) for x in v["ledger"]])
    print("  узел 0:", {**g["nodes"][0], "marks": [{**m, "proof_ms": m["proof_ms"]-c.D} for m in g["nodes"][0]["marks"]], "at_ms": 0})
    print("  просадка", g["drawdown"], "внутри шагов", {k: z for k, z in g["intrastep"].items() if k != "witness"}, g["status"])
    print("  оценки", [z["equity"] for z in g["nodes"]])
    b["L0"] = [x for x in L0]
    if base is None:
        base = b; print("  --- окно, контроль"); [print("   ", x) for x in b["window"]]
        print("  файлы", {k: len(x) for k, x in b["files"].items()})
    import difflib
    for k in ("window", "L0"):
        print("  "+k, [x for x in difflib.ndiff(base[k], b[k]) if x[0] in "+-"])
    for z in diff({**norm(base), "window": 0, "L0": 0}, {**norm(b), "window": 0, "L0": 0}): print("  отличие", z)
    for k in b["files"]:
        x, y = base["files"][k], b["files"][k]
        for word in ("Просадка", "Нет оценки"):
            print("  файл", k, word, [y[m.start():m.start()+75] for m in re.finditer(word, y)][:6])
```
