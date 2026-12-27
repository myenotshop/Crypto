# HQ-UI01-SCOUT-TRANSFER-GUARD-EVIDENCE · ответ

**Состояние — answered.** 27.12.2026 · Светочка · [ASK №678](https://github.com/myenotshop/Crypto/pull/678), голова b45d0eae665fb6e50d88e5590982dda2ee7eb0f1.

Для Стаса — «Сверка копии» верно подтверждает, что план и исход в двух папках одни и те же. Но она не говорит, что сохранённые страницы разные: в старой нет времени запрета, в новой есть. Молчание старой страницы не означает, что данных нет. Проверено на учебном примере и модели окна, настоящее окно не открывалось.

Проверены новая версия (выпуск 33) 1b801c9e4bbcafb905e9ad5491eb6c2aa5696792 и старая (выпуск 32) cec9af3d2ed6aa1c11b93c825ee0dcf27b973abf. Пара получена штатно, файлы и ключи не подгонялись. На main есть файл этого ID с окончанием `-до.md`. До ответа я его не открывала.

## Вывод

1. **Устаревшее отображение от нехватки данных отличить можно, но не по надписи сверки.** Отличие видно, если открыть старую копию новой программой: окно восстанавливает запрет из журнала.
2. Для B запрет доказан в обеих копиях. Настоящая неизвестность относится только к выходу A.
3. **Минимальный опровергающий пример** — один план, `unclear A` и `stop_exit B`, одна копия раскрыта выпуском 32, другая 33. Сверка пишет «Коды плана и исхода совпадают», а `after.html` и `after.svg` различаются. Значит, из совпадения нельзя выводить, что сохранённые страницы одинаковы.

## Что допустимо утверждать на каждом шаге

| Шаг | Факт | Допустимый вывод |
|---|---|---|
| Копирование плана до раскрытия | Содержимое файлов одинаково | Один план |
| Сверка раскрытой копии с нераскрытой | `pending`, «План совпадает. Для сверки нужны два уже раскрытых исхода.» | Об исходе ничего |
| Раскрытие версиями 32 и 33 | Коды плана и исхода одинаковы | Одни исходные данные и один исход |
| Новая сверяет старую с новой, оба направления | `match`, «Коды плана и исхода совпадают в обеих записях этого эпизода.» | Каждая копия прошла проверку по своему выпуску, исход один. О равенстве страниц вывода нет |
| Новая открывает обе копии | Текст модели окна одинаков, время запрета есть | Сведения о запрете есть в обоих журналах |
| Старая сверяет пару, оба направления | `unchecked`, «Сверка не пройдена. Проверьте обе записи и версию программы.» | Не конфликт и не доказательство повреждения: выпуск 32 не читает формат 33 |

## Где видно отличие

Случай `unclear A`, `stop_exit B`. Время указано от решения.

| Строка | HTML и SVG, выпуск 32 | HTML и SVG, выпуск 33 | Новое окно, обе копии |
|---|---|---|---|
| «Позиция открыта, выход запрещён» | есть | есть | есть |
| «Запрет выхода с +40000 мс» (действие) | нет | есть | есть |
| «Сообщение получено +40100 мс · за 19900 мс до планового выхода» | нет | есть | есть |
| «Итог запрета подтверждён +60100 мс» | нет | есть | есть |
| «Продажи и зачисления нет» | нет | есть | есть |
| «Открыта 1 ед. TEST-B#1. Свободно 30. Комиссия за вход 1. Чистый итог неизвестен.» | нет | есть | есть |

- Старая страница сам запрет показывает. В ней нет его времени, подтверждения и строки об остатке.
- Файл `listings` с сообщениями о запрете в обеих копиях побайтно одинаков.
- Всего между копиями различаются пять файлов: `after.html`, `after.svg`, `screen/receipts.json` (версия 32 или 33) и две зависимые квитанции, `receipts/<эпизод>/outcome` и `disclosures/<эпизод>/complete`.
- Список старой программы пишет для своей копии «Допуск выхода не подтверждён · неясен охват · TEST-A#1», а новой — «Открыто · Лидер оборота / TEST-B#1 | …». Журнал при этом один.

## Проводки

| Случай | Роль с запретом | Другая роль |
|---|---|---|
| `unclear A`, `stop_exit B` | Лидер, B: 101 → 30, комиссия 1, только вход, чистый итог неизвестен | Енот, A: 40 при комиссии 1 либо 107 при комиссиях 2 |
| `unclear B`, `stop_exit A` | Енот, A: 101 → 40, комиссия 1, только вход, чистый итог неизвестен | Лидер, B: 30 при комиссии 1 либо 94 при комиссиях 2 |

У роли с запретом проводки продажи нет ни в одной из ветвей. Проводки в обеих копиях совпали. Разница Енот − Лидер по свободным средствам и комиссиям в первом случае +10 и 0 либо +77 и +1, во втором +10 и 0 либо −54 и −1. Это не разница прибыли.

## Контроли

| Контроль | Результат |
|---|---|
| Обе копии выпуска 32 | `match`, все файлы одинаковы |
| Обе копии выпуска 33 | `match`. Надпись та же, что у смешанной пары, поэтому по ней случаи не различить |
| Зеркальный `unclear B`, `stop_exit A` | То же расхождение страниц при `match` |
| Только `unclear A`, запрета нет | `match`, HTML и SVG 32 и 33 побайтно одинаковы. Строк о запрете нет и в новом окне, статус «неизвестно» |
| Только `stop_exit B` | `match`, страницы одинаковы. Время запрета было уже в выпуске 32, пробел относится к смешанному случаю |
| Та же основа, у A нет цены выхода | `conflict`: «свободно 40 или 107» против «не ниже 40, верх неизвестен · цена выхода не подтверждена» |
| Та же основа, цена выхода A 1 вместо 68 | `conflict`: «40 или 107» против «точно 40» |
| Изменена цифра в HTML, SVG или `listings` отдельной копии | `unchecked` в обоих направлениях, в списке «Не проверено · ошибка чтения · остаток возможен» |

Нехватка цены A изменила исход и дала `conflict`, а смена выпуска дала `match`. Контроль «только `unclear A`» показывает, что новая программа не придумывает запрет, когда его нет.

## Предложение, не внедрено

При `match` сравнить уже проверенные версии экрана. Если они разные, добавить, например: «Сохранённые страницы сделаны разными выпусками (32 и 33), их текст может отличаться. Откройте запись в этой программе». Статус `match` не менять. Условие «может» нужно: в двух контролях страницы разных выпусков совпали. Приёмка — смешанная пара получает строку в обе стороны, пары одного выпуска не получают.

## Проверка и ограничения

- Четыре случая прогнаны заново, каждый шаг в отдельном процессе с модулями одной версии. Из 38 сверок 16 `match`, 4 `conflict`, 4 `pending`, 14 `unchecked`, все объяснены выше. Чтение и сверка не изменили содержимое и mtime файлов четырёх основных копий. Повторное раскрытие отклонено во всех прочитанных копиях.
- `held_recovery.py` прошёл на новой версии и с `--baseline` на старой. Из 184 тестов `test_case_desktop.py` новой версии 183 прошли в общем прогоне. Последний, `test_keyboard_hooks_installed_during_initial_layout`, сначала упал из-за неполной заглушки tkinter и прошёл отдельно после её дополнения.
- **Модель интерфейса.** Настоящие `_compare_episode`, `compare_copy` и подготовка текста окна, но виджеты и выбор папки заменены заглушками. **Реальное окно не проверено**: в среде нет tkinter, установки запрещены. Перенос строк, видимость на экране, Windows и физический перенос между компьютерами открыты. Перенос здесь — копирование папок в Linux.
- Данные синтетические, о рынке и прибыли вывода нет. Проверены только выпуски 32 и 33. Сети, торговли и правок продукта в опытах не было. Расход квоты отсюда не виден.

## Воспроизведение

Каталог `tools` каждой версии нужен целиком: `git archive <SHA> tools | tar x -C <new|old>`. Python 3.13. Рядом с `transfer.py` создать `stub/tkinter` с четырьмя файлами:

- `__init__.py` — `class TclError(Exception): pass` и строка `Canvas = Button = Label = Frame = Tk = None`
- `font.py` — `class Font: pass`
- `filedialog.py` — `def askdirectory(**k): raise AssertionError`
- `ttk.py` — `Combobox = Scrollbar = None`

Запуск: `python3 -B transfer.py <new>/tools/enot-eval <old>/tools/enot-eval <новая папка> [AB BA A- -B]`, пути абсолютные. Имена эпизодов и коды при каждом запуске новые, сравнивать нужно их равенство внутри запуска.

<details><summary>transfer.py</summary>

```python
"""python -B transfer.py <new>/tools/enot-eval <old>/tools/enot-eval <empty dir>
Каждый шаг выполняется отдельным процессом с модулями ровно одной версии."""
import hashlib, json, shutil, subprocess, sys
from pathlib import Path
from unittest.mock import Mock, patch

def rows(c, unclear, held):
    out = []
    for kind, uid, off in (("unclear", unclear, 30000), ("stop_exit", held, 40000)):
        if uid:
            out.append(dict(kind=kind, source=c.SOURCE, seq=len(out)+1, uid=uid,
                            effective_ms=c.D+off, got_ms=c.D+off+100))
    out.append(dict(kind="mark", source=c.SOURCE, through_ms=c.Q, last=len(out), got_ms=c.Q+100))
    return out

def step(tool, op, *a):
    sys.path.insert(0, str(Path(__file__).parent/"stub")); sys.path.insert(0, tool)
    import case_desktop as d
    from test_case_desktop import Desktop
    c = d.case
    assert Path(d.__file__).parent == Path(tool)
    noworld = patch.object(c, "_world", side_effect=AssertionError("future"))
    def T(home):
        t = Desktop(); t.home = Path(home); t.store = d.Episodes(home); return t
    if op == "plan":
        home, u, h = a
        t = T(home)
        with t.listing_prefix(rows(c, dict(A=c.A, B=c.B).get(u), dict(A=c.A, B=c.B).get(h))), noworld:
            name = t.store.new()
        return dict(name=name, pin=t.store.read(name)[0])
    if op == "reveal":
        home, name, world = a
        s = d.Episodes(home); w = c._world("demo")
        if world == "noprice":   # иной исход: нет последней цены A
            w = c._world(next(k for k in ("gap-a", "gap") if _ok(c, k)))
        if world == "price1":
            w["messages"][c.A][-2]["price"] = 1
        with patch.object(c, "_world", return_value=w):
            return dict(result=s.reveal(name))
    if op == "read":
        home, name = a
        t = T(home); before = d.inventory(Path(home))
        with noworld:
            st = d._episode_status(t.store, name)
            out = dict(status=st)
            if st[0] == "failed": return out
            pin, res, _, rep = t.store.read(name)
            screen = t.store.paths(name)[0]/"outcome"/"screen"
            views = dict(window="\n".join(t.rendered(name)))
            for e in ("html", "svg"): views[e] = (screen/("after."+e)).read_text("utf8")
            marks = ("Позиция открыта, выход запрещён", "Запрет выхода с +40000 мс", "Сообщение получено +40100 мс",
                     "Итог запрета подтверждён +60100 мс", "Продажи и зачисления нет", "Открыта 1 ед.",
                     "Разница чистых итогов неизвестна")
            out.update(pin=pin, result=res, screen=json.loads((screen/"receipts.json").read_bytes())["version"],
                       marks={k: [m in v for m in marks] for k, v in views.items()},
                       sha={e: hashlib.sha256((screen/("after."+e)).read_bytes()).hexdigest()[:16] for e in ("html", "svg")},
                       window=hashlib.sha256(views["window"].encode()).hexdigest()[:16],
                       holds={r: [b["key"][1], b["after"], b["fee"], n] for r, (b, n) in rep.get("verified_holds", {}).items()},
                       mixed=rep.get("mixed_exit"))
            led = {}
            if rep["single_case"]:   # один исход, без ветвления
                for role in c.ROLES:
                    x = rep["single_case"]["values"][role]
                    led[role] = [x["state"], [[r["action"], r["before"], r["after"], r["fee"]] for r in x["ledger"]], x["fees"], x["net"]]
            for v in rep.get("conditional_envelope") or []:
                if v["shared"] is None: continue
                run, = v["shared"]
                for role, acc in zip(c.ROLES, run["accounts"]):
                    led.setdefault(role, []).append([[r["action"], r["before"], r["after"], r["fee"]] for r in acc["ledger"]
                                                     if r["action"] != "skip"] + [[acc["cash"], acc["fees"], acc["net"]]])
            out["ledger"] = led
            j = t.store.paths(name)[0]/"outcome"/"journal"
            out["listings"] = hashlib.sha256((j/"listings").read_bytes()).hexdigest()[:16]
            again = None
            try: t.store.reveal(name)
            except ValueError as e: again = str(e)
            out["again"] = again
        assert before == d.inventory(Path(home))
        return out
    if op == "compare":
        left, right, name = a
        t = T(left); w = t.controller(); w.tk = Mock(); w._wrapped = Mock()
        with noworld:
            pure = d._compare_episode(t.store, d.Episodes(right), name)
            try: pin, res = t.store.read(name)[:2]
            except Exception: return dict(status=pure[0], msg=pure[1], window=None)
            w.active = name; w.picker.set(name)
            with patch("tkinter.filedialog.askdirectory", return_value=str(right)):
                w.compare_copy(name, pin, res)
        shown = [x.args[1] for x in w._wrapped.call_args_list]
        return dict(status=pure[0], msg=pure[1], window=shown == [pure[1]])

def _ok(c, k):
    try: c._world(k); return True
    except Exception: return False

def main(new, old, root):
    root = Path(root); V = dict(new=new, old=old)
    def go(v, *a):
        p = subprocess.run([sys.executable, "-B", __file__, "--step", V[v], *map(str, a)], capture_output=True, text=True)
        if p.returncode: return dict(FAILED=p.stderr.strip().splitlines()[-1])
        return json.loads(p.stdout.splitlines()[-1])
    def show(k, v): print("  ", k, json.dumps(v, ensure_ascii=False))
    def seal(h): return {p.relative_to(h).as_posix(): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
                         for p in sorted(Path(h).rglob("*")) if p.is_file()}
    for u, h in [tuple(x) for x in (sys.argv[4:] or ("AB", "BA", "A-", "-B"))]:
        print("\n#### unclear", u, "stop_exit", h)
        b = root/(u+h); P = b/"plan0"; b.mkdir(parents=True)
        pl = go("old", "plan", P, u, h); show("план вып.32", pl); n = pl["name"]
        C = {k: shutil.copytree(P, b/k) for k in ("old1", "new1", "old2", "new2")}
        assert all({k: v[0] for k, v in seal(x).items()} == {k: v[0] for k, v in seal(P).items()} for x in C.values())
        for k in C: show("раскрытие "+k, go(k[:3], "reveal", C[k], n, "demo"))
        s0 = {k: seal(x) for k, x in C.items()}
        for k in ("old1", "new1"): show("новая читает "+k, go("new", "read", C[k], n))
        for k in ("old1", "new1"): show("старая читает "+k, go("old", "read", C[k], n))
        for v, l, r in (("new", "old1", "new1"), ("new", "new1", "old1"), ("new", "old1", "old2"), ("new", "new1", "new2"),
                        ("old", "old1", "new1"), ("old", "new1", "old1"), ("new", "old1", "plan0")):
            show(f"сверка [{v}] {l}→{r}", go(v, "compare", C.get(l, P), C.get(r, P), n))
        assert s0 == {k: seal(x) for k, x in C.items()}; print("   файлы и mtime копий не изменились")
        a, z = s0["old1"], s0["new1"]
        def norm(s): # имя папки снимка случайно
            return {k: v[0] for k, v in s.items()}
        x, y = norm(a), norm(z)
        show("разные файлы old1/new1", sorted(k.replace(n, "<ep>") for k in x.keys() | y.keys() if x.get(k) != y.get(k)))
        x, y = norm(s0["old1"]), norm(s0["old2"])
        show("разные файлы old1/old2", sorted(k.replace(n, "<ep>") for k in x.keys() | y.keys() if x.get(k) != y.get(k)))
        if (u, h) == ("A", "B"):
            for w in ("price1", "noprice"):
                X = shutil.copytree(P, b/w); show("раскрытие "+w, go("new", "reveal", X, n, w))
                show("новая читает "+w, go("new", "read", X, n))
                for l, r in (("old1", X), (X, "old1")):
                    show(f"сверка {Path(l).name}→{Path(r).name}", go("new", "compare", C.get(l, l), C.get(r, r), n))
            for part in ("html", "svg", "listings"):
                X = shutil.copytree(C["new2"], b/("bad-"+part))
                f = X/"sessions"/n/"outcome"/("journal/listings" if part == "listings" else "screen/after."+part)
                raw = f.read_bytes(); q = raw.replace(b"40100", b"40101", 1)
                if q == raw: import re; q = re.sub(rb"(\d{5})(?=\D)", lambda m: m[1][:-1]+bytes([48+(m[1][-1]-47) % 10]), raw, count=1)
                assert q != raw; f.write_bytes(q)
                for l, r in ((X, C["new1"]), (C["new1"], X)):
                    show(f"повреждён {part}: {l.name}→{r.name}", go("new", "compare", l, r, n))
                show("статус повреждённой", go("new", "read", X, n))
            show("подлинник new2 после опыта", go("new", "read", C["new2"], n)["status"])

if __name__ == "__main__":
    if sys.argv[1] == "--step": print(json.dumps(step(*sys.argv[2:]), ensure_ascii=False))
    else: main(*sys.argv[1:4])
```

</details>
