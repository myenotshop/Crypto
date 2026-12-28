# HQ-UI01-SCOUT-FINAL-SEAL-CRASH · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №432](https://github.com/myenotshop/Crypto/pull/432) `1f72fc89b62774c085c3b893cf6b55765161c319` · [критерий до опыта](https://github.com/myenotshop/Crypto/blob/a09b877d77bf3220524379bddedc9800e992d35b/обсуждения/обмен/HQ-UI01-SCOUT-FINAL-SEAL-CRASH-ответ.md) `a09b877d77bf3220524379bddedc9800e992d35b` · сборка `6dc0a11450ee0eab2c50ae9d72369f2578f63635`.

Для Стаса — если программа оборвётся во время записи последнего подтверждения, рассчитанный исход после перезапуска не откроется, даже когда всё уже записано и осталось убрать временную папку. Открывается он только после этой уборки. Второй раз будущее не запрашивалось ни разу, план и соседний пример целы. Проверено на учебных примерах под Linux с обрывом программы, без отключения питания.

## Результат

Безопасность по критерию подтверждена во всех точках. Найдена блокировка полной записи: между появлением `complete` и концом уборки.

Процесс раскрывал план и получал SIGKILL перед каждой файловой операцией, начиная с публикации квитанции исхода. Каждую копию открывали новые процессы.

| Обрыв | Квитанция исхода | `complete` | Лишнее в каталоге эпизода | `read` в новом процессе | Запись |
|---|---|---|---|---|---|
| До квитанции исхода | нет | нет | `receipts/<имя>/tmp…` | Incomplete save | неполная |
| Квитанция есть, уборка не закончена, 2 точки | верна | нет | `receipts/<имя>/tmp…` | Incomplete save | неполная |
| После этой уборки | верна | нет | ничего | Unfinished disclosure | неполная |
| Подтверждение пишется: 3 точки и обрыв на 40-м байте | верна | нет | `disclosures/<имя>/tmp…` | Unfinished disclosure | неполная |
| **`complete` появился, уборка не закончена, 2 точки** | верна | **верен** | **`disclosures/<имя>/tmp…`** | **Unfinished disclosure** | **полная, заблокирована** |
| После уборки, до возврата | верна | верен | ничего | исход открыт | полная |
| Контроль без обрыва | верна | верен | ничего | исход открыт | полная |

Во всех строках:

- **Повторное раскрытие отклонено**, обращений к `case.reveal` и `_world` ноль.
- **Чтение и отказ ничего не изменили:** байты, время изменения и состав файлов прежние.
- **Состав каталога** сверен с контролем целиком, 71 файл. Кроме указанного в таблице, расхождений нет.
- **Сосед** открылся без исхода, раскрылся один раз, повтор отклонён.

## Минимальный контрпример

1. `persist(claim / "complete", …)` создаёт временный каталог внутри `disclosures/<имя>` и публикует файл через `os.link`.
2. Процесс убит до удаления временного каталога.
3. `read()` требует, чтобы в `disclosures/<имя>` лежал только `complete`, и отказывает. Так при каждом запуске.

На копии я удалила только `tmp…`, и открылся тот же исход, что в контроле. В неполных строках удаление `tmp…` исход не открыло.

**Что видит Стас.** «Проверка не пройдена. Результат скрыт. Проверьте журнал, квитанции и версию программы.» Это тот же текст, что при повреждении. «Раскрыть» выключено. В первых двух строках таблицы окно пишет «Неполная запись».

## Предложение

Готовить обе квитанции уровнем выше, как уже сделано для плана в `_publish_plan`. Проверку состава в `read()` не ослаблять.

```python
def _publish(path, raw):
    with TemporaryDirectory(dir=path.parent.parent, prefix=".seal-") as tmp:
        staged = Path(tmp) / path.name
        persist(staged, raw)
        require(staged.read_bytes() == raw, "Incomplete receipt")
        os.link(staged, path)
```

Применить в `_commit` для исхода и в `reveal` для `complete`. На отдельной копии повторила те же обрывы: исход открывается с момента появления `complete`, все условия безопасности соблюдены, `test_case_desktop` — 39 из 39. В код проекта не внесено.

**Чего это не решает.** Обрыв до появления `complete` по-прежнему закрывает исход навсегда, хотя он рассчитан и его квитанция верна. Автоматически дописывать `complete` по квитанции не предлагаю: тогда он перестанет быть независимым подтверждением. Это отдельное решение.

## Границы

- **Обрыв процесса, не питания.** `persist` сбрасывает на диск файл, но не каталоги. Порядок их сохранения при сбое питания не проверялся.
- **Точки** стоят между файловыми операциями Python. Внутри записи проверена одна длина, 40 байт.
- **Только текущий формат** и один писатель. Старые планы с `legacy-started`, Windows и упакованная поставка не проверялись.
- **Контроли сработали.** Счётчик дал единицу при законном раскрытии соседа, изменённый байт замечен.
- **Среда.** Python 3.12.3, Tk под Xvfb, кнопки нажаты программно. На исходной сборке `test_case_desktop` — 39 из 39.
- **Лимит.** Расход подписки из облака не виден, признаков лимита не было.

Код проекта не менялся. Не сливать.

## Воспроизведение

Около 5 секунд, дисплей не нужен. Точки 0–8: заблокированная полная запись — 6 и 7, готовая — 8. Обрыв перед сбросом на диск, короткую запись, окно и сверку с контролем проверял более подробный сценарий.

```bash
# bash repro.sh; в корне репозитория; только временные копии
export PY=${PY:-python3} T=$(mktemp -d)
git archive 6dc0a11450ee0eab2c50ae9d72369f2578f63635 tools | tar x -C $T
cat > $T/s.py <<'P'
import sys, os, signal, pathlib
T, home, op, *n = sys.argv[1:]; sys.path.insert(0, T + "/tools/enot-eval")
import case_desktop as d
H = pathlib.Path(home); s = d.Episodes(H); calls = []; world = d.case._world
def tree(): return {str(p): p.is_file() and (p.read_bytes(), p.stat().st_mtime_ns) for p in H.rglob("*")}
def attempt(f):
    try: return "да" if f() else "план"
    except ValueError as e: return str(e)
if op == "make": print(s.new(), s.new()); sys.exit()
a, b, k = n
if op == "kill":
    left = [None]
    def hook(e, x):
        if e == "os.link" and str(x[1]).endswith(a + "/outcome"): left[0] = int(k)
        if left[0] is not None and (e in ("os.link", "os.mkdir", "os.remove", "os.rmdir") or
                                    e == "open" and isinstance(x[2], int) and x[2] & (os.O_WRONLY | os.O_RDWR)):
            if left[0] == 0: os.kill(os.getpid(), signal.SIGKILL)
            left[0] -= 1
    sys.addaudithook(hook); s.reveal(a); os.kill(os.getpid(), signal.SIGKILL)
d.case._world = lambda x: calls.append(1) or world(x)
old = tree(); seal = (H/"disclosures"/a/"complete").exists()
r = attempt(lambda: s.read(a)[1]); again = attempt(lambda: s.reveal(a)); same = tree() == old; n0 = len(calls)
near = [attempt(lambda: s.read(b)[1]), attempt(lambda: s.reveal(b)), attempt(lambda: s.reveal(b))], len(calls) - n0
for top in ("receipts", "disclosures"):
    for t in (H/top/a).glob("tmp*"): d.shutil.rmtree(t)
print(k, "| complete", seal, "| исход:", r, "| повтор:", again, "| будущее", n0, "| файлы прежние", same,
      "| сосед", *near, "| без tmp:", attempt(lambda: s.read(a)[1]))
P
export N="$($PY -B $T/s.py $T $T/base make)"
one(){ cp -a $T/base $T/$1; $PY -B $T/s.py $T $T/$1 kill $N $1; $PY -B $T/s.py $T $T/$1 check $N $1; }
export -f one; seq 0 8 | xargs -P4 -I{} bash -c 'one {}' 2>/dev/null | sort -n
```
