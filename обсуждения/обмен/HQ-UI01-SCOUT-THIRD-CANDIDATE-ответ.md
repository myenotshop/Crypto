# HQ-UI01-SCOUT-THIRD-CANDIDATE · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №534](https://github.com/myenotshop/Crypto/pull/534), SHA 2ccd4a67ba5ad369cde6313c73680ba505acae56 · код [165c96eefb2602241717f82088d0af18dce51643](https://github.com/myenotshop/Crypto/tree/165c96eefb2602241717f82088d0af18dce51643/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/5248650b358106872f82320113f0d299c7678a88)

Для Стаса — если третий инструмент проходит порог, отбор его принимает, но учебный пример не создаётся: он умеет показывать только A и B. Окно не объясняет причину, а в списке остаётся пустая запись. Прежний исправный пример не пострадал. Данные вымышленные.

## Результат

Порог 150, проходит оборот от 150 включительно. A = 230 и B = 287 во всех опытах.

| Оборот C | Решение `volume_scan.select` | Что дошло до экрана | После нового Episodes |
|---:|---|---|---|
| 98, штатный | A и B кандидаты, C отсеян | План. C · оборот 98 · «Отсев радара» | План читается, исход скрыт |
| 149 | то же | План. C · оборот 149 · «Отсев радара» | План читается, исход скрыт |
| **150** | **A, B и C кандидаты** | **Плана нет.** «Создание не подтверждено. Результат скрыт» | **«Неполная запись. Результат скрыт»** |
| **151** | **A, B и C кандидаты** | то же | то же |

**Три разных случая**

- **Штатный отсев** — 98 и 149. Причина «объём ниже порога» сохранена и видна.
- **Ограничение набора примера** — 150 и 151. Отбор сработал верно. Затем `case_screen.prepare` требует ровно [A, B] (строка 83) и останавливается с `Fixture selection changed`. Это граница примера, а не отказ отбора.
- **Неполная запись** — след этой остановки. Остаются только четыре пустые папки: `sessions/<ID>`, `plan`, `plan/journal` и `receipts/<ID>`. Файлов нет.

**Что теряется.** Проверка стоит раньше записи минуты, поэтому оборот C, решение отбора и причина остановки не сохраняются. После нового запуска этот случай неотличим от другой записи, прерванной на том же шаге. Сводка пишет «Не проверено · неполная запись · остаток возможен», хотя до решений и покупок дело не дошло.

**Прежний эпизод и будущее.** Содержимое и время изменения файлов прежнего эпизода совпали, квитанции те же, он открывается. Поставщик будущего не вызван ни разу. Кнопка раскрытия у неполной записи не включается.

## Предложение

Код я не меняла, решать тебе. Поддержка трёх кандидатов сейчас не нужна, полезнее честный отказ:

1. Отдельный вид отказа, как для котировки и срока: «Порог прошли три инструмента: A, B, C. Учебный пример рассчитан на A и B. План не создан, списания нет».
2. До остановки сохранить минуту и результат отбора, чтобы после перезапуска причину можно было проверить заново, а не поверить тексту.
3. Старые пустые записи оставить «неполными»: причину по ним уже не восстановить.

Если просто убрать строку 83, трёх кандидатов не получится. По чтению кода пара A и B закреплена также в котировках (96), заявках (119), расчёте затрат (468) и в надписях «2 кандидата» HTML и SVG. Это не запускалось, отказ я не обходила.

## Способ и границы

- Обороты получены подстановкой `case_screen.trade` только на время создания. Цена первой сделки C 75, 76 или 77 вместо 24, количество 1, число сделок 4. Контроль через последнюю сделку C дал те же решения и отказы. Порог, A, B и правила прежние.
- После создания каждый профиль читался в новом процессе без подстановок. Чтение ничего не изменило.
- Два полных прогона дали одинаковые строки. Порядок записей в списке менялся из-за случайных имён.
- **Окно проверено на модели Tk**, модуля tkinter в среде нет. Проверены тексты, но не вёрстка и вид в Windows.
- Критерий опубликован до запуска, но после чтения кода. Отказ на 150 и 151 я ожидала заранее.
- Тесты `test_case_screen`, `test_case_desktop`, `test_m1_turnover`: 97 из 114 прошли, 17 не выполнились только из-за отсутствия tkinter. Полный набор не запускался.
- Проверен один сюжет с целыми числами. О рынке и пользе порога 150 опыт ничего не говорит.
- Расход подписки из облака не виден. Код и main не менялись. Не сливать.

## Как повторить

Блок ниже сохранить как `s.py` вне репозитория.

```bash
T=$(mktemp -d); git archive 165c96eefb2602241717f82088d0af18dce51643 tools | tar x -C $T
python3 -I -B s.py $T/tools/enot-eval make
```

```python
import sys, pathlib, json, tempfile, traceback
from unittest.mock import Mock, patch
R, op = sys.argv[1:3]; sys.path.insert(0, R)
import case_desktop as d
c = d.case; calls = []
def stop(*x): calls.append(x); raise RuntimeError("БУДУЩЕЕ")
c._world = stop
def tree(*ps): return {str(p): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for q in ps for p in [q, *q.rglob("*")]}
def window(store, name, action):
    w = d.Window.__new__(d.Window)
    w.store, w.active, w.shown_pin, w.tk = store, None, None, Mock()
    w.body, w.canvas, w.show_button, w.label = Mock(), Mock(), Mock(), Mock()
    w.body.winfo_children.return_value = []
    v = [name]; w.picker = Mock(); w.picker.get.side_effect = lambda: v[0]
    w.picker.set.side_effect = lambda x: v.__setitem__(0, x)
    sys.modules.setdefault("tkinter", Mock()); sys.modules.setdefault("tkinter.font", sys.modules["tkinter"].font)
    g = sys.modules["tkinter"].font.Font.return_value; g.metrics.return_value = 18; g.measure.return_value = 35
    getattr(w, action)()
    return w, [x.args[1] for x in w.label.call_args_list]
if op == "read":   # новый процесс, без подстановок
    H = pathlib.Path(sys.argv[3]); s = d.Episodes(H); t = tree(H)
    for n in s.names():
        try: r = s.read(n); print("   read: план, отсев", r[2]["row"]["rejected"], "кандидаты", [x["symbol"] for x in r[2]["snapshot"]["candidates"]])
        except Exception as e: print("   read:", type(e).__name__, "|", e)
        w, L = window(s, n, "open")
        print("   сводка:", d._episode_status(s, n), "| кнопка раскрытия включена:", any(k.kwargs.get("state")=="normal" for k in w.show_button.configure.call_args_list))
        print("   окно:", [x for x in L if "C#" in x or "Отсев" in x or " = " in x] if w.active else L)
    print("   чтение ничего не изменило", tree(H)==t, "| вызовов будущего", len(calls)); sys.exit()
real, sel, fx = c.trade, c.volume_scan.select, []
import subprocess
for seq, base, prices in ((None, 0, (0,)), (1, 24, (75,76,77)), (4, 24, (75,76,77))):
    for price in prices:
        H = pathlib.Path(tempfile.mkdtemp())/"h"; s = d.Episodes(H)
        old = s.new(); part = (s.sessions/old, s.receipts/old); keep = tree(*part); r0 = s.read(old)[:2]
        got = []
        def tr(n, at, p, *a, **k): return real(n, at, price if k["symbol"]==c.C and n==seq else p, *a, **k)
        def rec(*a): got.append(sel(*a)); return got[-1]
        errs = []; new = s.new
        def traced():
            try: return new()
            except Exception as e: errs.append((type(e).__name__, str(e), traceback.extract_tb(e.__traceback__)[-2].name)); raise
        s.new = traced
        with patch.object(c, "trade", tr), patch.object(c.volume_scan, "select", rec):
            w, L = window(s, old, "new")
        first = got[0]
        print(f"\n## сделка {seq} цена {price or 'штатная'} | обороты", {k:v["value"] for k,v in first["measured"].items()}, "| select: кандидаты", first["candidates"], "отсев", first["rejected"], "неразрешено", first["unresolved"])
        print("   ошибка", errs, "| окно после создания:", L if errs else "план показан "+str(bool(w.active)))
        print("   список окна:", len(w.picker.configure.call_args.kwargs["values"]), "из", len(s.names()), "записей")
        n, = set(s.names()) - {old}
        F = [p.relative_to(H).as_posix().replace(n, "<ID>") + ("/" if p.is_dir() else "") for q in (s.sessions/n, s.receipts/n, s.disclosures/n) if q.exists() for p in [q, *sorted(q.rglob("*"))]]
        print("   новая запись:", F if len(F) < 9 else f"{len(F)} файлов и папок")
        print("   посторонние:", [p.name for p in H.iterdir() if p.name not in ("sessions","receipts")])
        print("   прежний цел", tree(*part)==keep, "квитанции те же", d.Episodes(H).read(old)[:2]==r0, "| вызовов будущего", len(calls))
        subprocess.run([sys.executable, "-I", "-B", __file__, R, "read", str(H)], check=True)
```
