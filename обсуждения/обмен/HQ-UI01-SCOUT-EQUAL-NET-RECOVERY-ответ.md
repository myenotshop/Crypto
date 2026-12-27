# HQ-UI01-SCOUT-EQUAL-NET-RECOVERY · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №588](https://github.com/myenotshop/Crypto/pull/588), SHA 3296a816484f76b9e87fb0dfc1a5d93d07cdd8b3 · код [6bb714d7bbacf4a3256daa5875924cb0f0026bfc](https://github.com/myenotshop/Crypto/tree/6bb714d7bbacf4a3256daa5875924cb0f0026bfc/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/d206cb53aa39a06ffeb5932243b6266e73f117aa)

**Для Стаса** — заметить расхождение можно, понять его на экране сверки нельзя. Программа честно пишет «Один план, разные исходы» и просит сохранить обе копии. Но она показывает только два длинных кода. Что у Лидера оборота просадка 41 в одной копии и 1 в другой, она не говорит. Данные вымышленные.

## Результат

Профиль 1 — `even`, цена B №2 равна 30. Профиль 2 — то же, но 70. Контроль — полная копия раскрытого профиля 1.

| | Профиль 1 | Профиль 2 |
|---|---|---|
| Код плана, проводки, комиссии | одинаковы | одинаковы |
| Итоги Енот / Лидер / отказ | +6 / 0 / 0 | +6 / 0 / 0 |
| Пары | +6, +6, 0 | +6, +6, 0 |
| Счёт Лидера в точке +20 с | 60 | 100 |
| **Просадка Лидера оборота** | **41** | **1** |
| Просадка Енота / отказа | 9 / 0 | 9 / 0 |
| Строка обзора | Закрыто · открытых позиций нет | та же |

| Сверка | Состояние | Сообщение |
|---|---|---|
| 1 → 2 и 2 → 1 | `conflict` | Один план, разные исходы. Сохраните обе копии. Затем два полных кода |
| 1 → контроль и обратно | `match` | Коды плана и исхода совпадают в обеих записях этого эпизода |

| Пункт критерия | Итог |
|---|---|
| 1. Различие в одном поле, деньги равны | пройден |
| 2. Просадка 41 и 1 только у Лидера | пройден |
| 3. Сверка в обе стороны и контроль | пройден |
| 4. Будущее не запрошено, файлы не изменены | пройден |
| 5. Расхождение обнаружено | пройден |
| 6. Расхождение объяснено: участник, показатель, оба значения | **не пройден, нет ни одного из трёх** |
| 7. Сверка не выбирает верную копию | пройден |

## Что видит пользователь

- **Сверка заменяет карточку.** До неё у профиля 1 видно «Просадка 41 · шаг 10 с» и «Цена 30». После неё остаются имя эпизода, сообщение и пояснение, активного эпизода нет. «Открыть прежний» возвращает те же строки, но только текущей записи.
- **Вторую карточку окно не открывает.** Папка профиля в `main()` задана жёстко. Просадка 1 есть во второй папке, в `sessions/<эпизод>/outcome/screen/after.html`, но сверка туда не направляет. По первым 12 знакам кода файл можно связать с сообщением.
- **Вид сообщения не зависит от важности различия.** Дополнительно, как записано в критерии, я сравнила профиль 1 ещё с двумя:

| Второй профиль | Что изменилось | Сообщение |
|---|---|---|
| `reverse` | итоги −9 и +10 вместо +6 и 0 | то же, другой код |
| та же сделка получена на 1 мс позже | итоги и просадки прежние, пропала проверка минуты | то же, другой код |

Значит, по экрану сверки не отличить другие деньги, другую просадку и сдвиг получения на 1 мс.

## Причина и предложение

`_compare_episode` (`case_desktop.py`, строка 1789) читает и проверяет обе записи целиком, но берёт из чтения только коды: `read(name)[:2]`. Нужные отчёты уже получены и отбрасываются. Второе чтение и запрос будущего не понадобятся.

1. При равном плане и разных исходах добавить под текущим сообщением различия по участникам. Например: «Лидер оборота · итог 0 в обеих · просадка 41 в текущей, 1 во второй». Начала бы с этого.
2. Если итоги и просадки равны, писать: «Итоги и просадки равны, различаются данные журнала». Не называть такие исходы одинаковыми.
3. Неизвестную просадку показывать как есть, «от 1, верх неизвестен», без числовой разницы.
4. Оставить коды, `conflict` и фразу о том, что сверка не определяет исходную копию. Меньшая просадка не довод в пользу копии. Кнопку выбора не добавлять.
5. Закрепить тестом этот случай в обе стороны, контроль, `reverse` и сдвиг на 1 мс.

Код я не меняла, предложение не испытано.

## Проверка и границы

- Каждое раскрытие и каждая сверка шли в отдельном процессе. Три прогона дали одинаковый результат, кроме имён эпизодов и кодов: они новые в каждом прогоне.
- Неизменность проверена по составу, байтам и времени изменения обоих профилей, включая сверку через окно.
- **Окно — макет.** Модуля tkinter в среде нет, поэтому выполнялись настоящие `open`, `compare_copy` и `draw`, а виджеты и выбор папки подменены. Проверены строки и порядок вызовов. Отрисовка, перенос длинных кодов и Windows не проверялись.
- Тесты `test_case_desktop`, `test_case_screen`, `test_case_export`, `test_case_pairs`, `test_equity_grid`: 129 из 156 прошли, 27 не выполнились, у всех причина — нет tkinter. Полный набор не запускался.
- Критерий записан после чтения кода, поэтому это не слепая проверка. Два разных исхода одного плана созданы намеренно, частоту таких случаев опыт не оценивает. О рынке и прибыльности он не говорит.
- Расход подписки из облака не виден, подтверждения 90% нет. Код проекта, main и №157 не тронуты. Не сливать.

Git-объекты: `case_desktop.py` 664b593ef0f3f268fd2f03fb61e53f90e4c8dc41 · `case_screen.py` af3a373bf69118112a0b4918401c47d2474c8646 · `equity_grid.py` c8bfb7ec88362ba0ad650464df66086505aa117e.

<details><summary>Как повторить</summary>

Сохранить блок как `s.py` вне репозитория. Около 15 секунд.

```bash
T=$(mktemp -d); git archive 6bb714d7bbacf4a3256daa5875924cb0f0026bfc tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval make
```

```python
import sys, json, types, shutil, pathlib, tempfile, subprocess
from unittest.mock import Mock, patch
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d
c, D, real, calls = d.case, d.case.D, d.case._world, []
def tape(kind):
    w = real("reverse" if kind == "reverse" else "even")
    for r in w["messages"][c.B]:
        if r["kind"] == "trade" and r["seq"] == 2:
            if kind == "price70": r["price"] = 70
            if kind == "late1": r["received_ms"] += 1
    return w
def tree(H): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in [H, *H.rglob("*")]}
def deny(name): calls.append(name); raise RuntimeError("future requested")
def window(store, dialog):
    tk = types.ModuleType("tkinter"); tk.filedialog = types.ModuleType("tkinter.filedialog"); tk.font = Mock()
    tk.filedialog.askdirectory = lambda **k: dialog
    tk.font.Font.return_value.metrics.return_value = 18; tk.font.Font.return_value.measure.return_value = 35
    sys.modules.update({"tkinter": tk, "tkinter.filedialog": tk.filedialog, "tkinter.font": tk.font})
    w = d.Window.__new__(d.Window); w.store, w.active, w.tk = store, None, Mock()
    w.body, w.picker, w.canvas, w.show_button, w.label = (Mock() for _ in range(5))
    w.body.winfo_children.return_value = []; w.picker.get.return_value = ""
    w.picker.set.side_effect = lambda n: setattr(w.picker.get, "return_value", n)
    return w
def said(w): return [str(x.args[1]) for x in w.label.call_args_list]
if op == "reveal":
    s = d.Episodes(sys.argv[3]); n, = s.names()
    c._world = lambda name: calls.append(name) or tape(sys.argv[4])
    s.reveal(n); assert calls == ["demo"]; sys.exit()
if op == "look":
    H, O = map(pathlib.Path, sys.argv[3:5]); s, o = d.Episodes(H), d.Episodes(O); n, = s.names(); c._world = deny
    t = tree(H), tree(O)
    pin, res, b, r = s.read(n); sc = r["single_case"]
    msg = d._compare_episode(s, o, n)
    w = window(s, str(O.resolve())); w.picker.set(n); w.open(); before = said(w); shown = w.active == n
    w.label.reset_mock(); cleared = Mock(wraps=w.clear); w.clear = cleared
    w.compare_copy(n, pin, res); after = said(w); active = w.active
    w.label.reset_mock(); w.open(); again = said(w)
    j = s.sessions/n/"outcome"
    print(json.dumps(dict(pin=pin, res=res, status=msg[0], msg=msg[1], calls=calls, same=(tree(H), tree(O)) == t,
        shown=shown, cleared=cleared.call_count, screen=after, active=active, again=again == before, status_row=d._episode_status(s, n),
        accounts={k: dict(ledger=v["ledger"], net=v["net"], fees=v["fees"], dd=v["valuation"]["drawdown"], nodes=v["valuation"]["nodes"]) for k, v in sc["values"].items()},
        pairs=sc["pairs"], tape=json.loads((j/"journal"/"trial"/"outcome.json").read_bytes())["future"]["messages"],
        window=before), default=str)); sys.exit()
def run(*a):
    p = subprocess.run([sys.executable, "-I", "-B", __file__, R, *map(str, a)], stdout=subprocess.PIPE, text=True, check=True)
    return json.loads(p.stdout) if p.stdout else None
T = pathlib.Path(tempfile.mkdtemp()); base = T/"plan"; n = d.Episodes(base).new()
assert d.Episodes(base).read(n)[1] is None
for k in ("even", "price70", "reverse", "late1"): shutil.copytree(base, T/k)
for k in ("even", "price70", "reverse", "late1"): run("reveal", T/k, k)
shutil.copytree(T/"even", T/"control")
out = {}
for a, b in [("even","price70"),("price70","even"),("even","control"),("control","even"),("even","reverse"),("even","late1"),("late1","even"),("reverse","even")]:
    x = out[a+">"+b] = run("look", T/a, T/b)
    print("==", a, ">", b, x["status"], "| будущее", x["calls"], "| файлы те же", x["same"], "| карточка была", x["shown"], "очисток", x["cleared"], "активен", x["active"], "| возврат тот же", x["again"])
    for l in x["screen"]: print("   ", l.replace("\n", " // "))
e, p = out["even>price70"], out["price70>even"]
print("план", e["pin"] == p["pin"], "исход", e["res"] == p["res"], "пары", e["pairs"] == p["pairs"], e["pairs"])
print("лента", [(s, x, y) for s in e["tape"] for x, y in zip(e["tape"][s], p["tape"][s], strict=True) if x != y])
for k in e["accounts"]:
    x, y = e["accounts"][k], p["accounts"][k]
    print(k, "проводки", x["ledger"] == y["ledger"], "итог", x["net"], y["net"], "комиссии", x["fees"], y["fees"], "просадка", x["dd"], y["dd"])
    print("   узлы", [(u, v) for u, v in zip(x["nodes"], y["nodes"]) if u != v])
import difflib
for q, z in (("even>price70","price70>even"),("even>price70","late1>even")):
    print("--- строки карточки", q, z); print("\n".join(l for l in difflib.unified_diff(out[q]["window"], out[z]["window"], lineterm="", n=0)))
for k in ("even>price70","price70>even","reverse>even","late1>even"): print(k, out[k]["status_row"], [a["dd"] for a in out[k]["accounts"].values()], [a["net"] for a in out[k]["accounts"].values()])
```

</details>
