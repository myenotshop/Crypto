"""Проверяемая копия папки: перечень с контрольными суммами, проверка, восстановление в новое место.
  python restore.py make ИСТОЧНИК КОПИЯ [исключить ...]    python restore.py check КОПИЯ    python restore.py restore КОПИЯ НОВАЯ_ПАПКА
Копия и новая папка не должны существовать: ничего не перезаписывается и не удаляется."""
import hashlib, json, os, pathlib, sys
LIST = 'ПЕРЕЧЕНЬ.json'

def digest(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while b := f.read(1 << 20): h.update(b)
    return h.hexdigest()

def ndjson(p):
    """Записи, испорченные строки, границы ключей и ключи с разным содержимым — чтобы сверять смысл, а не только байты."""
    n = bad = 0; seen = {}; clash = set()
    for line in p.read_bytes().split(b'\n'):
        if not line.strip(): continue
        try:
            r = json.loads(line); k = r['key'] if 'key' in r else r['at']
        except (ValueError, KeyError, TypeError): bad += 1; continue
        n += 1
        if seen.setdefault(k, line) != line: clash.add(k)
    return {'записей': n, 'испорчено': bad, 'ключей': len(seen), 'конфликтов': len(clash), 'от': min(seen, default=None), 'до': max(seen, default=None)}

def describe(root, skip=()):
    out = {}
    for p in sorted(root.rglob('*')):
        rel = p.relative_to(root).as_posix()
        if p.is_symlink(): raise SystemExit('Ссылка вместо файла: ' + rel)
        if not p.is_file() or rel == LIST or any(rel == s or rel.startswith(s.rstrip('/') + '/') for s in skip): continue
        out[rel] = {'байт': p.stat().st_size, 'sha256': digest(p), **({'данные': ndjson(p)} if p.suffix == '.ndjson' else {})}
    return out

def copy(src, dst, names):
    for rel in names:
        t = dst / rel; t.parent.mkdir(parents=True, exist_ok=True)
        with open(src / rel, 'rb') as a, open(t, 'xb') as b:
            while x := a.read(1 << 20): b.write(x)
            b.flush(); os.fsync(b.fileno())

def fresh(p):
    if p.exists(): raise SystemExit(f'Уже существует, не трогаю: {p}')
    p.mkdir(parents=True)

def make(src, dst, skip=()):
    if dst.resolve().is_relative_to(src.resolve()): raise SystemExit('Копия внутри источника')
    if not src.is_dir() or src.is_symlink(): raise SystemExit('Нет исходного каталога или задана ссылка')
    if (src / LIST).exists() or (src / LIST).is_symlink():
        raise SystemExit('В исходной папке есть служебное имя ' + LIST + '. Выберите родительскую папку.')
    d = describe(src, skip)
    if not d: raise SystemExit('Нет файлов для копирования')
    fresh(dst); copy(src, dst, d)
    (dst / LIST).write_text(json.dumps({'формат': 'RESTORE/1', 'исключено': list(skip), 'файлы': d}, ensure_ascii=False, indent=1), 'utf8')
    return problems(dst)

def problems(dst, *, checked=None):
    """Пусто — копия цела. Источник мог измениться во время копирования: это тоже видно здесь."""
    try:
        m = json.loads((dst / LIST).read_text('utf8'))
        want = m['файлы']
        if m['формат'] != 'RESTORE/1' or not isinstance(want, dict) or not want:
            raise ValueError('invalid or empty manifest')
    except (OSError, ValueError, KeyError, TypeError):
        return ['перечень отсутствует, испорчен или неизвестного формата']
    have = describe(dst) if checked is None else checked
    return [f'нет файла: {f}' for f in want if f not in have] + [f'лишний файл: {f}' for f in have if f not in want] + [f'изменён: {f}' for f in want if f in have and have[f] != want[f]]

def restore(src, dst):
    m = describe(src)
    bad = problems(src, checked=m)
    if bad: raise SystemExit('Копия не принята:\n' + '\n'.join(bad))
    if dst.resolve().is_relative_to(src.resolve()): raise SystemExit('Нельзя восстанавливать внутрь копии')
    # Copy only verified files enumerated locally. Do not reload names from JSON after checking.
    fresh(dst); copy(src, dst, m)
    return [] if describe(dst) == m else ['восстановленное отличается от перечня']

def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ('make', 'check', 'restore') or a[0] != 'check' and len(a) < 3: raise SystemExit(__doc__)
    p = [pathlib.Path(x) for x in a[1:3]]
    bad = make(p[0], p[1], a[3:]) if a[0] == 'make' else problems(p[0]) if a[0] == 'check' else restore(*p)
    print('\n'.join(bad) if bad else 'цело'); sys.exit(bool(bad))

if __name__ == '__main__': main()
