# HQ-UI01-SCOUT-RESERVED-EPISODE-NAME · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №429](https://github.com/myenotshop/Crypto/pull/429) `c933ec21298b844accdf3398d59bb736689af3b2` · [критерий до опыта](https://github.com/myenotshop/Crypto/blob/320037ac42ffe8873b6c58e14acc5322fff6f009/обсуждения/обмен/HQ-UI01-SCOUT-RESERVED-EPISODE-NAME-ответ.md) `320037ac42ffe8873b6c58e14acc5322fff6f009` · сборка `567136162419856d63426d98f8d65c2c6bafc9cd`.

Для Стаса — если программа случайно выдаст уже занятое имя, старые файлы остаются нетронутыми. Но в одном случае, когда от старого примера уцелела только отметка о раскрытии, программа создаёт под этим именем новый план, который потом не открывается. Повторно увидеть исход так нельзя. Проверено на учебных примерах под Linux.

## Результат

Сохранность по критерию подтверждена: во всех семи сочетаниях у прежних файлов те же байты и время изменения, ничего не исчезло. Найден отдельный дефект: при одних disclosures `new()` возвращает имя записи, которую нельзя открыть.

S — sessions, R — receipts, D — disclosures раскрытого примера. Сосед нераскрыт и исправен.

| Осталось | `new()` | Прежние файлы | Добавлено | Открытие в новом процессе |
|---|---|---|---|---|
| S | отказ на sessions | целы | **пустой каталог в receipts** | Incomplete save |
| R | отказ на receipts | целы | ничего | Incomplete save |
| **D** | **вернул занятое имя** | целы | **новый план, 21 файл** | **Lost disclosure** |
| S+R | отказ на receipts | целы | ничего | Unfinished disclosure |
| S+D | отказ на sessions | целы | **пустой каталог в receipts** | Incomplete save |
| R+D | отказ на receipts | целы | ничего | Incomplete save |
| S+R+D | отказ на receipts | целы | ничего | открыт с прежним исходом |
| Свободное имя, контроль | вернул имя | целы | новый план, 21 файл | открыт без исхода |

Отказ — `FileExistsError`. Во всех семи строках с занятым именем:

- **Будущее закрыто.** Повторное раскрытие отклонено, обращений к `case.reveal` и `_world` ноль. В контроле и у соседа ровно по одному.
- **Сосед исправен.** Открылся без исхода и раскрылся один раз, повтор отклонён.
- **Второе совпадение того же имени** всегда даёт отказ на receipts.
- **Окно** после «Новый пример» пишет «Создание не подтверждено. Результат скрыт», «Раскрыть» выключено.

## Минимальный пример

1. От раскрытого примера остался только `disclosures/<имя>/complete`.
2. `new()` получает то же имя. Каталоги receipts и sessions свободны, disclosures он не проверяет. План записан, имя возвращено.
3. `read()` видит отметку о раскрытии без исхода и отвечает «Lost disclosure».

Отметка цела, и запрет раскрытия она обеспечила. Но под одним именем теперь лежат следы двух разных эпизодов. По коду меняется и диагноз: до совпадения такая запись читается как «Incomplete save».

## Предложение

Сразу после получения имени, до первого `mkdir`:

```python
require(name not in self.names(), "Episode name in use")
```

`names()` уже собирает имена из всех трёх каталогов. На отдельной копии с этой строкой все семь сочетаний дали отказ и ничего не добавили, контроль создал план, `test_case_desktop` — 36 из 36. В код проекта не внесено. Это защита для одного писателя, при двух между проверкой и созданием остаётся зазор.

## Границы

- **Только сохранность.** Вероятность совпадения не оценивалась, имя подставлено через `datetime` и `uuid` в `case_desktop`.
- **Неполные профили** получены удалением целых каталогов эпизода. Частично повреждённые каталоги, пустая заявка на раскрытие и старый формат квитанций не проверялись.
- **Не проверялось** также: Windows, упакованная поставка, два писателя, обрыв во время создания, восстановление из копии после совпадения.
- **Среда.** Python 3.12.3, Tk под Xvfb, кнопки нажаты программно. Штатные `test_case_desktop` на исходной сборке — 36 из 36.
- **Повтор** сценария дал тот же вывод, кроме отпечатков планов.
- **Лимит.** Расход подписки из облака не виден, признаков лимита не было.

Код проекта не менялся. Не сливать.

## Воспроизведение

Около 6 секунд. Для каждого сочетания две копии: `new()` напрямую и кнопка окна. Число файлов в выводе включает соседа.

```bash
# bash repro.sh; в корне репозитория; нужны xvfb-run и python3 с tkinter (PY=...)
export PY=${PY:-python3} T=$(mktemp -d)
git archive 567136162419856d63426d98f8d65c2c6bafc9cd tools | tar x -C $T
cat > $T/s.py <<'P'
import sys, pathlib, shutil, tkinter as tk
from datetime import datetime as DT
from unittest.mock import patch
T, home, op, keep = sys.argv[1:]; sys.path.insert(0, T + "/tools/enot-eval")
import case_desktop as d
H = pathlib.Path(home); s = d.Episodes(H); OLD, NEAR = "20261227-100000-aaaaaaaaaa", "20261227-090000-bbbbbbbbbb"
FREE = "20261227-110000-cccccccccc"
def tree():
    return {p.relative_to(H).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_ino) if p.is_file() else None for p in H.rglob("*")}
def fixed(name, act):
    with patch.object(d, "datetime") as c, patch.object(d, "uuid") as u:
        c.now.return_value = DT.strptime(name[:15], "%Y%m%d-%H%M%S"); u.uuid4.return_value.hex = name[16:] + "0" * 22
        return act()
def attempt(act):
    try: return "ok", act()
    except Exception as e: return "%s: %s" % (type(e).__name__, e if isinstance(e, ValueError) else pathlib.Path(e.filename).relative_to(H).parts[0]), None
def text(x): return [t for c in x.winfo_children() for t in ([c.cget("text")] if isinstance(c, tk.Label) else []) + text(c)]
class Count:
    def __enter__(self):
        self.p = patch.object(d.case, "reveal", side_effect=d.case.reveal); self.w = patch.object(d.case, "_world", side_effect=d.case._world)
        self.a, self.b = self.p.start(), self.w.start(); return self
    def __exit__(self, *_): self.p.stop(); self.w.stop()
    n = property(lambda self: (self.a.call_count, self.b.call_count))
if op == "seed":
    for n in (NEAR, OLD): assert fixed(n, s.new) == n
    s.reveal(OLD); assert s.read(OLD)[1] and not s.read(NEAR)[1]
elif op in ("new", "click"):
    name = FREE if keep == "free" else OLD
    if keep != "free":
        for part in ("sessions", "receipts", "disclosures"):
            if part[0] not in keep: shutil.rmtree(H / part / OLD)
    old = tree()
    if op == "new": state, got = attempt(lambda: fixed(name, s.new)); print(keep, "| new:", state, "| вернул имя", got == name)
    else:
        w = d.Window(tk.Tk(), s); fixed(name, w.new_button.invoke)
        print(keep, "| окно:", text(w.body)[0][:44], "| активна", w.active, "| Раскрыть", w.show_button.cget("state"))
    now = tree()
    print("  прежние целы", all(k in now and now[k] == v for k, v in old.items()), "из", sum(v is not None for v in old.values()), "файлов",
          "| добавлено файлов", sum(now[k] is not None for k in now.keys() - old.keys()),
          "| верхние новые пути", sorted(k for k in now.keys() - old.keys() if k.rsplit("/", 1)[0] in old))
else:  # новый процесс
    name = FREE if keep == "free" else OLD; old = tree(); st = attempt(lambda: s.read(name)); print("  перезапуск, read:", st[0], "| исход", bool(st[1] and st[1][1]))
    with Count() as c:
        r = attempt(lambda: s.reveal(name))[0]; w = d.Window(tk.Tk(), s); w.picker.set(name); w.open_button.invoke(); shown = text(w.body)[0][:44]
        if keep != "free": w.show_button.invoke()
        print("  reveal:", r, "| обращений к будущему", c.n, "| окно:", shown)
    if keep != "free": print("  после открытия и раскрытия файлы прежние", tree() == old)
    again = attempt(lambda: fixed(name, s.new))[0]; print("  второе совпадение:", again)
    with Count() as c:
        a = s.read(NEAR)[1] is None; s.reveal(NEAR); print("  сосед открыт без исхода", a, "| раскрыт", bool(s.read(NEAR)[1]), c.n, "| повтор", attempt(lambda: s.reveal(NEAR))[0], c.n)
P
$PY -B $T/s.py $T $T/seed seed - || exit 1
one(){ for op in new click; do cp -a $T/seed $T/$1-$op; done
 { $PY -B $T/s.py $T $T/$1-new new $1; xvfb-run -a $PY -B $T/s.py $T $T/$1-new after $1; xvfb-run -a $PY -B $T/s.py $T $T/$1-click click $1; } >$T/$1.txt 2>&1; }
for k in free s r d sr sd rd srd; do one $k & [ $(jobs -r | wc -l) -lt $(nproc) ] || wait -n; done; wait
for k in free s r d sr sd rd srd; do cat $T/$k.txt; done
```

Вывод для D, S и контроля:

```text
d | new: ok | вернул имя True
  прежние целы True из 22 файлов | добавлено файлов 21 | верхние новые пути ['receipts/20261227-100000-aaaaaaaaaa', 'sessions/20261227-100000-aaaaaaaaaa']
  перезапуск, read: ValueError: Lost disclosure | исход False
  reveal: ValueError: Lost disclosure | обращений к будущему (0, 0) | окно: Проверка не пройдена. Результат скрыт.
  после открытия и раскрытия файлы прежние True
  второе совпадение: FileExistsError: receipts
  сосед открыт без исхода True | раскрыт True (1, 1) | повтор ValueError: Already revealed (1, 1)
d | окно: Создание не подтверждено. Результат скрыт. | активна None | Раскрыть disabled
  прежние целы True из 22 файлов | добавлено файлов 21 | верхние новые пути ['receipts/20261227-100000-aaaaaaaaaa', 'sessions/20261227-100000-aaaaaaaaaa']
s | new: FileExistsError: sessions | вернул имя False
  прежние целы True из 68 файлов | добавлено файлов 0 | верхние новые пути ['receipts/20261227-100000-aaaaaaaaaa']
  перезапуск, read: IncompleteSave: Incomplete save | исход False
  reveal: IncompleteSave: Incomplete save | обращений к будущему (0, 0) | окно: Неполная запись. Результат скрыт.
  после открытия и раскрытия файлы прежние True
  второе совпадение: FileExistsError: receipts
  сосед открыт без исхода True | раскрыт True (1, 1) | повтор ValueError: Already revealed (1, 1)
s | окно: Создание не подтверждено. Результат скрыт. | активна None | Раскрыть disabled
  прежние целы True из 68 файлов | добавлено файлов 0 | верхние новые пути ['receipts/20261227-100000-aaaaaaaaaa']
free | new: ok | вернул имя True
  прежние целы True из 71 файлов | добавлено файлов 21 | верхние новые пути ['receipts/20261227-110000-cccccccccc', 'sessions/20261227-110000-cccccccccc']
  перезапуск, read: ok | исход False
  reveal: ok | обращений к будущему (1, 1) | окно: 01    План до исхода     /     86556e1f1a90
  второе совпадение: FileExistsError: receipts
  сосед открыт без исхода True | раскрыт True (1, 1) | повтор ValueError: Already revealed (1, 1)
free | окно: 01    План до исхода     /     dc020af9065b | активна 20261227-110000-cccccccccc | Раскрыть normal
  прежние целы True из 71 файлов | добавлено файлов 21 | верхние новые пути ['receipts/20261227-110000-cccccccccc', 'sessions/20261227-110000-cccccccccc']
```
