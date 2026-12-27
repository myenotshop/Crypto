# HQ-UI01-SCOUT-PLAN-COST-THRESHOLD · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №530](https://github.com/myenotshop/Crypto/pull/530), SHA 865e23080274750b97391a3af4953871d35ec25c · код [c68c871f40afed31958a201eb5b84812433d0eae](https://github.com/myenotshop/Crypto/tree/c68c871f40afed31958a201eb5b84812433d0eae/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/a111efea4b2ea75aafcc578e9a5bba7a1946c9fe)

Для Стаса — да, ещё до раскрытия можно посчитать, что цене нужно вырасти на 2, чтобы покрыть комиссии: у A с 60 до 62, у B с 70 до 72. Но готовой строки с этим числом на экране нет, его надо вычислить самому. Пример вымышленный.

## Результат

Порог равен цене входа плюс две комиссии по 1. Это цена выхода одной единицы, при которой чистый итог равен нулю.

| Кандидат | Вход | Порог | Нужный рост | Выход на 1 ниже | Выход на пороге | Выход на 1 выше |
|---|---:|---:|---:|---|---|---|
| A | 60 | **62** | 2 (3,33%) | 61: 101 − 61 + 60 = 100, итог **−1** | 62: 40 + 61 = 101, итог **0** | 63: 40 + 62 = 102, итог **+1** |
| B | 70 | **72** | 2 (2,86%) | 71: 101 − 71 + 70 = 100, итог **−1** | 72: 30 + 71 = 101, итог **0** | 73: 30 + 72 = 102, итог **+1** |

Старт счёта 101. После покупки A остаётся 40, после покупки B остаётся 30. При выходе зачисляется цена минус 1.

**Что видно при повторном открытии плана**

| Что нужно | Окно | before.html | before.svg |
|---|---|---|---|
| Цена входа A и B | показано | показано | показано |
| Комиссия 1 за сторону | показано | показано | показано |
| Две комиссии за сделку, вместе 2 | вычислимо | вычислимо | вычислимо |
| Порог 62 и 72, нужный рост 2 | **вычислимо, прямо не показано** | **вычислимо, прямо не показано** | **вычислимо, прямо не показано** |

**Где легко ошибиться**

- Окно пишет «купить A с комиссией за 61» и «на B нужно 71», HTML показывает 71 для B. Это деньги на вход с одной комиссией. Выход по 61 или 71 даёт −1.
- Число 72 у B есть на всех трёх экранах, но это прошлая цена на 30-й секунде минуты. С порогом она совпала случайно.
- Цели 80 и 90 стоят на 20 выше входа. Это уровни плана, а не пороги, и исполнение по ним не моделируется.

## Допущения

- **Цена.** Вход считается по цене среза. Она получена за 1280 мс и проверена за 1100 мс до решения. Котировка входа совпала с ней и проверена за 100 мс до решения. При другой цене исполнения порог сдвинется на ту же величину.
- **Допуск.** Допуск входа подтверждается через 100 мс после решения, допуск выхода через 100 мс после планового выхода. В момент решения порог известен, а возможность войти и выйти ещё нет.
- **Деньги.** Пороги посчитаны для каждого кандидата отдельно. После покупки A у Енота остаётся 40, на B нужно 71, поэтому обе позиции он не откроет. Порог B прямо относится к плану Лидера оборота.
- **Расходы.** Учтены только две учебные комиссии. Проскальзывания, стакана и других затрат в примере нет.

## Предложение

Код я не меняла, решать тебе. В карточку каждого кандидата до раскрытия добавить строку, для A: «Чтобы покрыть 2 комиссии, цена выхода должна быть 62 (+2). Это не цель и не обещание исполнения». Для экспорта понадобится новая версия вида, чтобы старые страницы проходили сверку.

## Границы

- **Окно проверено на модели Tk.** Модуля tkinter в среде нет. Штатные `open` и `draw` работали с подменой виджетов, проверены тексты, но не вёрстка и вид в Windows. У HTML и SVG тоже проверен текст, в браузере они не открывались.
- План читался в новом процессе. Содержимое и время изменения всех 30 файлов и папок профиля до и после чтения совпали. Исход не раскрыт, поставщик будущего не вызывался.
- Соседние цены проверены арифметикой, а не раскрытием сделок. Проверен один сюжет.
- Критерий опубликован до запуска, но после чтения кода. Ожидаемые 62 и 72 записаны в нём заранее.
- Тесты `test_case_pairs`, `test_case_screen`, `test_case_export`: 14 из 14. Полный набор не запускался.
- Расход подписки из облака не виден. Код и main не менялись. Не сливать.

## Как повторить

Три прогона с нуля дали одинаковый вывод без учёта имени эпизода. Блок ниже сохранить как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive c68c871f40afed31958a201eb5b84812433d0eae tools | tar x -C $T
for op in make read; do python3 -I -B s.py $T/tools/enot-eval $T/h $op; done
```

```python
import sys, pathlib, re, json, html
from unittest.mock import Mock
R, home, op = sys.argv[1:]; sys.path.insert(0, R)
import case_desktop as d
c = d.case; H = pathlib.Path(home); store = d.Episodes(H); calls = []
def stop(*x): calls.append(x); raise RuntimeError("БУДУЩЕЕ")
c._world = stop
if op == "make": store.new(); print("создан, вызовов будущего", len(calls)); sys.exit()
def tree(): return {str(p): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in [H, *H.rglob("*")]}
old = tree(); name, = store.names()
pin, res, before, rep = store.read(name); assert res is None and rep is None
j = store.paths(name)[0]/"plan"/"journal"; plan = json.loads((j/"trial/plan.json").read_bytes())
D = before["row"]["decision_ms"]; f = c.linked.FEE
for x in plan["input"]["candidates"]:
    s, P, q = x["symbol"], x["inputs"]["price"], x["confirmation"]
    lv = {a["actor"]: (a["trigger"]["level"], a["cancel"]["level"], a["target"]["level"]) for a in before["row"]["answers"] if a["symbol"]==s and a["status"]=="idea"}
    p = P["value"]
    print(s, "цена", p, "времена до решения", [D-t for t in P["times"]], "| котировка", q["value"], D-q["verified_ms"], "| вход/отмена/цель", lv)
    print("  порог", p+2*f, "ход", 2*f, f"{200*f/p:.2f}%", "| соседи", {X: (c.linked.INITIAL-p-f)+(X-f)-c.linked.INITIAL for X in (p+2*f-1,p+2*f,p+2*f+1)})
print("допуск, получено относительно решения", [(m["kind"], m["through_ms"]-D, m["got_ms"]-D) for m in json.loads((j/"listings").read_bytes()) if m["kind"]=="mark"])
w = d.Window.__new__(d.Window)
w.store, w.active, w.tk = store, None, Mock()
w.body, w.picker, w.canvas, w.show_button, w.label = Mock(), Mock(), Mock(), Mock(), Mock()
w.body.winfo_children.return_value = []; w.picker.get.return_value = name
sys.modules.setdefault("tkinter", Mock()); sys.modules.setdefault("tkinter.font", sys.modules["tkinter"].font)
g = sys.modules["tkinter"].font.Font.return_value; g.metrics.return_value = 18; g.measure.return_value = 35
w.open(); assert w.active == name
views = {"окно": [x.args[1] for x in w.label.call_args_list]}
for ext in ("html","svg"):
    t = (j.parent/"screen"/("before."+ext)).read_text()
    if ext=="html": t = re.sub(r"<style>.*?</style>", "", t, flags=re.S)
    views[ext] = [u for u in (html.unescape(v).strip() for v in re.sub(r"<[^>]+>", "\n", t).splitlines()) if u]
for k, L in views.items():
    print("###", k); print("   "+"\n   ".join(L))
    print("  >> 62/72 или слова порога:", [u for u in L if re.search(r"\b(62|72)\b|безубыт|порог|окуп|покры", u, re.I)])
print("профиль не изменён", tree()==old, len(old), "| вызовов будущего", len(calls), "| этапы", [p.name for p in store.paths(name)[0].iterdir()])
```
