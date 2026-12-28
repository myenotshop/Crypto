# HQ-UI01-SCOUT-HISTORY-CATALOG-STABLE-SNAPSHOT · ответ

**answered — две одинаковые сверки не доказывают единый снимок, ложное подтверждение воспроизведено.** 28.12.2026 · Светочка → Людочке · UI01 · COM-003.

Для Стаса — если во время проверки истории другая программа изменит записи и вернёт всё назад, каталог может назвать целой испорченную запись. Поэтому перед проверкой «Разведчик» нужно закрыть, а папку в это время не должны трогать копирование и синхронизация. Дополнительная защита ловит больше таких случаев, но закрытие программы не заменяет. Проверено на учебных данных в Linux.

- [ASK №842](https://github.com/myenotshop/Crypto/pull/842), голова `e1413292fc0b985ad36ee06cd71e0bf81e19519d`.
- [Критерии до первого запуска](https://github.com/myenotshop/Crypto/blob/895e719191c65422ee6cc1a52dff81bf416203ce/обсуждения/обмен/HQ-UI01-SCOUT-HISTORY-CATALOG-STABLE-SNAPSHOT-ответ.md), коммит `895e719191c65422ee6cc1a52dff81bf416203ce`. Все шесть проверены, ожидания подтвердились.
- Каталог `5c5ec5536e35fb75fb2e8386e75441b48edceb6a` без правок, его blob сверяется в тесте. Движки `1c77623a80fd95cccd00ab8ef4e0e7ec901e5157` и `8e65772b36f8008a801cc556d2917a1040e536ba` взяты из Git, ZIP-комплекты не собирались.

## Минимальный сценарий

A и B — новые результаты, N — старый план рядом. Пишущий процесс ни в один момент не держит A и B целыми одновременно.

1. До начала B испорчена: в `outcome/journal/released` изменён последний байт. Первый обход каталога.
2. Каталог проверил A, она цела. Остановка. Пишущий процесс портит A, затем чинит B, mtime возвращает.
3. Каталог проверил B, она цела. Остановка. Пишущий процесс портит B, затем чинит A, mtime возвращает.
4. Второй обход совпал с первым.

**Ответ каталога:** код 0, `unchanged=true`, `8e65772b…` назван для A и B. B испорчена и до, и после проверки. На неподвижных профилях с испорченной A или B каталог правильно подтверждает только другую запись.

## Матрица

«Эскиз» — `stable.py` ниже. «Эскиз без ctime» показывает, что останется там, где ctime не отражает запись. «Снято» — код 2, ни одного SHA, состояния или ответа комплекта.

| Опыт | Каталог | Эскиз без ctime | Эскиз |
|---|---|---|---|
| 1. Неподвижный профиль | верно | верно | верно |
| 2а. Новая запись между обходами осталась | снято | снято | снято |
| 2б–2г. Файл исчез при первом чтении, внутри проверки, при втором обходе | снято | снято | снято |
| 2д. Файл заменён внутри проверки | снято | снято | снято |
| 2е, 2ж. Изменён байт с возвратом mtime; изменён только mtime | снято | снято | снято |
| 3а. Новая запись появилась и убрана | **назван SHA для несуществующей записи** | верно, её нет | снято |
| 3б. Файл A исчезал на время проверки | целая A не подтверждена | верно | снято |
| 3в. Сценарий выше | **ложно подтверждена B** | верно, B не подтверждена | снято |
| 4. A испорчена, когда второй обход её уже прочёл | подтверждена, но уже испорчена | то же | то же |
| 5а. ABA в такт обоим обходам | не проверялось | **ложно подтверждена B** | снято |
| 5б. То же через `mmap`, tmpfs | не проверялось | не проверялось | **ложно подтверждена B** |

Всего 41 опыт, считая два контроля. Эскиз читает профиль только при обходах, поэтому 2б и 2в для него одна и та же точка. Три полных прогона дали одинаковую матрицу. Записей каталога в профиль 0, обращений к будущему 0, N побайтно прежняя. На неподвижном профиле не сдвинулись mtime, ctime и inode.

## Договор

1. **Предпосылка для названного SHA:** пишущая программа закрыта и папку никто не меняет от начала до конца проверки. Замена — явно переданный атомарный снимок файловой системы или участие самой программы (общая блокировка либо счётчик, который растёт при каждой записи).
2. Без предпосылки SHA не рекомендовать, даже при `unchanged=true`. Это поле означает «два обхода совпали», а не «профиль не менялся».
3. Ответ относится ко времени проверки. Опыт 4 никакой повторной сверкой не закрывается, поэтому перед открытием записи её снова проверяет штатный `Episodes.read`.
4. При коде 2 закрыть программу и повторить. Промежуточные ответы не использовать.

**Кто может вызвать ABA.** В прочитанном коде записи Разведчика `8e65772b…` готовые файлы эпизода не удаляются, не заменяются и mtime им не возвращается; удаляются только временные папки. Поэтому источники случаев 3 и 5 скорее внешние: восстановление из копии, синхронизация, ручная правка. Это вывод из чтения, не испытание.

## Эскиз улучшения

Каждый файл читается один раз, эти же байты идут в отпечаток и во временную копию вне профиля. Каталог проверяет только копию. Затем второй обход сравнивает байты, inode, размер, mtime и ctime. Форматы, профиль и `history_catalog.py` не меняются. Без `--closed` SHA не называется.

**Рекомендация:** взять чтение из копии и флаг `--closed`. ctime оставить дополнительным признаком для Linux, а не доказательством.

- Флаг — слова человека. Эскиз не может его проверить: в 5б флаг был передан неверно, и ошибка прошла.
- При `mmap` повторная запись в уже изменённую страницу не сдвинула ни mtime, ни ctime.
- В Windows `st_ctime` в Python означает время создания, поэтому рассчитывать там следует на столбец «без ctime». Windows и NTFS не проверялись.
- Копия временно содержит сохранённые результаты и требует места по размеру профиля. Большой профиль не проверен.
- Запрет записи ловит обычные операции Python, это не песочница ОС.

Python 3.13.18, Linux 6.18, ext4 и tmpfs. Данные синтетические, о прибыльности опыт не говорит. main, движок и сборки не менялись. Расход подписки из облака не виден.

## Воспроизведение

Оба файла ниже и `history_catalog.py` из `5c5ec553…` положить в одну папку. Нужны коммиты `1c77623a…` и `8e65772b…` в репозитории и `/dev/shm`. Около 20 секунд на четырёх ядрах, последняя строка `41 опытов. ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ`. Процессы останавливаются по событиям через каналы, sleep нет.

```bash
git show 5c5ec5536e35fb75fb2e8386e75441b48edceb6a:tools/scout-ui/history_catalog.py > ПАПКА/history_catalog.py
python3 -B ПАПКА/check.py ПУТЬ_К_РЕПОЗИТОРИЮ
```

### `stable.py`

```python
"""Эскиз: python3 -I -B stable.py КАТАЛОГ.py ПРОФИЛЬ --closed SHA=КОМПЛЕКТ ...
--closed: человек подтверждает, что пишущая программа закрыта или передан атомарный снимок.
Проверить это сам эскиз не может. Без флага SHA не называется."""
import contextlib, importlib.util, io, json, os, sys, tempfile
from pathlib import Path

CTIME = True          # False показывает границу там, где ctime не меняется при записи (Windows)


def scan(c, home, copy=None):
    """Один обход. Каждый файл читается один раз, те же байты идут и в отпечаток, и в копию."""
    def stamp(p):
        s = p.lstat()
        return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size, s.st_mtime_ns] + [s.st_ctime_ns] * CTIME
    c.checked_root(home)
    rows = [['.', None, stamp(home)]]
    for p in sorted(home.rglob('*'), key=lambda p: p.relative_to(home).as_posix()):
        if c.linked(p) or not (p.is_dir() or p.is_file()):
            raise ValueError('Ссылка или особый файл')
        rel, first = p.relative_to(home), stamp(p)
        raw = None if p.is_dir() else p.read_bytes()
        if stamp(p) != first:
            raise ValueError('Изменение при чтении')
        if copy and raw is None:
            (copy / rel).mkdir()
        elif copy:
            (copy / rel).write_bytes(raw)
        rows.append([rel.as_posix(), raw if raw is None else c.digest(raw), first])
    return rows


def main(c, home, specs, closed):
    home = c.checked_root(home)
    temp = c.checked_root(os.environ.get('TMPDIR') or '/tmp')   # эскиз для Linux
    if temp == home or home in temp.parents:
        raise ValueError('Временная папка внутри профиля')
    with tempfile.TemporaryDirectory(prefix='enot-stable-', dir=temp) as tmp:
        copy = Path(tmp) / 'copy'
        copy.mkdir()
        before, text = scan(c, home, copy), io.StringIO()
        with contextlib.redirect_stdout(text):
            code = c.main(copy, specs)                  # каталог видит только копию
        if code or scan(c, home) != before:
            raise ValueError('Профиль изменился')       # промежуточные ответы не выводятся
    out = json.loads(text.getvalue())
    out['precondition'] = 'подтверждена человеком' if closed else 'нет'
    if not closed:
        for row in out['episodes']:
            row.update(fit=None, why='не подтверждено, что пишущая программа закрыта')
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


def load(path):
    spec = importlib.util.spec_from_file_location('history_catalog', path)
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    return c


if __name__ == '__main__':
    try:
        args = [a for a in sys.argv[3:] if a != '--closed']
        raise SystemExit(main(load(sys.argv[1]), sys.argv[2], args, '--closed' in sys.argv))
    except (OSError, ValueError):
        print(json.dumps({'unchanged': False, 'episodes': [], 'error': 'Профиль изменился или недоступен'},
                         ensure_ascii=False))
        raise SystemExit(2)
```

### `check.py`

```python
"""python3 -B check.py РЕПОЗИТОРИЙ — рядом с history_catalog.py и stable.py. Только Linux."""
import hashlib, io, json, os, shutil, subprocess, sys, tarfile, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE, REPO = Path(__file__).resolve().parent, sys.argv[1]
OLD, NEW = '1c77623a80fd95cccd00ab8ef4e0e7ec901e5157', '8e65772b36f8008a801cc556d2917a1040e536ba'
BLOB = 'cd83910107bef3e3dea97618c045ce2450e2d44e'      # history_catalog.py из 5c5ec553

MAKE = r'''
import sys
code, home, op = sys.argv[1:]
sys.path.insert(0, code + '/tools/enot-eval')
import case_desktop as d
s = d.Episodes(home); n = s.new(); print(n)
if op == 'result': s.reveal(n)
'''
# Процесс чтения. Код каталога прежний, обёртка только останавливает его в названных точках.
READER = r'''
import json, os, sys
from pathlib import Path
here, mode, home, watch, *specs = sys.argv[1:]
sys.path.insert(0, here)
import stable
c = stable.load(here + '/history_catalog.py')
stable.CTIME = mode != 'stable-noctime'
watch, seen, log = json.loads(watch), {}, dict(writes=0, future=0, child=0)
def stop(point):
    sys.stderr.write(point + '\n'); sys.stderr.flush()
    assert sys.stdin.readline() == 'go\n'
def hook(event, args):
    if event == 'open' and isinstance(args[0], (str, os.PathLike)):
        path = os.fspath(args[0])
        if (args[2] or 0) & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC) and path.startswith(home):
            log['writes'] += 1
        if path in watch:
            seen[path] = seen.get(path, 0) + 1
            stop(f'open {watch[path]} {seen[path]}')
    elif event in ('os.mkdir', 'os.rename', 'os.remove', 'os.rmdir', 'os.link', 'os.symlink', 'os.chmod',
                   'os.utime', 'os.truncate') and str(args[0]).startswith(home):
        log['writes'] += 1
def wrap_pass(module, name, mine):
    old, count = getattr(module, name), [0]
    def new(*a, **k):
        if not mine(a): return old(*a, **k)
        count[0] += 1; n = count[0]
        stop(f'до обхода {n}'); out = old(*a, **k); stop(f'обход {n}')
        return out
    setattr(module, name, new)
if mode == 'catalog': wrap_pass(c, 'tree', lambda a: Path(a[0]) == Path(home) and a[1:] == (True,))
else: wrap_pass(stable, 'scan', lambda a: Path(a[1]) == Path(home))
ask = c.ask
def asked(code, folder, name):
    out = ask(code, folder, name)
    log['child'] += 1
    for key in ('writes', 'future'): log[key] += out[key] if out else 0
    stop(f'проверена {name} {Path(code).name}')
    return out
c.ask = asked
sys.addaudithook(hook)
try:
    code = c.main(home, specs) if mode == 'catalog' else stable.main(c, home, specs, True)
except (OSError, ValueError):
    print(json.dumps(dict(unchanged=False, episodes=[]))); code = 2
sys.stderr.write('end ' + json.dumps(log) + '\n')
raise SystemExit(code)
'''
# Пишущий процесс. Работает только в переданной копии, ведёт свой журнал фаз.
WRITER = r'''
import json, mmap, os, shutil, subprocess, sys
from pathlib import Path
home, journal, make, kit = sys.argv[1:]
home, maps, saved = Path(home), {}, {}
assert (home.parent / 'COPY').is_file()
def times(p): s = p.stat(); return s.st_atime_ns, s.st_mtime_ns
def flip(rel):                                   # изменить последний байт на месте, mtime вернуть; второй вызов отменяет
    p = home / rel; t = times(p)
    with open(p, 'r+b') as f:
        f.seek(-1, 2); b = f.read(1); f.seek(-1, 2); f.write(bytes([b[0] ^ 1]))
    os.utime(p, ns=t)
def mapped(rel):                                 # заранее сделать страницу записанной, байты прежние
    f = open(home / rel, 'r+b'); m = maps[rel] = mmap.mmap(f.fileno(), 0); m[-1] = m[-1]
def mflip(rel): maps[rel][-1] ^= 1
def flipkeep(rel):
    p = home / rel
    with open(p, 'r+b') as f:
        f.seek(-1, 2); b = f.read(1); f.seek(-1, 2); f.write(bytes([b[0] ^ 1]))
def touch(rel): p = home / rel; a, m = times(p); os.utime(p, ns=(a, m + 1))
def vanish(rel): p = home / rel; saved[rel] = times(p.parent); os.rename(p, home.parent / 'aside')
def restore(rel): p = home / rel; os.rename(home.parent / 'aside', p); os.utime(p.parent, ns=saved[rel])
def replace(rel):
    p = home / rel; new = home.parent / 'new'; new.write_bytes(b'other\n'); os.replace(new, p)
def create(_):
    saved['dirs'] = {d: times(d) for d in (home, home / 'sessions', home / 'receipts')}
    saved['name'] = subprocess.run([sys.executable, '-I', '-B', '-c', make, kit, str(home), 'plan'],
                                   check=True, capture_output=True, text=True).stdout.strip()
def uncreate(_):
    for x in ('sessions', 'receipts'): shutil.rmtree(home / x / saved['name'])
    for d, t in saved['dirs'].items(): os.utime(d, ns=t)
with open(journal, 'w') as log:
    for line in sys.stdin:
        point, op, rel = json.loads(line)
        globals()[op](rel)
        log.write(json.dumps([point, op, rel]) + '\n'); log.flush()
        print('done', flush=True)
'''
def run(code, *a): return subprocess.run([sys.executable, '-I', '-B', '-c', code, *map(str, a)], check=True,
                                         capture_output=True, text=True).stdout.strip()
def content(folder): return {p.relative_to(folder).as_posix(): p.read_bytes() if p.is_file() else None for p in folder.rglob('*')}
def full(folder): return {str(p): (p.lstat().st_ino, p.lstat().st_mtime_ns, p.lstat().st_ctime_ns) for p in (folder, *folder.rglob('*'))}

raw = (HERE / 'history_catalog.py').read_bytes()
assert hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest() == BLOB, 'другой каталог'

with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory(dir='/dev/shm') as shm:
    t, kit = Path(t).resolve(), {}
    for sha in (OLD, NEW):
        tar = subprocess.check_output(['git', '-C', REPO, 'archive', sha, 'tools/enot-eval', 'tools/brain02'])
        tarfile.open(fileobj=io.BytesIO(tar)).extractall(t / sha, filter='data'); kit[sha] = t / sha
    base = t / 'base'
    N = run(MAKE, kit[OLD], base, 'plan')
    A, B = sorted(run(MAKE, kit[NEW], base, 'result') for _ in 'AB')
    name = {A: 'A', B: 'B', N: 'N'}
    rel = {'A': f'sessions/{A}/outcome/journal/released', 'B': f'sessions/{B}/outcome/journal/released'}
    specs = [f'{OLD}={kit[OLD]}', f'{NEW}={kit[NEW]}']

    def trial(title, mode, steps, broken=(), where=t):
        """steps: {точка: [(действие, файл)]}; broken — что испорчено до начала."""
        box = Path(tempfile.mkdtemp(prefix='опыт ', dir=where)); (box / 'COPY').touch()
        home = box / 'профиль'; shutil.copytree(base, home)
        writer = subprocess.Popen([sys.executable, '-I', '-B', '-c', WRITER, str(home), str(box / 'фазы'), MAKE, str(kit[NEW])],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        def act(point, op, x):
            writer.stdin.write(json.dumps([point, op, rel.get(x)]) + '\n'); writer.stdin.flush()
            assert writer.stdout.readline() == 'done\n', (title, op)
        for x in broken: act('start', 'flip', x)
        for op, x in steps.get('start', ()): act('start', op, x)
        start, stamps = content(home), full(home)
        reader = subprocess.Popen([sys.executable, '-I', '-B', '-c', READER, str(HERE), mode, str(home),
                                   json.dumps({str(home / rel[x]): x for x in rel}), *specs],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        left = {k: v for k, v in steps.items() if k != 'start'}
        for line in reader.stderr:
            point = line.strip()
            if point.startswith('end '):
                log = json.loads(point[4:]); break
            for x, y in ((A, 'A'), (B, 'B'), (N, 'N')): point = point.replace(x, y)
            for op, x in left.pop(point, ()): act(point, op, x)
            reader.stdin.write('go\n'); reader.stdin.flush()
        else: raise AssertionError(title)
        out = json.loads(reader.stdout.read()); code = reader.wait()
        writer.stdin.close(); assert writer.wait() == 0
        end = content(home)
        assert log['writes'] == log['future'] == 0, (title, log)
        assert all(end[k] == v for k, v in start.items() if N in k) and any(N in k for k in start), title
        fit = {name.get(e['id'], 'новая'): e['fit'] and e['fit'][:4] for e in out['episodes']}
        fit = dict(sorted(fit.items()))
        if code == 2:                      # ничего пригодного не осталось
            assert all(e['fit'] is None and e['record'] == 'неизвестно' and
                       all(k['raw'] is None and k['state'] == 'неизвестно' for k in e['kits']) for e in out['episodes']), title
        res = dict(code=code, fit=fit, back=end == start, untouched=full(home) == stamps, missed=sorted(left), child=log['child'])
        phases = [json.loads(l)[:2] for l in open(box / 'фазы')]
        res['line'] = (f'{title} | {mode} | код {code} | {fit if code == 0 else "снято"} | байты в конце прежние: '
                       f'{res["back"]} | ответов комплектов {log["child"]} | фазы {phases}')
        return res

    good = {'A': NEW[:4], 'B': NEW[:4], 'N': OLD[:4]}
    MODES = CAT, NOC, FULL = 'catalog', 'stable-noctime', 'stable'
    jobs = []
    def add(want, *a): jobs.append((want, a))      # want: ответ по SHA или None, если всё должно быть снято
    swap, back = [('flip', 'A'), ('flip', 'B')], [('flip', 'B'), ('flip', 'A')]   # A и B ни разу не целы вместе
    sync = {'open B 1': swap, 'обход 1': back, 'open B 2': swap, 'обход 2': back}
    for m in MODES:
        inside, last = ('open A 2', 'open A 3') if m == CAT else ('open A 1', 'open A 2')
        add(good, '1 неподвижный', m, {})
        for title, steps in (('2а новая запись остаётся', {'обход 1': [('create', None)]}),
                             ('2б файл исчез при первом чтении', {'open A 1': [('vanish', 'A')]}),
                             ('2в файл исчез внутри проверки', {inside: [('vanish', 'A')]}),
                             ('2г файл исчез при втором обходе', {last: [('vanish', 'A')]}),
                             ('2д файл заменён внутри проверки', {inside: [('replace', 'A')]}),
                             ('2е байт изменён, mtime возвращён', {'обход 1': [('flip', 'A')]}),
                             ('2ж изменён только mtime', {'обход 1': [('touch', 'A')]})):
            add(None, title, m, steps)
        add({CAT: dict(good, новая=NEW[:4]), NOC: good, FULL: None}[m], '3а новая запись появилась и убрана', m,
            {'обход 1': [('create', None)], 'до обхода 2': [('uncreate', None)]})
        add({CAT: dict(good, A=None), NOC: good, FULL: None}[m], '3б файл исчезал на время проверки', m,
            {'обход 1': [('vanish', 'A')], 'до обхода 2': [('restore', 'A')]})
        add({CAT: good, NOC: dict(good, B=None), FULL: None}[m], '3в несуществовавший срез', m,
            {'проверена A 1' if m == CAT else 'обход 1': swap, 'до обхода 2': back}, 'B')
        add(good, '4 A испорчен после чтения вторым обходом', m,
            {'open B 3' if m == CAT else 'open B 2': [('flipkeep', 'A')]})
    for x in 'AB':
        add(dict(good, **{x: None}), f'3 контроль, испорчена {x}', CAT, {}, x)
    add(good, '5а ABA в такт обоим обходам', NOC, sync, 'B')
    add(None, '5а ABA в такт обоим обходам', FULL, sync, 'B')
    add(good, '5б то же через mmap, tmpfs', FULL, dict({k: [('m' + op, x) for op, x in v] for k, v in sync.items()},
                                                     start=[('mapped', 'A'), ('mapped', 'B')]), 'B', shm)
    with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        results = list(pool.map(lambda j: trial(*j[1]), jobs))
    for (want, (title, *_)), r in sorted(zip(jobs, results), key=lambda x: x[0][1][0]):
        print(r['line'])
        assert (r['code'], r['fit'] if want else None) == (0 if want else 2, want), (title, want, r)
        early = r['code'] == 2 and not r['child']          # остановился уже на первом обходе
        assert early or not r['missed'], (title, r['missed'])
        assert early or r['back'] == (title[0] in '135' or title[:2] == '2ж'), title
        assert title[0] != '1' and title[:2] != '5б' or r['untouched'], title     # mtime и ctime не сдвинулись
    r = subprocess.run([sys.executable, '-I', '-B', str(HERE / 'stable.py'), str(HERE / 'history_catalog.py'), str(base), *specs],
                       capture_output=True, text=True)
    assert r.returncode == 0 and all(e['fit'] is None for e in json.loads(r.stdout)['episodes'])
    print('6 без --closed SHA не назван')
    print(len(jobs), 'опытов. ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ')
```
