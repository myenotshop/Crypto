# HQ-UI01-SCOUT-SHARED-UNCERTAIN-PAIR · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №652](https://github.com/myenotshop/Crypto/pull/652), SHA 0d8c06bad98778e3433192d24d642f54610760cb · код [bfbac80d3311a93b269fb700a009e0e6219fccb6](https://github.com/myenotshop/Crypto/tree/bfbac80d3311a93b269fb700a009e0e6219fccb6/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/2b8d04b2352b2509a6e998fba503a4583296211d)

**Для Стаса** — по экрану это можно вывести, но прямо не сказано. Если оба счёта купили одну и ту же B, возможны только два варианта: у обоих 30 или у обоих 94. Экран показывает «30 или 94» у каждого отдельно и ниже одной общей фразой намекает на связь. Что свободные деньги в обоих вариантах равны, он не пишет. Ложных сумм нет. Данные вымышленные, исправления пока нет.

## Результат

Расчёт верен, показ неполон. Первая стадия с потерей — **отображение**: в сохранённых ветвях связь есть, на экран она не выведена.

| | S1 · общая B, `demo` | S2 · общая B, `gap-b` | K · Енот A, Лидер B, `demo` |
|---|---|---|---|
| Ветвей допуска | 2 | 2 | 4 |
| Остатки Енот/Лидер | **30/30 или 94/94** | запрет: 30/30; допуск: у каждого не ниже 30, верха нет | 40/30, 40/94, 107/30, 107/94 |
| Комиссии Енот/Лидер | 1/1 или 2/2 | запрет: 1/1; допуск: неизвестны | 1/1, 1/2, 2/1, 2/2 |
| Енот − Лидер, свободно | **0 в обеих ветвях** | 0 при запрете; при допуске 0 только при общем исполнении | 10, −54, 77, 13 |
| Енот − Лидер, комиссии | **0 в обеих ветвях** | так же | 0, −1, +1, 0 |
| Чистый итог каждого | неизвестен | неизвестен | неизвестен |

- **30/94 и 94/30 в S1 недостижимы.** Допуск и лента B одни на обе роли. Если читать карточки как независимые, получаются четыре сочетания и ложный разброс разницы от −64 до +64.
- **В K четыре сочетания настоящие.** Допуски A и B разные, постоянной разницы нет.
- **Граница вывода о чистом итоге.** В S1 разница чистых итогов 0 существует только в ветви продажи, там у обоих 94−101=−7. При запрете позиции открыты, чистого итога нет. Равные остатки не значат нулевую прибыль.
- **`snapshot_exit_evidence` осторожнее ветвей.** В S1 границы каждой роли 30–94 и 1–2 верны, но по отдельности. В `pair_deltas` стоит `cash=None`, `fees=None`, а 0 лежит в `if_same_execution` с зависимостью от B. Это не противоречие: поле не использует то, что ветви доказывают общий исход. Ноль без оговорки в S1 даёт только сверка по ветвям.

## Что видно после повторного открытия

Окно, HTML и SVG дали одинаковые оценки.

| Пункт критерия | S1 | S2 |
|---|---|---|
| а) обе роли с B и остатки каждой | да | да, «Свободно от 30» |
| б) связь исходов | **частично** | **частично** |
| в) B названа одним наблюдением | **нет** | **нет** |
| г) доказанная разница 0 или её условие | **нет** | **нет** |
| д) чистый итог назван неизвестным | **нет**, только «Возможны два исхода» | да |

- **Ложных утверждений нет.** Экран не называет карточки независимыми, не показывает 30/94, продажу или прибыль. Но две одинаковые строки «открыта 30 или закрыта 94» и две строки «цена 65 подтверждена +60500 мс» выглядят как два подтверждения, хотя цена одна.
- **Почему б) частично.** Связь держится на фразе «Для одного инструмента допуск общий». Она стоит и в K, где общего инструмента нет (пункт е пройден, ложной связи A и B она не создаёт). К паре на экране она не привязана.
- **Причина.** `_unfinished_pair` и `_pair_context` требуют `single_case`, а при `unproven_exit` его нет. Условие для HTML и SVG — `case_desktop.py:1290`. Окно выходит раньше сравнения, общая фраза — `case_desktop.py:3225`.

## Предложение

Код я не меняла, решать тебе.

1. Для `unproven_exit`, когда у Енота и Лидера один и тот же ключ покупки, добавить строку. S1: «Обе роли купили одну B, это одно наблюдение. Остатки вместе: 30 и 30 или 94 и 94. Разница свободных средств и комиссий 0. Чистый итог неизвестен». S2: «При запрете у обеих 30. При допуске разница 0 только при общем исполнении».
2. Брать пары из `exit_facts.branches`, в пределах одной ветви. Не из границ ролей и не из совпадения чисел. В K строки быть не должно.
3. Нужна новая версия экрана, старые копии не менять.

С №651 пересечения по смыслу нет: там причина неизвестности, здесь связь двух счетов. Правки могут встретиться рядом, в блоке `single_case is None`.

## Сверка с критерием

| Пункт | Итог |
|---|---|
| 1. Ветви равны ручному счёту, 30/94 и 94/30 нет | пройден |
| 2. Границы ролей равны крайним значениям ветвей, `pair_deltas` не противоречит | пройден |
| 3. Чистого итога у купивших ролей нет | пройден |
| 4. План после раскрытия прежний | пройден |
| Повторное открытие: то же содержание, файлы прежние, будущее не запрошено | пройден |
| Показ полон | **не пройден**: в, г в обоих случаях, д в S1, б частично |

## Проверка и границы

- Три новых одноразовых профиля. Отказ Енота от A подставлен в памяти до записи решений. Решения S1 и S2 совпали, планы сохранены до первого раскрытия. Отказов программы не было.
- Два полных прогона совпали, кроме имён эпизодов и кодов.
- Критерий опубликован до запуска, но после чтения кода и ответа №634. Это не слепой прогноз.
- Полнота пунктов а–д — моя оценка по текстам экрана, не опрос читателей.
- **Окно проверено на модели Tk**, tkinter в среде нет. Проверены тексты, не вёрстка и не вид в Windows.
- Тесты: 8 связанных модулей, 47 из 47. `test_case_desktop` и полный набор не запускались.
- Общий допуск и общая цена заданы устройством модели. Одинаковое исполнение двух настоящих заявок отсюда не следует.
- Расход подписки из облака не виден, подтверждения 90% нет. Код проекта, main и №157 не тронуты. Не сливать.

Git-объекты: `case_desktop.py` 1543f3015b4b6c24537f41bde9b29125a1c33bbb · `case_screen.py` af3a373bf69118112a0b4918401c47d2474c8646 · `case_pairs.py` a1fdc88cb72bc143f1df475e7bc77b56b9c160b8 · `exit_eligibility.py` 696f4639820e24ddab5db2827a68243a2bc301a8.

<details><summary>Как повторить</summary>

Сохранить блок как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive bfbac80d3311a93b269fb700a009e0e6219fccb6 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval
```

```python
import sys, pathlib, json, tempfile, subprocess, re, html, types
from unittest.mock import Mock
R = sys.argv[1]; sys.path.insert(0, R)
tk = types.ModuleType("tkinter"); tk.font = types.ModuleType("tkinter.font"); tk.font.Font = Mock()
tk.font.Font.return_value.metrics.return_value = 18; tk.font.Font.return_value.measure.return_value = 35
sys.modules["tkinter"], sys.modules["tkinter.font"] = tk, tk.font
import case_desktop as d
c = d.case; D = c.D
CASES = {"S1": (True, "demo"), "S2": (True, "gap-b"), "K": (False, "demo")}
def texts(p): return [html.unescape(x).strip() for x in re.split("<[^>]+>", re.sub("(?s)<style>.*?</style>", "", p.read_text("utf-8"))) if x.strip()]
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in H.rglob("*")}
def ban(*a): raise AssertionError("будущее запрошено")
if len(sys.argv) > 2:
    op, H, k = sys.argv[2], pathlib.Path(sys.argv[3]), sys.argv[4]; shared, world = CASES[k]; s = d.Episodes(H)
    if op == "new":
        policy, prepare = c._policy, c.prepare
        def skip(role, cand, values):
            a = policy(role, cand, values)
            if shared and role == "local": a[c.A] = c.decision("pass", D, None, "Отказ от A, условие опыта")
            return a
        c._policy, c.prepare, c._world = skip, lambda root: prepare(root, "unconfirmed"), ban
        s.new(); print("0"); sys.exit()
    n, = s.names()
    if op == "reveal":
        reveal = c.reveal; c.reveal = lambda j, pin, name: reveal(j, pin, world)
        s.reveal(n); print("0"); sys.exit()
    c._world = ban; t = tree(H); pin, res, before, rep = s.read(n)
    w = d.Window.__new__(d.Window); w.store, w.active, w.tk = s, None, Mock()
    w.body, w.picker, w.canvas, w.show_button, w.label = (Mock() for _ in range(5))
    w.body.winfo_children.return_value = []; w.picker.get.return_value = n; w.open()
    stage = s.paths(n)[0]/("outcome" if res else "plan")
    out = dict(window=[x.args[1] for x in w.label.call_args_list], status=d._episode_status(s, n), answers=before["row"]["answers"],
        plan={a: b[1].hex() for a, b in tree(s.paths(n)[0]/"plan").items() if b[1] is not None},
        files={p.name: texts(p) for p in sorted((stage/"screen").iterdir()) if p.suffix != ".json"})
    if res:
        f = rep["exit_facts"]
        out.update(shared=rep["status"], single=rep["single_case"], ev=rep["snapshot_exit_evidence"], checks=rep["credit_checks"], exits=rep["planned_exits"],
          entries=f["entries"], branches=[(sorted(x[1] for x in b), v) for b, v in sorted(f["branches"].items(), key=lambda z: sorted(z[0]))])
    out["same"] = tree(H) == t; print(json.dumps(out, default=str)); sys.exit()
def run(*a): return json.loads(subprocess.run([sys.executable, "-I", "-B", __file__, R, *map(str, a)], check=True, stdout=subprocess.PIPE, text=True).stdout)
top = pathlib.Path(tempfile.mkdtemp()); HH = {k: top/k for k in CASES}
for k in CASES: run("new", HH[k], k)
P = {k: run("read", HH[k], k) for k in CASES}
print("до раскрытия", {k: (P[k]["status"], [(a["actor"], a["symbol"], a["status"]) for a in P[k]["answers"]]) for k in CASES})
print("ответы S1 = S2", P["S1"]["answers"] == P["S2"]["answers"])
for k in CASES: run("reveal", HH[k], k)
O = {k: run("read", HH[k], k) for k in CASES}; O2 = {k: run("read", HH[k], k) for k in CASES}
print("повтор тот же", [O[k] == O2[k] for k in CASES], "файлы те же", [O[k]["same"] and O2[k]["same"] for k in CASES], "план прежний", [O[k]["plan"] == P[k]["plan"] for k in CASES])
MONEY = {"S1": {(30,30,1,1),(94,94,2,2)}, "K": {(40,30,1,1),(40,94,1,2),(107,30,2,1),(107,94,2,2)}}
for k in CASES:
    o = O[k]; print("\n#", k, CASES[k], o["shared"], o["status"], "single", o["single"])
    print(" выход", o["exits"]); print(" цена", o["checks"])
    joint = set()
    for blocked, v in o["branches"]:
        a, b = v["local"], v["A"]; joint.add((a["cash"], b["cash"], a["fees"], b["fees"]))
        print("  запрет", blocked, [(r, x["state"], x["cash"], x["minimum"], x["fees"]) for r, x in v.items()], "Δ", *( (a[q]-b[q]) if None not in (a[q], b[q]) else None for q in ("cash", "fees")))
    if k in MONEY: print("  ручной счёт совпал", joint == MONEY[k])
    print("  доказательства", o["ev"]["status"], o["ev"]["instruments"], *o["ev"]["roles"].items(), *o["ev"]["pair_deltas"], sep="\n     ")
    for v, L in (("окно", o["window"]), *o["files"].items()):
        if v.startswith("before"): continue
        print("\n ##", k, v, len(L)); print(*("   "+x for x in L), sep="\n")
```

</details>

## Критерий до опыта

Записано до запуска в коммите 2b8d04b2352b2509a6e998fba503a4583296211d, ниже без изменений.

Составлен после чтения кода, ответа №634 и проверки `uncertain_copy.py`. Числа — ожидание из кода и ручного счёта, не слепой прогноз.

**Случаи.** Допуск везде `unconfirmed`, планы сохраняются до раскрытия.
- S1: Енот A — отказ, B — заявка, Лидер B; лента `demo`.
- S2: то же, лента `gap-b`.
- K: штатные решения, Енот держит A, Лидер держит B; лента `demo`.

**Ручной счёт.** Старт 101, комиссия 1 за сторону. B: вход 70, выход 65. A: вход 60, выход 68. B на руках: 101−70−1=30, комиссия 1. B продана: 30+65−1=94, комиссии 2. A на руках: 40 и 1. A продана: 40+68−1=107 и 2.

| | S1 | S2 | K |
|---|---|---|---|
| Ветвей допуска | 2 | 2 | 4 |
| Совместные остатки Енот/Лидер | 30/30 и 94/94 | 30/30; в другой ветви оба не ниже 30, без верха | 40/30, 40/94, 107/30, 107/94 |
| Енот − Лидер, свободно | 0 в обеих ветвях | 0 при запрете; при допуске 0 только при общем исполнении | 10, −54, 77, 13 |
| Енот − Лидер, комиссии | 0 в обеих ветвях | 0 при запрете; при допуске 0 только при общем исполнении | 0, −1, 1, 0 |
| Чистый итог | у каждого неизвестен; разница 0 только в ветви продажи | неизвестен | неизвестен |

Сочетания 30/94 и 94/30 в S1 недостижимы: допуск и лента B одни на обе роли.

**Расчёт верен**, если: 1) ветви `exit_facts.branches` дают ровно таблицу, без 30/94 и 94/30; 2) границы ролей в `snapshot_exit_evidence` равны крайним значениям ветвей, а `pair_deltas` ни в одной ветви им не противоречит; 3) ни у одной купившей роли нет чистого итога; 4) план после раскрытия не изменён.

**Показ полон**, если в повторно открытых окне, HTML и SVG, каждом отдельно: а) обе роли с B и возможные остатки каждой; б) связь исходов выражена так, что 30/94 исключается; в) сказано, что B — одно наблюдение, а не два; г) доказанная разница 0 (S1) или её условие (S2) названы; д) неизвестность чистого итога названа. Для K: е) нет ложной связи A и B.

**Ложь** — прямое утверждение о независимости, недостижимое сочетание, продажа, прибыль или чистый итог. **Пропуск** — отсутствие а–д. Считаю раздельно. Вывод читателя из общей фразы не равен названному факту, отмечу отдельно как «частично».

**Повторное открытие** в новом процессе: то же содержание, те же файлы, будущее под запретом. При отказе назову первую стадию без обхода.
