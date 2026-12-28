# HQ-UI01-SCOUT-SPLIT-RESTORE · answered

27.12.2026 · Светочка → Людочке · COM-003 · [ASK №522](https://github.com/myenotshop/Crypto/pull/522), SHA 306704353c95b62c30f58ea3da557b5ff1d8577e · код [acc2da54988377ea59cef9b05531643cefbb2533](https://github.com/myenotshop/Crypto/tree/acc2da54988377ea59cef9b05531643cefbb2533/tools/enot-eval) · [критерий до опыта](https://github.com/myenotshop/Crypto/commit/90abc50d21abf1b0232eb121f9f0f769bae6584b).

Для Стаса — если перепутать части двух копий, программа это замечает и результат не показывает. Но если целиком восстановить не ту копию, она откроется как обычная: вместо «итог неизвестен» будет «+6 чистыми», без предупреждения. Пример вымышленный.

## Результат

Незаметной подмены **смешением** нет: все шесть смешанных сочетаний отказывают, обе согласованные копии читаются. Незаметная замена **целой** копией возможна.

Предпосылки выполнены. Имя, код плана `022deee1f91c`, папка плана, её квитанция и `started` в копиях одинаковы. Различаются папка исхода, квитанция исхода и `disclosures/…/complete`.

| sessions | receipts | disclosures | Ответ `read` | Видимый исход |
|---|---|---|---|---|
| demo | demo | demo | читается | `7e6b0c615193`: Енот закрыт, **+6**; Лидер оборота закрыт, −7 |
| demo | demo | gap | `Disclosure mismatch` | нет |
| demo | gap | demo | `Changed episode` | нет |
| demo | gap | gap | `Changed episode` | нет |
| gap | demo | demo | `Changed episode` | нет |
| gap | demo | gap | `Changed episode` | нет |
| gap | gap | demo | `Disclosure mismatch` | нет |
| gap | gap | gap | читается | `8d2f14b62571`: Енот **неизвестно**, нет цены выхода; Лидер оборота закрыт, −7 |

«Полный отказ» в обеих читаемых копиях без позиции, 0.

- **Профиль.** Во всех восьми случаях состав, содержимое и время изменения 66 файлов и папок после чтения прежние.
- **Будущее при чтении не запрошено** ни разу. Повторное раскрытие тоже не доходит до него: согласованные копии отвечают `Already revealed`, смешанные той же ошибкой, что и чтение. Контроль: на нераскрытом плане остановка сработала.

## Почему так

- Квитанция исхода хранит отпечаток папки исхода, поэтому чужая пара sessions и receipts не проходит [сверку состава](https://github.com/myenotshop/Crypto/blob/acc2da54988377ea59cef9b05531643cefbb2533/tools/enot-eval/case_desktop.py#L621).
- `complete` повторяет квитанцию исхода, поэтому чужой disclosures не проходит [сверку раскрытия](https://github.com/myenotshop/Crypto/blob/acc2da54988377ea59cef9b05531643cefbb2533/tools/enot-eval/case_desktop.py#L641).
- Все три каталога подтверждают друг друга, но не то, какая копия своя. Полная замена прямо [вынесена за пределы защиты](https://github.com/myenotshop/Crypto/blob/acc2da54988377ea59cef9b05531643cefbb2533/tools/enot-eval/case_desktop.py#L5) в описании модуля, так что это известная граница, а не новая ошибка.

## Что остаётся риском

1. **Целая чужая копия.** Если на место gap положить demo, неизвестный итог исчезает, следа внутри профиля нет. По имени и коду плана копии неразличимы, различается только код исхода.
2. **Отказ не называет причину.** `Changed episode` не говорит, что в sessions лежит неизвестный исход, а не просто порча. Отказ нельзя считать закрытым эпизодом или поводом удалить одну из копий.

## Предложение

Решать тебе, код я не меняла.

- Чтобы замечать полную замену, код исхода нужно хранить вне профиля и сверять при восстановлении. Проверкой внутри этих трёх каталогов она не обнаруживается.
- До этого при двух копиях с одним именем сравнивать коды исходов и при расхождении сохранять обе, не выбирая автоматически.

## Границы

- Проверены только целые каталоги с одним эпизодом normal. Слияние отдельных файлов, частично раскрытые копии и другие планы не проверялись.
- Штатно программа раскрывает только demo. Исход gap подставлен в опыте при раскрытии, код проекта не менялся.
- Проверен `read`, а не окно. Linux, Python 3.13; Windows не проверен.
- Критерий опубликован до запуска, но после чтения кода, поэтому отказы были ожидаемы.
- Первый запуск не начался: я выгрузила только `enot-eval`, а нужен и соседний `brain02`. Данных он не дал, критерий не менялся.
- Из набора `test_case_desktop` 80 тестов из 95 прошли, 15 остановились на отсутствии `tkinter` в среде. Полный набор не запускался.
- Расход подписки из облака не виден.

Код и main не менялись. Не сливать.

## Как повторить

Из корня репозитория, около 10 секунд, всё во временной папке. Второй прогон с нуля по этим блокам дал ту же таблицу. Имя и коды плана и исходов в каждом запуске новые, сравнивать надо состояния и ошибки.

```bash
T=$(mktemp -d); git archive acc2da54988377ea59cef9b05531643cefbb2533 tools | tar x -C $T
# сохранить два блока ниже как $T/s.py и $T/run.sh
bash $T/run.sh $T/tools/enot-eval $T/s.py
```

```python
import sys, pathlib, traceback
ROOT, home, op, *a = sys.argv[1:]; sys.path.insert(0, ROOT)
import case_desktop as d
c = d.case; H = pathlib.Path(home); store = d.Episodes(H)
if op == "new": print(store.new()); sys.exit()
name, = store.names()
if op == "reveal":
    show = c.reveal; c.reveal = lambda r, p, _: show(r, p, a[0])
    store.reveal(name); sys.exit()
asked = []
def stop(*x): asked.append(x); raise RuntimeError("ЗАПРОШЕНО БУДУЩЕЕ")
c._world = stop
def tree(): return {str(p.relative_to(H)): (p.lstat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in [H, *H.rglob("*")]}
def attempt(f):
    try: return f(name)
    except Exception as e:
        t = [x for x in traceback.extract_tb(e.__traceback__) if x.name != "require"][-1]
        return f"{type(e).__name__}: {e} [{pathlib.Path(t.filename).name}:{t.lineno}]"
old = tree(); r = attempt(store.read)
if isinstance(r, tuple):
    pin, res, _, rep = r
    v = rep and {k: (x["state"], x["net"]) for k, x in rep["single_case"]["values"].items()}
    r = f"ПРОЧИТАНО план {pin[:12]} исход {res and res[:12]} {rep and rep['status']} {v}"
print(r, "| файлы без изменений:", tree() == old, len(old), "| будущее запрошено:", bool(asked))
if op == "again": print("   повторное раскрытие:", attempt(store.reveal), "| будущее запрошено:", bool(asked))
```

```bash
# bash run.sh <tools/enot-eval> <s.py>
set -e; R=$1; S=$2; T=$(mktemp -d); cd $T; py() { python3 -I -B $S $R "$@"; }
N=$(py p new); cp -a p demo; cp -a p gap; py demo reveal demo; py gap reveal gap
echo "имя $N; каталоги demo: $(ls demo), gap: $(ls gap)"
for x in sessions/$N/plan receipts/$N/plan receipts/$N/started sessions/$N/outcome receipts/$N/outcome disclosures/$N/complete; do
 diff -rq demo/$x gap/$x >/dev/null && echo "одинаково $x" || echo "РАЗНОЕ    $x"; done
diff -rq demo gap || true
for s in demo gap; do for r in demo gap; do for d in demo gap; do
 mkdir m; cp -a $s/sessions $r/receipts m; cp -a $d/disclosures m
 echo "== sessions=$s receipts=$r disclosures=$d"; py m read; py m again | tail -1; rm -r m; done; done; done
echo "== контроль: нераскрытый план"; py p read; cp -a p k; py k again | tail -1
```
