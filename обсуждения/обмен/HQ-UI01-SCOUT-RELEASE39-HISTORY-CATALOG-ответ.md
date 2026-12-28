# HQ-UI01-SCOUT-RELEASE39-HISTORY-CATALOG · ответ

**answered — прототип каталога работает на синтетических копиях.** 28.12.2026 · Светочка → Людочке · UI01 · COM-003.

Для Стаса — небольшая программа просматривает общую папку записей и для каждой говорит, какой версией «Разведчика» её открыть, старой или новой. Она ничего не раскрывает и не меняет. Испорченные и оборванные записи она называет именно так и версию для них не советует. Проверено на учебных данных в Linux, на твоём компьютере не запускалось.

- [ASK №834](https://github.com/myenotshop/Crypto/pull/834), голова `468f78730249e167eb52ef1d0f21c685882c47e9`.
- [Критерии до первого запуска](https://github.com/myenotshop/Crypto/blob/b30058e524d0d930f2eb11d533ce29b94fd99de8/обсуждения/обмен/HQ-UI01-SCOUT-RELEASE39-HISTORY-CATALOG-ответ.md), коммит `b30058e524d0d930f2eb11d533ce29b94fd99de8`. Все восемь выполнены.
- Старый комплект `1c77623a80fd95cccd00ab8ef4e0e7ec901e5157`, текущий `8e65772b36f8008a801cc556d2917a1040e536ba`. Оба собраны штатными `build.py` и `package.py`, распакованы в пути с кириллицей и пробелом.

## Матрица

Один смешанный профиль, 10 записей, 20 отдельных процессов `-I -B`. Обращений к будущему 0, попыток записи 0. Имена, SHA-256 и время изменения до и после одинаковы.

| Запись | Старый комплект | Текущий комплект | Подходит |
|---|---|---|---|
| Старый план | совместимый план | неподходящая регистрация | `1c77623a…` |
| Старый результат | проверенный результат | неподходящая регистрация | `1c77623a…` |
| Новый план | неподходящая регистрация | совместимый план | `8e65772b…` |
| Новый результат | неподходящая регистрация | проверенный результат | `8e65772b…` |
| В `outcome/journal/released` дописан байт, старая и новая записи | повреждённая | повреждённая | нет |
| Обрыв при запросе будущего, старая и новая | неполная | неполная | нет |
| Обрыв сразу после папки требования, старая и новая | неполная | неполная | нет |

**Текста ошибки старого комплекта недостаточно.** На целый новый результат он отвечает `Incomplete save`, потому что не знает квитанцию `started`. Каталог, который верит этому тексту, назвал бы целую запись оборванной. Поэтому состав и квитанции каталог проверяет сам, а регистрацию сравнивает отдельно.

## Контроли

| Условие | Результат |
|---|---|
| Комплектов нет, SHA неизвестен, пути перепутаны | ни одна запись не подтверждена, код комплектов не запускался |
| Изменён один модуль (`costs.py`) | комплект не опознан, код не выполнен |
| В комплект подложен `uuid.py` | не выполнен, обе новые записи читаются |
| `8e65772b…` и `4aee7535…` вместе | подходят оба, единственный SHA не назван |
| Искусственный вызов будущего | пойман во всех 20 процессах, совместимость не подтверждена |
| Искусственная запись в профиль | поймана во всех 20 процессах, файл не создан |

## Как это устроено

1. Пользователь передаёт `SHA=путь`. Каталог сверяет 35 файлов Python с отпечатком этого SHA, записанным в самом каталоге по файлам Git. Манифест комплекта доверия не даёт.
2. Проверенные байты кладутся во временную папку, запуск идёт только оттуда. Записи профиля не копируются.
3. Комплект подходит, если запись цела, регистрация совпала и штатный `Episodes.read` прошёл полностью. Проверка квитанций не ослаблена.
4. SHA называется только при единственном подтверждении. Если профиль изменился во время обхода, все выводы снимаются, код завершения 2.

## Ограничения

- **SHA относится к переданному комплекту.** Он не доказывает, что запись создал именно этот коммит. У `4aee7535…` и `8e65772b…` эти 35 файлов одинаковы. Если передать только один из них, каталог назовёт его, хотя подходит и второй.
- Особые отказы (например, `quote-refused`, `tape-conflict`) и ранние квитанции из трёх полей получают «неизвестно». Так написано в коде, на таких записях каталог не запускался.
- Повреждение без подходящей квитанции не позволяет назвать причину. «Неполная» означает только нехватку частей.
- Запрет записи ловит обычные операции Python. Это не изолированная среда, поэтому допускается только код из списка.
- Для хеша каталог читает байты всех файлов, включая уже сохранённые исходы, но их содержание не выводит.
- Новую версию нужно вручную добавить в `TRUSTED`. Состав из 35 файлов общий для обеих проверенных сборок.
- Не проверялись Windows, NTFS, окно Tk, одновременная запись другим процессом, большой профиль. Python 3.13.18, Linux.
- Данные синтетические, о прибыльности опыт не говорит. Код проекта, сборки и main не менялись. Расход подписки из облака не виден.

## Воспроизведение

Сохранить оба файла в одну пустую папку. `python3 -B check.py ПУТЬ_К_РЕПОЗИТОРИЮ`, около 30 секунд. В репозитории должны быть все три коммита. Последняя строка `ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ`. Каталог отдельно запускается так, без комплектов тоже можно:

```bash
python3 -I -B catalog.py ПРОФИЛЬ 1c77623a80fd95cccd00ab8ef4e0e7ec901e5157=СТАРЫЙ 8e65772b36f8008a801cc556d2917a1040e536ba=ТЕКУЩИЙ
```

### `catalog.py`

```python
"""Read-only каталог: python3 -I -B catalog.py ПРОФИЛЬ [SHA=ПУТЬ_К_КОМПЛЕКТУ ...]"""
import json, os, re, subprocess, sys, tempfile
from hashlib import sha256
from pathlib import Path

NAMES = {'brain02': 'fixture focus_session journal link_m1 review', 'enot-eval': '''audit_schedule
capital case_desktop case_export case_pairs case_screen costs efficiency entry_eligibility equity_grid
exit_eligibility filter_evidence linked listing_radar m1_horizon m1_turnover memory minute_chart
paired_order panel partial_results radar_rehearsal test_intent test_listing_radar test_m1_turnover
test_trial test_verified_radar tick_horizon trial volume_scan'''}
FILES = sorted(f'tools/{d}/{n}.py' for d, names in NAMES.items() for n in names.split())
# SHA коммита -> общий отпечаток 35 файлов из Git. Список в самом каталоге, не в комплекте.
TRUSTED = {
    '1c77623a80fd95cccd00ab8ef4e0e7ec901e5157': 'e2ff8e14fc408a32a22affeea558ac4d318190dd60f4a918855f0d53d22947f0',
    '4aee75359d90ca00f182d3037f091897ee05bd15': '10d66c27f6b41da0104080e991deaf45bbf5e135fa17b8134b1c2dfc74e4df39',
    '8e65772b36f8008a801cc556d2917a1040e536ba': '10d66c27f6b41da0104080e991deaf45bbf5e135fa17b8134b1c2dfc74e4df39'}
EPISODE = re.compile(r'[0-9]{8}-[0-9]{6}-[a-f0-9]{10}')

CHILD = r'''
import json, os, sys
code, home, name = sys.argv[1:]
out = dict(registration=None, read=None, reason=None, future=0, writes=0)
class Blocked(BaseException): pass
BAD = ('os.mkdir os.rename os.remove os.rmdir os.link os.symlink os.chmod os.chown os.truncate os.utime '
       'os.system os.exec os.fork os.posix_spawn subprocess.Popen shutil. tempfile. socket.').split()
def guard(event, args):
    write = event == 'open' and not isinstance(args[0], int) and (
        any(c in (args[1] or '') for c in 'wax+') or
        (args[2] or 0) & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
    if write or event.startswith(tuple(BAD)):
        out['writes'] += 1
        raise Blocked(event)
sys.path.insert(0, code + '/tools/enot-eval')
import case_desktop as app
sys.addaudithook(guard)
def future(*a, **k):
    out['future'] += 1
    raise Blocked('future')
app.case._world = app.case.reveal = app.case.lr.release_next = app.Episodes.reveal = future
try:
    store = app.Episodes(home)
    folder, anchors = store.paths(name)
    try:
        pin = json.loads((anchors / 'plan').read_bytes())[0]
        raw = (folder / 'plan/journal/frozen').read_bytes()
        if app.digest(raw) == pin:
            row = json.loads(raw)
            out['registration'] = row[0] == app.case.lr.pin(app.case.PLAN) and row[-1] == app.case._engine()
    except (OSError, ValueError, LookupError, TypeError):
        pass
    #PROBE
    out['read'] = 'result' if store.read(name)[1] else 'plan'
except (Exception, Blocked) as error:
    out['reason'] = f'{type(error).__name__}: {error}'
print(json.dumps(out))
'''


def digest(raw): return sha256(raw).hexdigest()
def canon(x): return (json.dumps(x, ensure_ascii=False, sort_keys=True, allow_nan=False,
                                 separators=(',', ':')) + '\n').encode()
def linked(p): return p.is_symlink() or getattr(p, 'is_junction', lambda: False)()


def tree(folder, times=False):
    rows = []
    for p in sorted(folder.rglob('*'), key=lambda p: p.relative_to(folder).as_posix()):
        if linked(p) or not (p.is_dir() or p.is_file()):
            raise ValueError('Ссылка или особый файл')
        rows.append([p.relative_to(folder).as_posix(), None if p.is_dir() else digest(p.read_bytes())]
                    + ([p.stat().st_mtime_ns] if times else []))
    return digest(canon(rows))


def load_kit(spec):
    """Вернуть проверенные байты. Из папки комплекта ничего не запускается."""
    sha, _, path = spec.partition('=')
    if sha not in TRUSTED or not path:
        return sha, None
    try:
        data = {f: (Path(path) / f).read_bytes() for f in FILES}
    except OSError:
        return sha, None
    whole = digest(canon([[f, digest(data[f])] for f in FILES]))
    return sha, data if whole == TRUSTED[sha] else None


def integrity(home, name):
    """Квитанции и состав записи без кода комплектов: (состояние, причина)."""
    s, r, d = (home / x / name for x in ('sessions', 'receipts', 'disclosures'))
    try:
        if not (s.is_dir() and r.is_dir()):
            return 'неполная', 'нет папки записи или квитанций'
        stages, seals = {p.name for p in s.iterdir()}, {p.name for p in r.iterdir()}
        if (stages | seals) - {'plan', 'outcome', 'started'}:
            return 'неизвестно', 'особая или незнакомая квитанция'
        started = 'started' in seals
        if stages != seals - {'started'} or 'plan' not in stages:
            return 'неполная', 'этапы и квитанции не совпадают'
        if 'outcome' not in stages:
            if started or d.exists():
                return 'неполная', 'раскрытие начато, результата нет'
        elif not d.is_dir() or {p.name for p in d.iterdir()} != {'complete'}:
            return 'неполная', 'нет завершающей печати'
        rows = {}
        for step in sorted(stages, reverse=True):
            raw = (r / step).read_bytes()
            rows[step] = row = json.loads(raw)
            if type(row) is list and len(row) == 3:
                return 'неизвестно', 'квитанция раннего формата'
            if canon(row) != raw or len(row) != 4 or row[3] != name or row[2] != tree(s / step):
                return 'повреждённая', f'{step} не совпадает с квитанцией'
        pin = rows['plan'][0]
        ok = rows['plan'][1] is None
        if started:
            ok &= (r / 'started').read_bytes() == canon([name, pin])
        if 'outcome' in rows:
            ok &= rows['outcome'][0] == pin and bool(rows['outcome'][1])
            ok &= (d / 'complete').read_bytes() == (b'started\n' if started else b'') + (r / 'outcome').read_bytes()
        return ('целая', 'result' if 'outcome' in rows else 'plan') if ok else \
               ('повреждённая', 'квитанции противоречат друг другу')
    except (OSError, ValueError, TypeError, LookupError) as error:
        return 'повреждённая', type(error).__name__


def ask(code, home, name):
    try:
        done = subprocess.run([sys.executable, '-I', '-B', '-c', CHILD, str(code), str(home), name],
                              capture_output=True, text=True, timeout=120, cwd=code)
        return json.loads(done.stdout) if done.returncode == 0 else None
    except (subprocess.TimeoutExpired, ValueError):
        return None


def state(whole, detail, got):
    if got is None or got['future'] or got['writes']:
        return 'неизвестно'
    if whole != 'целая':
        return whole                       # не «другая сборка», даже если регистрация чужая
    if got['registration'] and got['read'] == detail:
        return {'plan': 'совместимый план', 'result': 'проверенный результат'}[detail]
    if got['registration'] is False and got['read'] is None:
        return 'неподходящая регистрация'
    return 'неизвестно'


def main(home, specs):
    home = Path(home).resolve()
    if linked(home) or not home.is_dir():
        raise SystemExit('Нет папки профиля')
    before, rows = tree(home, True), []
    names = sorted({p.name for x in ('sessions', 'receipts', 'disclosures') if (home / x).is_dir()
                    for p in (home / x).iterdir() if EPISODE.fullmatch(p.name)})
    with tempfile.TemporaryDirectory(prefix='enot-catalog-') as tmp:
        kits = []
        for i, (sha, data) in enumerate(map(load_kit, specs)):
            code = Path(tmp) / str(i)
            for f, raw in (data or {}).items():
                (code / f).parent.mkdir(parents=True, exist_ok=True)
                (code / f).write_bytes(raw)
            kits.append((sha, code if data else None))
        for name in names:
            whole, detail = integrity(home, name)
            answers = []
            for sha, code in kits:
                got = ask(code, home, name) if code else None
                answers.append(dict(sha=sha, state=state(whole, detail, got) if code else 'комплект не опознан',
                                    raw=got))
            fit = [a['sha'] for a in answers if a['state'] in ('совместимый план', 'проверенный результат')]
            rows.append(dict(id=name, record=whole, detail=detail, kits=answers,
                             fit=fit[0] if len(fit) == 1 else None,
                             why=None if len(fit) == 1 else 'подходят несколько, SHA не определён' if fit
                             else 'нет проверенных комплектов' if not any(c for _, c in kits)
                             else 'ни один комплект не подтвердил запись'))
    same = tree(home, True) == before
    if not same:                           # профиль менялся во время обхода
        for row in rows:
            row.update(fit=None, why='профиль изменился во время проверки')
    print(json.dumps(dict(unchanged=same, episodes=rows), ensure_ascii=False, indent=1))
    return 0 if same else 2


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1], sys.argv[2:]))
```

### `check.py`

```python
"""python3 -B check.py РЕПОЗИТОРИЙ — рядом с catalog.py"""
import io, json, shutil, subprocess, sys, tarfile, tempfile, zipfile
from pathlib import Path
repo, cat = sys.argv[1], Path(__file__).with_name('catalog.py')
OLD, NEW, SAME = ('1c77623a80fd95cccd00ab8ef4e0e7ec901e5157', '8e65772b36f8008a801cc556d2917a1040e536ba',
                  '4aee75359d90ca00f182d3037f091897ee05bd15')
MAKE = r'''
import os, sys
code, home, op = sys.argv[1:]
sys.path.insert(0, code + '/tools/enot-eval')
import case_desktop as d
s = d.Episodes(home); n = s.new(); print(n, flush=True)
if op == 'crash': d.case._world = lambda _: os._exit(9)
if op == 'claim':
    mkdir = d.Path.mkdir
    d.Path.mkdir = lambda p, *a, **k: os._exit(9) if p.name == 'outcome' else mkdir(p, *a, **k)
if op != 'plan': s.reveal(n)
'''
def run(*a, **k): return subprocess.run([sys.executable, '-I', '-B', *map(str, a)], capture_output=True, text=True, **k)
def make(code, home, op):
    r = run('-c', MAKE, code, home, op)
    assert r.returncode == (9 if op in ('crash', 'claim') else 0), r.stderr
    return r.stdout.strip()
def show(title, home, *kits, script=cat):
    r = run(script, home, *kits); assert r.returncode in (0, 2), r.stderr
    out = json.loads(r.stdout); print('\n##', title, '| профиль прежний:', out['unchanged'])
    for e in out['episodes']:
        print(label.get(e['id'], e['id']), '|', e['record'], '|', *(f"{k['sha'][:4]}: {k['state']}" for k in e['kits']),
              '| годится', (e['fit'] or '—')[:8], '|', e['why'] or '')
        for k in e['kits']:
            if k['raw']: print('     ', k['sha'][:4], k['raw'])
    return out
with tempfile.TemporaryDirectory() as t:
    t = Path(t); kit = {}
    for sha in (OLD, NEW, SAME):
        tar = subprocess.check_output(['git', '-C', repo, 'archive', sha, 'tools'])
        tarfile.open(fileobj=io.BytesIO(tar)).extractall(t / sha, filter='data')
        kit[sha] = t / sha
    for sha in (OLD, NEW):                 # настоящие комплекты штатными сборщиками
        ui = t / sha / 'tools/scout-ui'
        for a in ((ui / 'build.py', t / 'demo.html'), (ui / 'package.py', t / f'{sha}.zip', t / 'demo.html', sha)):
            r = run(*a); assert r.returncode == 0, r.stderr
        kit[sha] = t / f'комплект {sha[:8]}'
        zipfile.ZipFile(t / f'{sha}.zip').extractall(kit[sha]); print(sha[:8], r.stdout.split('\n')[-2])
    home, label = t / 'общий профиль', {}
    for title, sha, op in (('старый план', OLD, 'plan'), ('старый результат', OLD, 'all'), ('новый план', NEW, 'plan'),
                           ('новый результат', NEW, 'all'), ('новый испорчен', NEW, 'all'), ('старый испорчен', OLD, 'all'),
                           ('новый обрыв в раскрытии', NEW, 'crash'), ('старый обрыв в раскрытии', OLD, 'crash'),
                           ('новый обрыв в начале', NEW, 'claim'), ('старый обрыв в начале', OLD, 'claim')):
        label[make(kit[sha], home, op)] = title
    for n, x in label.items():
        if 'испорчен' in x:
            with open(home / 'sessions' / n / 'outcome/journal/released', 'ab') as f: f.write(b' ')
    a, b = f'{OLD}={kit[OLD]}', f'{NEW}={kit[NEW]}'
    main = show('два комплекта', home, a, b)
    want = {'старый план': OLD, 'старый результат': OLD, 'новый план': NEW, 'новый результат': NEW}
    for e in main['episodes']:
        x = label[e['id']]; assert e['fit'] == want.get(x), x
        assert e['record'] == ('целая' if x in want else 'повреждённая' if 'испорчен' in x else 'неполная'), x
        assert all(k['raw'] and k['raw']['future'] == k['raw']['writes'] == 0 for k in e['kits']), x
    assert main['unchanged']
    def none(o): assert o['unchanged'] and all(e['fit'] is None for e in o['episodes'])
    none(show('без комплектов', home))
    none(show('чужой SHA', home, f'{"0" * 40}={kit[NEW]}'))
    none(show('SHA перепутаны', home, f'{OLD}={kit[NEW]}', f'{NEW}={kit[OLD]}'))
    bad = t / 'bad'; shutil.copytree(kit[NEW], bad)
    with open(bad / 'tools/enot-eval/costs.py', 'a') as f: f.write(f'\nopen({str(t / "ran")!r}, "w")\n')
    none(show('изменён один модуль', home, f'{NEW}={bad}')); assert not (t / 'ran').exists()
    o = show('одинаковый код двух SHA', home, b, f'{SAME}={kit[SAME]}'); none(o)
    assert any('несколько' in e['why'] for e in o['episodes'])
    plant = t / 'plant'; shutil.copytree(kit[NEW], plant)
    (plant / 'tools/enot-eval/uuid.py').write_text(f'open({str(t / "ran")!r}, "w")\n')
    o = show('подложен uuid.py', home, f'{NEW}={plant}')
    assert sum(e['fit'] == NEW for e in o['episodes']) == 2 and not (t / 'ran').exists()
    for title, line, key in (('контроль будущего', 'app.case._world("demo")', 'future'),
                             ('контроль записи', 'open(home + "/x", "w")', 'writes')):
        p = t / 'control.py'; p.write_text(cat.read_text().replace('#PROBE', line))
        o = show(title, home, a, b, script=p); none(o)
        assert all(k['raw'][key] == 1 for e in o['episodes'] for k in e['kits'])
    print('\nВСЕ ПРОВЕРКИ ПРОЙДЕНЫ')
```
