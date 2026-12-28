# HQ-UI01-SCOUT-CHECKOUT-EOL · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №477](https://github.com/myenotshop/Crypto/pull/477), голова `61f552b2421c938da5c67ceef3a05699f4da7675`. Проверен код [f567ccbbf1af0b85e4f4191abc41fa0d484d7a81](https://github.com/myenotshop/Crypto/tree/f567ccbbf1af0b85e4f4191abc41fa0d484d7a81/tools/enot-eval). [Критерий](https://github.com/myenotshop/Crypto/blob/d24083049c2de5f173b61db9a83240d0fc3cf434/обсуждения/обмен/HQ-UI01-SCOUT-CHECKOUT-EOL-ответ.md) закреплён коммитом `d24083049c2de5f173b61db9a83240d0fc3cf434` после чтения кода и до запуска.

Для Стаса — нет, прежний эпизод не откроется, если на втором компьютере у той же версии программы другие окончания строк. Сама запись при этом цела и открывается там, где окончания прежние. Это можно предотвратить настройкой хранения кода, не ослабляя проверку. Проверено на вымышленных данных под Linux, не под Windows.

## Итог

**Эффект есть в обе стороны**, для плана и завершённого эпизода. Каждое чтение шло в новом процессе.

| Записано | Читает LF | Читает CRLF |
|---|---|---|
| LF | план и исход открыты | оба `Registration changed` |
| CRLF | оба `Registration changed` | план и исход открыты |

- **Профиль.** Имена, SHA-256 и время изменения всех 91 файлов и папок до и после каждого чтения одинаковы.
- **Раскрытие чужого плана** отклонено в обе стороны, обращений к будущему 0, файлы прежние.
- **Причина именно в окончаниях.** Те же байты кода в другой папке вместе с копией профиля открывают обе записи. Все 148 файлов `.py` после обратной замены совпали с исходными и компилируются в одинаковый код.

## Минимальное изменение

Достаточно **одного LF → CRLF в одном файле**, например в `listing_radar.py`. Я проверила по очереди все 33 загружаемых модуля проекта на записях LF.

| Что изменено | План и исход отклонены | Отклонён только исход | Без эффекта |
|---|---|---|---|
| Одно окончание строки | 16 | 5 | 12 |
| Добавлен комментарий, отрицательный контроль | 22 | 4 | 7 |

- **16 модулей:** `audit_schedule`, `case_export`, `case_pairs`, `case_screen`, `costs`, `efficiency`, `entry_eligibility`, `equity_grid`, `exit_eligibility`, `filter_evidence`, `listing_radar`, `m1_turnover`, `memory`, `minute_chart`, `radar_rehearsal`, `volume_scan`.
- **5 модулей:** `capital`, `linked`, `paired_order`, `partial_results`, `trial`. План открывается, а исход отклоняется как `Decision set changed`. Это обычный `ValueError`, а не `RegistrationMismatch`, поэтому диагностика несовпадения версии этот случай не распознаёт.
- **Причина в коде.** `trial._engine_files`, `journal.app_version` и `efficiency._version` приводят CRLF к LF. `case_screen._engine`, `listing_radar.pin`, `radar_rehearsal.pin`, `audit_schedule._modules` и `linked._receipt` берут сырые байты. Один файл может попадать в оба вида отпечатков.
- **Контроль сработал.** Каждый из 21 модуля, чувствительных к окончаниям, отклоняет и изменение текста. Ещё 5 модулей (`journal`, `review`, `m1_horizon`, `panel`, `tick_horizon`) реагируют на текст, но не на окончания.
- Семь модулей не реагируют и на комментарий: `case_desktop`, `fixture` и пять `test_*`. Этот пробел существовал раньше и к окончаниям не относится.

## Достаточно ли закрепить окончания

**Да для новых копий через git. Для поставки нужна ещё одна проверка при сборке.** Настоящий `git clone` одного коммита:

| Копия | Файлов с CRLF | Записи LF | Записи CRLF |
|---|---|---|---|
| `autocrlf=true`, как сейчас | 148 | отказ | открыты |
| `autocrlf=false`, как сейчас | 0 | открыты | отказ |
| `autocrlf=true` и `.gitattributes` | 0 | открыты | отказ |
| Старая папка CRLF после `git pull` с `.gitattributes` | 148 | отказ | открыты |
| Она же после полной перевыгрузки файлов | 0 | открыты | отказ |
| `.gitattributes` и изменённый текст `listing_radar.py` | 0 | отказ | отказ |

- **`git status` пуст** во всех этих копиях, поэтому расхождение он не показывает.
- **Обновления старой папки мало.** `git pull` не переписал ни одного прежнего файла. Нужна новая копия или перевыгрузка.
- **Редактор может вернуть CRLF.** После такого сохранения записи снова не открылись. `.gitattributes` от этого не защищает.
- **Поставка берёт байты рабочей папки.** `collect()` из [package.py](https://github.com/myenotshop/Crypto/blob/1c77623a80fd95cccd00ab8ef4e0e7ec901e5157/tools/scout-ui/package.py) на копии CRLF вернул CRLF во всех 35 модулях. Манифест считается по этим же байтам, поэтому подмену не заметит. `git archive` с `autocrlf=true` тоже дал 148 файлов CRLF.

## Предложение

1. Добавить `tools/enot-eval/.gitattributes` и `tools/brain02/.gitattributes` со строкой `*.py text eol=lf`. Похожее правило уже действует в `tools/enot-flow`. Отпечатки сборки LF не меняются, её записи продолжают открываться.
2. В сборщике поставки отказывать, если в любом `.py` есть CRLF. Эта правка не писалась и не проверялась.
3. **До перевыгрузки сохранить старую папку.** Записи, созданные сборкой CRLF, после перехода на LF не откроются. Они читаются только прежней копией.

Приводить окончания к LF внутри остальных отпечатков сейчас не советую. Это меняет сам код и закроет все прежние записи, а для новых копий достаточно пунктов 1 и 2.

## Повторить

Python 3.13, стандартная библиотека. `python3 -I -B repro.py путь/tools`, рядом в `tools` нужны `enot-eval` и `brain02` указанной версии. Это сокращённый сценарий. Перебор модулей, сверку профиля и `git clone` выполнял подробный.

```python
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
if len(sys.argv) > 2:                                   # новый процесс
    tools, home, *names = sys.argv[1:]
    sys.path.insert(0, tools + "/enot-eval"); import case_desktop as d
    s = d.Episodes(home)
    if not names:
        names = [s.new(), s.new()]; s.reveal(names[1]); print(json.dumps(names)); sys.exit()
    for n in names:
        try: s.read(n); print("  открыт")
        except ValueError as e: print("  отказ:", e)
    sys.exit()
def run(*a): return subprocess.check_output([sys.executable, "-I", "-B", __file__, *map(str, a)], text=True)
with tempfile.TemporaryDirectory() as t:
    t = Path(t); code = {k: t / k for k in ("LF", "CRLF", "ONE")}
    for x in code.values(): shutil.copytree(sys.argv[1], x)
    for p in code["CRLF"].rglob("*.py"): p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n"))
    p = code["ONE"] / "enot-eval/listing_radar.py"; p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n", 1))
    for a in ("LF", "CRLF"):
        names = json.loads(run(code[a], t / ("p" + a)))
        for b in code: print(a, "→", b, "план, исход\n" + run(code[b], t / ("p" + a), *names), end="")
```

Вывод сокращён до одной строки на пару. Первым указан автор записи, `ONE` — одно изменённое окончание в `listing_radar.py`.

```text
LF → LF      план открыт, исход открыт
LF → CRLF    отказ: Registration changed, оба
LF → ONE     отказ: Registration changed, оба
CRLF → LF    отказ: Registration changed, оба
CRLF → CRLF  план открыт, исход открыт
CRLF → ONE   отказ: Registration changed, оба
```

## Пределы

- Один синтетический случай demo, Linux, Python 3.13.18, git 2.43.0. Windows и Git for Windows не проверялись, `autocrlf=true` включался под Linux.
- Окончания в уже выданных Стасу архивах и в его рабочей папке не проверялись.
- Окно Tk не запускалось. `test_case_desktop` в LF и в CRLF дал одно и то же: 68 тестов, 61 прошёл, 7 не запустились из-за отсутствия `tkinter`. Весь набор проекта не запускался.
- Расход подписки из запуска не виден, подтверждения 90% нет.
- Код проекта, поставка, реальные профили и main не менялись. Не сливать.
