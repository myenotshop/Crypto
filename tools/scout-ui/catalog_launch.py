"""Manual verified entry: check this kit, then run exactly the checked catalog bytes.

Integrity only. This file and manifest.json are the trust boundary: a consistent
change of code and manifest, or a replaced launcher, is not detected.
"""
import sys

if not sys.flags.isolated:
    # Without -I a stray json.py beside this file would run before any check.
    print('{"unchanged": false, "observed_same": null, "episodes": [], '
          '"precondition": "not_isolated", "error": "Run with: py -3 -I -B catalog_launch.py"}')
    raise SystemExit(2)

import json
from hashlib import sha256
from pathlib import Path


def refuse(precondition, error):
    print(json.dumps(dict(unchanged=False, observed_same=None, episodes=[],
                          precondition=precondition, error=error), ensure_ascii=False, indent=1))
    raise SystemExit(2)


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('Duplicate manifest path')
    return dict(pairs)


def checked(root, name, entries):
    """Return the bytes that were hashed; callers must never reopen the file."""
    path = root / name
    if path.is_symlink() or not path.is_file():
        raise ValueError('Missing or linked package file: ' + name)
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != entries.get(name):
        raise ValueError('Missing or changed package file: ' + name)
    return raw


def verified_catalog(root, expected=None):
    manifest = root / 'manifest.json'
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError('Missing or linked manifest')
    entries = json.loads(manifest.read_bytes().decode('utf-8'), object_pairs_hook=unique)
    if not isinstance(entries, dict):
        raise ValueError('Invalid manifest')
    # Optional trusted pins come from the in-process caller, not the package.
    # The same manifest parsed here must agree before *any* package code runs.
    if expected is not None:
        for name in sorted({'manifest_check.py', 'history_catalog.py', *expected}):
            if entries.get(name) != expected.get(name) or not expected.get(name):
                raise ValueError('Package differs from trusted pin: ' + name)
    # The checker is package code too: hash it before running it, do not import it.
    checker = {'__name__': 'manifest_check', '__file__': str(root / 'manifest_check.py')}
    exec(compile(checked(root, 'manifest_check.py', entries), checker['__file__'], 'exec'), checker)
    if checker['verify_manifest'](root) != entries:
        raise ValueError('Manifest changed during verification')
    return checked(root, 'history_catalog.py', entries)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
    args = sys.argv[1:]
    # Gate before reading the kit or any user path. Nothing is filled in.
    paths = args[1:] if args[:1] == ['--closed'] else args
    # Empty arguments from shell expansion must never select the current directory.
    if (len(paths) < 2 or any(x.startswith('-') for x in paths)
            or not paths[0].strip()
            or any(not all(part.strip() for part in spec.partition('='))
                   for spec in paths[1:])):
        refuse('usage', 'usage: catalog_launch.py --closed PROFILE SHA=KIT [SHA=KIT ...]')
    if paths is args:
        refuse('not_attested', 'Требуется --closed: все писатели остановлены или источник неизменяем')
    folder = Path(__file__).resolve().parent
    try:
        source = verified_catalog(folder, globals().get("ENOT_EXPECTED_PINS"))
    except (OSError, ValueError, RecursionError) as error:
        refuse('kit_not_verified', f'Комплект не прошёл сверку, каталог не запускался. {type(error).__name__}: {error}')
    script = str(folder / 'history_catalog.py')
    sys.argv = [script, *args]
    exec(compile(source, script, 'exec'), {'__name__': '__main__', '__file__': script})
