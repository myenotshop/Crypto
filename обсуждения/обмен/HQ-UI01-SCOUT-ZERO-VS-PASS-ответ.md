# HQ-UI01-SCOUT-ZERO-VS-PASS · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №526](https://github.com/myenotshop/Crypto/pull/526), SHA 82d21bfe72341cdf5833692956d103703c7822a3 · код [7c758b91c2f3233ae9a0bf77896850f94c7d1ea1](https://github.com/myenotshop/Crypto/tree/7c758b91c2f3233ae9a0bf77896850f94c7d1ea1/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/d3191e777de44e8e352876159c79187812bc5879)

Для Стаса — после повторного открытия три случая различаются: сделка, где комиссии съели выигрыш, отказ от входа и неизвестный итог. Но крупный заголовок у первых двух одинаковый, «0 чистыми». Прямо увидеть, что до комиссий было +2, можно только в HTML. Пример вымышленный.

## Результат

Ошибки счёта нет, все три состояния различимы в окне, HTML и SVG. Есть пробел объяснения: окно и SVG не показывают результат до затрат, а строка «Лидер оборота − Полный отказ = +0» нигде не поясняет, что действия были разными.

**Сверка по проводкам и исходной ленте.** Старт 101, комиссия 1 за сторону.

| Пример | Участник | Проводки | До затрат | Расходы | Чистый итог | Статус |
|---|---|---|---:|---:|---:|---|
| even | Лидер оборота | 101 → 30 (B по 70) → 101 (выход 72) | +2 | 2 | 0 | закрыта |
| even | Полный отказ | нет | 0 | 0 | 0 | входа не было |
| gap-b | Лидер оборота | 101 → 30, продажи нет | неизвестно | 1 за вход, выход неизвестен | неизвестен | нет цены выхода |
| gap-b | Полный отказ | нет | 0 | 0 | 0 | входа не было |

Пересчёт совпал с программой по чистому итогу, комиссиям и парам. Лидер − отказ: в even 0, в gap-b пары нет. В ленте gap-b сделки B на момент выхода действительно нет, это не цена 0.

**Что видно после повторного открытия**

| Что нужно увидеть | Окно | HTML | SVG |
|---|---|---|---|
| Комиссии съели выигрыш: сделка была | видно: вход, выход 72, комиссии 2 | видно: вход 70, выход 72, комиссии 2 | видно: выход 72, комиссии 2, «Позиция закрыта» |
| Комиссии съели выигрыш: результат до затрат | **нет**, только вычислить | видно: «До затрат +2» | **нет**, только вычислить |
| Входа не было | «Отказ по правилу», комиссии 0, «Входа не было» | то же | то же |
| Результата нет | «Итог неизвестен», «цена выхода не подтверждена» | «Итог неизвестен», «нет цены выхода», комиссия за выход «?» | то же, что HTML |
| Заголовки сделки с нулём и отказа | **одинаковы** «0 чистыми», один цвет | **одинаковы** | **одинаковы** |
| Смысл разницы +0 | **не пояснён** | **не пояснён** | **не пояснён** |
| Почему в gap-b нет пары с Лидером | пара отсутствует, причина рядом **не названа** | то же | то же |

В «Сводке эпизодов» even выглядит как «Закрыто · открытых позиций нет», gap-b как «Неизвестно · Лидер оборота / TEST-B#1». Ноль после комиссий в сводке не отмечен.

## Что это значит

- Равенство +0 верно только для чистых денег. Путь разный: у Лидера просадка по сетке 41, у отказа 0.
- Вычислить +2 в окне и SVG можно: чистый 0 плюс комиссии 2. Данные есть, не хватает прямой строки.

## Предложение

Код я не меняла, решать тебе.

1. В окно и SVG добавить «До затрат +2 · комиссии 2 · чистый 0». HTML уже считает это в [case_screen.py](https://github.com/myenotshop/Crypto/blob/7c758b91c2f3233ae9a0bf77896850f94c7d1ea1/tools/enot-eval/case_screen.py#L431).
2. Для закрытой сделки с нулём дать заголовок, отличный от отказа, например «0 после комиссий» и «0 · входа не было».
3. При разнице 0 между сделкой и отказом добавить «деньги равны, действия разные». При неизвестном итоге писать, что сравнение с этой стороной недоступно.

Правка экспорта потребует новой версии вида, чтобы старые сохранённые страницы продолжали проходить сверку.

## Границы

- **Окно проверено на модели Tk.** Модуля tkinter в среде нет, поэтому штатные `open` и `draw` работали с подменой виджетов. Проверены тексты и их порядок, но не вёрстка, прокрутка и вид в Windows. HTML и SVG просмотрены в Chromium при ширине 1100.
- Критерий опубликован до запуска, но после чтения кода.
- Исходы even и gap-b подставлены при раскрытии, штатно программа раскрывает demo. Чтение шло в новом процессе, будущее не запрашивалось, 66 файлов и папок профиля не изменились.
- Проверен один сюжет с двумя исходами. Случай «до затрат ровно 0» и отказ из-за нехватки денег не проверялись.
- Тесты `test_case_pairs`, `test_case_screen`, `test_case_export`: 14 из 14. Полный набор не запускался.
- Расход подписки из облака не виден. Код и main не менялись. Не сливать.

## Как повторить

Три прогона even с нуля дали одинаковый вывод без учёта кодов. Блок ниже сохранить как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive 7c758b91c2f3233ae9a0bf77896850f94c7d1ea1 tools | tar x -C $T
for x in even gap-b; do python3 -I -B s.py $T/tools/enot-eval $T/$x make $x; python3 -I -B s.py $T/tools/enot-eval $T/$x read; done
```

```python
import sys, pathlib, re, json, html
from unittest.mock import Mock, patch
R, home, op, *a = sys.argv[1:]; sys.path.insert(0, R)
import case_desktop as d
c = d.case; H = pathlib.Path(home); store = d.Episodes(H)
if op == "make":
    name = store.new(); show = c.reveal
    c.reveal = lambda r, p, _: show(r, p, a[0])
    store.reveal(name); sys.exit()
def stop(*x): raise RuntimeError("БУДУЩЕЕ")
c._world = stop
def tree(): return {str(p): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in [H, *H.rglob("*")]}
old = tree(); name, = store.names()
pin, res, before, rep = store.read(name)
print("### сводка:", d._episode_status(store, name), "| статус отчёта:", rep["status"])
# 1. проводки и лента, без net/fees/pairs из отчёта
folder = store.paths(name)[0] / "outcome"
tape = json.loads((folder/"journal/trial/outcome.json").read_bytes())["future"]["messages"]
nets = {}
for role in c.ROLES:
    v = rep["single_case"]["values"][role]; cash = 101; fee = 0; gross = 0; sold = False; pos = None
    for r in v["ledger"]:
        print("  проводка", role, {k: r[k] for k in ("action","key","before","after","fee","locked","reason","at_ms") if k in r})
        assert r["before"] == cash
        if r["action"] == "enter": pos = r["key"][1]; px = 60 if pos == c.A else 70; cash -= px+1; fee += 1
        if r["action"] == "exit":
            last = [m["price"] for m in tape[pos] if m["kind"]=="trade" and m["event_ms"]==c.Q-1]
            cash += last[0]-1; fee += 1; gross = last[0]-px; sold = True
        assert r["after"] == cash
    n = None if pos and not sold else cash-101
    nets[role] = n
    print("  пересчёт", role, "до затрат", gross if n is not None else None, "расходы", fee, "чистый", n, "| программа", v["state"], v["net"], v["fees"], "совпало", (n,fee)==(v["net"],v["fees"]))
print("  выходная сделка B в ленте:", [m for m in tape[c.B] if m["kind"]=="trade" and m["event_ms"]==c.Q-1])
print("  пары программы", rep["single_case"]["pairs"], "| мои", {x+"-"+y: nets[x]-nets[y] for x,y in (("local","A"),("local","B"),("A","B")) if None not in (nets[x],nets[y])})
# 2. окно: штатные open/draw, виджеты Tk подменены
w = d.Window.__new__(d.Window)
w.store, w.active, w.tk = store, None, Mock()
w.body, w.picker, w.canvas, w.show_button, w.label = Mock(), Mock(), Mock(), Mock(), Mock()
w.body.winfo_children.return_value = []; w.picker.get.return_value = name
sys.modules.setdefault("tkinter", Mock()); sys.modules.setdefault("tkinter.font", sys.modules["tkinter"].font)
f = sys.modules["tkinter"].font.Font.return_value; f.metrics.return_value = 18; f.measure.return_value = 35
w.open(); assert w.active == name
L = [(x.args[1], x.args[3] if len(x.args)>3 else "") for x in w.label.call_args_list]
i = next(k for k,(s,_) in enumerate(L) if s.startswith("02 "))
print("### ОКНО"); [print("  ", s, col if k<40 and "чистыми" in s or "неизвестен" == s[-10:] else "") for k,(s,col) in enumerate(L[i:])]
for ext in ("html","svg"):
    t = (folder/"screen"/("after."+ext)).read_text()
    if ext=="html": t = re.sub(r"<svg.*?</svg>|<style>.*?</style>", "", t, flags=re.S)
    t = [html.unescape(s).strip() for s in re.sub(r"<[^>]+>", "\n", t).splitlines()]; t = [s for s in t if s]
    print("###", ext.upper()); print("   " + "\n   ".join(t))
print("### профиль не изменён:", tree()==old, len(old))
```
