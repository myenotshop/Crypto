"""Read-only history catalog; no profile creation, migration, or disclosure.

Run only for explicitly supplied trusted builds and disposable profiles until
Windows integration is verified. This is a Python-level guard, not a sandbox.
"""
import json, os, re, stat, subprocess, sys, tempfile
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
out = dict(registration=None, read=None, reason=None, refusal=None, future=0, writes=0)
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
sys.addaudithook(guard)
import case_desktop as app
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
            if (type(row) is list and len(row) == 7 and
                    all(isinstance(x, str) and len(x) == 64 and all(c in '0123456789abcdef' for c in x)
                        for x in (row[0], row[-1]))):
                out['registration'] = row[0] == app.case.lr.pin(app.case.PLAN) and row[-1] == app.case._engine()
    except (OSError, ValueError, LookupError, TypeError):
        pass
    #PROBE
    out['read'] = 'result' if store.read(name)[1] else 'plan'
except (Exception, Blocked) as error:
    # A typed refusal is raised ONLY after the matching reader has verified
    # its evidence. Neither text nor arbitrary ValueError certifies a refusal.
    typed = ('LateListing', 'SelectionRefused', 'MinuteUnresolved', 'PriorityRefused',
             'BudgetRefused', 'PriceOriginRefused', 'QuoteMismatch', 'ExpiredIdea',
             'InputRefused', 'QuoteUnconfirmed', 'DecisionMissing', 'RoleFailure', 'TapeConflict')
    if type(error) in tuple(getattr(app, k) for k in typed if hasattr(app, k)):
        out['refusal'] = type(error).__name__
    out['reason'] = type(error).__name__
print(json.dumps(out))
'''


def digest(raw): return sha256(raw).hexdigest()
def canon(x): return (json.dumps(x, ensure_ascii=False, sort_keys=True, allow_nan=False,
                                 separators=(',', ':')) + '\n').encode()
def linked(p):
    if p.is_symlink() or getattr(p, 'is_junction', lambda: False)():
        return True
    # Windows Python 3.10/3.11 lacks Path.is_junction; reject reparse
    # points conservatively instead of relying on that newer method.
    try:
        return bool(getattr(p.lstat(), 'st_file_attributes', 0)
                    & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0))
    except FileNotFoundError:
        return False


def checked_root(path):
    # Do not follow a link before checking it. The explicitly supplied root
    # and all path components must be real directories.
    root = Path(path).absolute()
    for p in (*reversed(root.parents), root):
        if linked(p) or not p.is_dir():
            raise ValueError('Missing or linked directory')
    return root.resolve(strict=True)


def tree(folder, times=False):
    checked_root(folder)
    rows = [['.', None, folder.stat().st_mtime_ns]] if times else []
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
        root = checked_root(path)
        data = {}
        for f in FILES:
            p = root / f
            checked_root(p.parent)
            if linked(p) or not p.is_file():
                return sha, None
            data[f] = p.read_bytes()
    except (OSError, ValueError):
        return sha, None
    whole = digest(canon([[f, digest(data[f])] for f in FILES]))
    return sha, data if whole == TRUSTED[sha] else None


# Known typed receipt paths; unknown names remain unsupported. Only the
# matching reader may certify a special attempt; an inventory alone cannot.
SPECIAL = {'quote-refused', 'idea-expired', 'input-refused', 'quote-gap',
           'decision-gap', 'role-failure', 'selection-refused', 'm1-unresolved',
           'oi-refused', 'budget-refused', 'price-origin', 'listing-late',
           'tape-conflict'}


def integrity(home, name):
    """Classify independent structural evidence, never certify unread outcomes."""
    s, r, d = (home / x / name for x in ('sessions', 'receipts', 'disclosures'))
    try:
        if not (s.is_dir() and r.is_dir()):
            return 'неполная', 'нет папки записи или квитанций'
        stages, seals = {p.name for p in s.iterdir()}, {p.name for p in r.iterdir()}
        if seals & SPECIAL:
            # The reader recomputes the exact refusal evidence, including
            # conflicting/partial receipts. Do not infer fit from the name.
            return 'особая', 'требуется проверка отказа'
        markers = seals & {'started', 'legacy-started'}
        if (stages | seals) - {'plan', 'outcome', 'started', 'legacy-started'}:
            return 'неизвестно', 'незнакомая квитанция'
        if len(markers) > 1:
            return 'повреждённая', 'две отметки раскрытия'
        marker = next(iter(markers), None)
        if stages != seals - markers or 'plan' not in stages:
            return 'неполная', 'этапы и квитанции не совпадают'
        if 'outcome' not in stages and (marker or d.exists()):
            return 'неполная', 'раскрытие начато, результата нет'
        rows, raws = {}, {}
        for step in sorted(stages, reverse=True):
            raw = raws[step] = (r / step).read_bytes()
            row = rows[step] = json.loads(raw)
            if (type(row) is not list or len(row) not in (3, 4)
                    or (len(row) == 4 and row[3] != name) or canon(row) != raw
                    or row[2] != tree(s / step)):
                return 'повреждённая', 'этап не совпадает с квитанцией'
        plan = rows['plan']
        pin = plan[0]
        if plan[1] is not None:
            return 'повреждённая', 'план уже содержит результат'
        if marker:
            if marker != ('legacy-started' if len(plan) == 3 else 'started'):
                return 'повреждённая', 'тип отметки не совпадает'
            if (r / marker).read_bytes() != canon([name, pin]):
                return 'повреждённая', 'неверная отметка раскрытия'
        if 'outcome' in rows:
            result = rows['outcome']
            if result[0] != pin or not result[1]:
                return 'повреждённая', 'квитанции противоречат друг другу'
            if len(result) == 3:
                if len(plan) != 3 or d.exists() or marker:
                    return 'повреждённая', 'смешанный ранний формат'
            else:
                if not d.is_dir() or {p.name for p in d.iterdir()} != {'complete'}:
                    return 'неполная', 'нет завершающей печати'
                seal = ((marker + '\n').encode() if marker else b'') + raws['outcome']
                if (d / 'complete').read_bytes() != seal:
                    return 'повреждённая', 'печать противоречит квитанции'
        return 'целая', 'result' if 'outcome' in rows else 'plan'
    except (OSError, ValueError, TypeError, LookupError):
        return 'повреждённая', 'ошибка чтения структуры'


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
    if whole == 'особая':
        if got['refusal']:
            return 'проверенный отказ'
        return 'неизвестно'
    if whole != 'целая':
        return whole                       # не «другая сборка», даже если регистрация чужая
    if got['registration'] and got['read'] == detail:
        return {'plan': 'совместимый план', 'result': 'проверенный результат'}[detail]
    if got['registration'] is False and got['read'] is None:
        return 'неподходящая регистрация'
    return 'неизвестно'


MAX_BYTES = 512 * 1024 * 1024
MAX_ENTRIES = 25000
MAX_DEPTH = 80

def identity(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_size,
            st.st_mtime_ns, st.st_ctime_ns)

def snapshot_scan(home, destination=None):
    """One bounded observation, optionally copying exactly the bytes hashed.

    Caller must ensure the profile is quiescent or an immutable snapshot.
    This is NOT a filesystem transaction or protection from a hostile writer.
    """
    home = checked_root(home)
    used, entries = 0, 0
    rows = []

    def visit(p, dest, depth):
        nonlocal used, entries
        entries += 1
        if entries > MAX_ENTRIES or depth > MAX_DEPTH:
            raise ValueError('Snapshot entry/depth limit')
        if linked(p):
            raise ValueError('Linked snapshot entry')
        st = p.lstat()
        token = identity(st)
        name = p.relative_to(home).as_posix()
        if stat.S_ISDIR(st.st_mode):
            if dest is not None:
                dest.mkdir()
            rows.append([name, token, None])
            # Iteration is bounded even before sorting a directory.
            children = []
            with os.scandir(p) as it:
                for item in it:
                    children.append(item.name)
                    if entries + len(children) > MAX_ENTRIES:
                        raise ValueError('Snapshot entry limit')
            for child in sorted(children):
                visit(p / child, dest / child if dest is not None else None, depth+1)
        elif stat.S_ISREG(st.st_mode) and st.st_nlink == 1:
            if st.st_size > MAX_BYTES - used:
                raise ValueError('Snapshot byte limit')
            flags = (os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0)
                     | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_BINARY', 0))
            h = sha256()
            count = 0
            with os.fdopen(os.open(p, flags), 'rb') as f:
                if identity(os.fstat(f.fileno())) != token:
                    raise ValueError('Snapshot file changed on open')
                out = dest.open('xb') if dest is not None else None
                try:
                    while True:
                        raw = f.read(min(1024*1024, MAX_BYTES-used+1))
                        if not raw:
                            break
                        used += len(raw)
                        count += len(raw)
                        if used > MAX_BYTES or count > st.st_size:
                            raise ValueError('Snapshot file grew or exceeded byte limit')
                        h.update(raw)
                        if out is not None:
                            out.write(raw)
                finally:
                    if out is not None:
                        out.close()
                if count != st.st_size or identity(os.fstat(f.fileno())) != token:
                    raise ValueError('Snapshot file changed while reading')
            rows.append([name, token, h.hexdigest()])
        else:
            raise ValueError('Special or hard-linked snapshot entry')
        if linked(p) or identity(p.lstat()) != token:
            raise ValueError('Snapshot entry changed')

    visit(home, destination, 0)
    return digest(canon(rows))


def temp_workspace(home):
    # tempfile.gettempdir() probes by creating files. Do not call it before
    # validating the candidate directory against the profile.
    temp_path = next((os.environ[k] for k in ('TMPDIR', 'TEMP', 'TMP') if os.environ.get(k)), None)
    if temp_path is None:
        temp_path = (Path(os.environ['LOCALAPPDATA']) / 'Temp'
                     if os.name == 'nt' and os.environ.get('LOCALAPPDATA') else '/tmp')
    temp_root = checked_root(temp_path)
    if temp_root == home or home in temp_root.parents:
        raise ValueError('Temporary workspace is inside the profile')
    return temp_root


def inspect_copy(home, specs, temp_root):
    before, rows = tree(home, True), []
    names = sorted({p.name for x in ('sessions', 'receipts', 'disclosures') if (home / x).is_dir()
                    for p in (home / x).iterdir() if EPISODE.fullmatch(p.name)})
    with tempfile.TemporaryDirectory(prefix='enot-catalog-', dir=temp_root) as tmp:
        kits = []
        seen = set()
        for i, (sha, data) in enumerate(map(load_kit, specs)):
            if data and sha in seen:
                continue
            if data:
                seen.add(sha)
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
            fit = [a['sha'] for a in answers if a['state'] in ('совместимый план', 'проверенный результат', 'проверенный отказ')]
            if whole == 'особая':
                whole = 'проверенный отказ' if fit else 'неизвестно'
            rows.append(dict(id=name, record=whole, detail=detail, kits=answers,
                             fit=fit[0] if len(fit) == 1 else None,
                             why=None if len(fit) == 1 else 'подходят несколько, SHA не определён' if fit
                             else 'нет проверенных комплектов' if not any(c for _, c in kits)
                             else 'ни один комплект не подтвердил запись'))
    try:
        same = tree(home, True) == before
    except (OSError, ValueError):
        same = False
    if not same:
        raise ValueError('Private copy changed during inspection')
    return rows


SECTIONS = ('sessions', 'receipts', 'disclosures')
SYSTEM = {'desktop.ini', 'thumbs.db', '.ds_store'}
LIMIT = ('Полнота не доказывается: запись, исчезнувшая из всех разделов, или полностью потерянное '
         'раскрытие могут не оставить следа в этой папке')


def verification_counts(rows):
    """Partition visible IDs by reader evidence, not by folder or receipt counts."""
    categories = {'совместимый план': 'plan', 'проверенный результат': 'result',
                  'проверенный отказ': 'refusal'}
    counts = dict(plan=0, result=0, refusal=0, ambiguous=0, unconfirmed=0)
    for row in rows:
        candidates = [k for k in row.get('kits', []) if k['state'] in categories]
        if len(candidates) > 1:
            counts['ambiguous'] += 1
        elif len(candidates) == 1 and row.get('fit') == candidates[0]['sha']:
            counts[categories[candidates[0]['state']]] += 1
        else:
            counts['unconfirmed'] += 1
    return counts


def accounting(home, rows):
    """Count what the episode list leaves out. Never names, contents or attempts."""
    def split(folder, known):
        found = dict(ids=0, other=0, system=0)
        for p in folder.iterdir():
            kind = ('ids' if known(p.name) else
                    'system' if p.name.lower() in SYSTEM and p.is_file() else 'other')
            found[kind] += 1
        return found

    root = split(home, lambda name: os.path.normcase(name) in SECTIONS)
    sections, reasons = {}, []
    for name in SECTIONS:
        p = home / name
        state = 'есть' if p.is_dir() else 'не папка' if p.exists() else 'нет'
        sections[name] = dict(state=state, **(split(p, EPISODE.fullmatch) if state == 'есть'
                                              else dict(ids=0, other=0, system=0)))
    states = {name: s['state'] for name, s in sections.items()}
    if 'не папка' in states.values():
        reasons.append('вместо раздела лежит файл')
    # The app creates disclosures only at the first reveal: its absence alone is normal.
    if root['ids'] and 'нет' in (states['sessions'], states['receipts']):
        reasons.append('нет раздела sessions или receipts')
    if 'есть' in states.values() and not rows:
        reasons.append('разделы есть, записей в них нет')
    # A reveal creates the section and its claim together, so an empty one lost something.
    if states['disclosures'] == 'есть' and not sections['disclosures']['ids']:
        reasons.append('раздел disclosures без записей: раскрытие начиналось, его след не найден')
    if root['other'] or any(s['other'] for s in sections.values()):
        reasons.append('есть посторонние объекты, они не проверялись и не считаются записями')
    if any(r.get('record') not in ('целая', 'проверенный отказ') for r in rows):
        reasons.append('часть записей неполна, повреждена или не распознана')
    status = 'учёт под вопросом' if reasons else 'расхождений не видно'
    if not reasons and not rows:
        status = 'записей нет'
        reasons.append('разделов нет: новая папка, не та папка или история не восстановлена')
    return dict(status=status, reasons=reasons, episodes=len(rows), sections=sections,
                other_in_root=root['other'], verification=verification_counts(rows), limit=LIMIT)


ATTESTED = 'caller_attested_closed_or_immutable_snapshot'

def main(home, specs, *, closed=False):
    def emit(code, **values):
        print(json.dumps(values, ensure_ascii=False, indent=1))
        return code

    # Gate before ANY profile path lookup, temp creation or reader launch.
    if closed is not True:
        return emit(2, unchanged=False, observed_same=None, episodes=[],
                    precondition='not_attested',
                    error='Требуется --closed: все писатели остановлены или источник неизменяем')
    try:
        home = checked_root(home)
        temp_root = temp_workspace(home)
        with tempfile.TemporaryDirectory(prefix='enot-snapshot-', dir=temp_root) as tmp:
            private = Path(tmp)
            copy = private / 'profile'
            before = snapshot_scan(home, copy)
            rows = inspect_copy(copy, specs, private)
            counted = accounting(copy, rows)
            same = snapshot_scan(home) == before
        if not same:
            return emit(2, unchanged=False, observed_same=False, episodes=[],
                        precondition=ATTESTED, error='Два наблюдения источника различаются')
        return emit(0, unchanged=True, observed_same=True, episodes=rows, accounting=counted,
                    precondition=ATTESTED, snapshot_kind='private_copy_not_atomic')
    except (OSError, ValueError, RecursionError):
        return emit(2, unchanged=False, observed_same=None, episodes=[],
                    precondition=ATTESTED,
                    error='Профиль изменился, недоступен или превышен предел безопасной копии')


if __name__ == '__main__':
    # CLI contract: JSON bytes are UTF-8 regardless of console/pipe encoding.
    # Backslash-escape any lone surrogate supplied via an OS argument; the
    # result is still JSON, not a late UnicodeEncodeError after inspection.
    sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
    args = sys.argv[1:]
    closed = bool(args and args[0] == '--closed')
    if closed:
        args = args[1:]
    if not args or args[0].startswith('-') or any(x.startswith('-') for x in args[1:]):
        print(json.dumps(dict(unchanged=False, observed_same=None, episodes=[],
                             error='usage: history_catalog.py --closed PROFILE [SHA=KIT ...]')))
        raise SystemExit(2)
    raise SystemExit(main(args[0], args[1:], closed=closed))
