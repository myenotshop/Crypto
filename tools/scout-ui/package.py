"""Verify the entire candidate in isolation; publish only after all checks pass."""
from pathlib import Path
import sys, tempfile, zipfile, subprocess, json, os
from hashlib import sha256
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from manifest_check import module_paths, html_name, verify_manifest

STEPS = ('new', 'reopen', 'result', 'failure', 'loss', 'restart', 'catalog')


def collect():
    return {name: (here.parent.parent / name).read_bytes() for name in sorted(module_paths())}


def pack(path, html, rev):
    if not html_name(html.name) or path.suffix.lower() != '.zip' or path.resolve() == html.resolve():
        raise ValueError('Use a portable .html input and a separate .zip output')
    files = collect()
    files['Разведчик.pyw'] = (here / 'Разведчик.pyw').read_bytes()
    files['Как открыть.txt'] = (here / 'Как открыть.txt').read_text(encoding='utf8').replace(
        'REVISION', rev).replace('HTML_NAME', html.name).replace('\r\n', '\n').replace('\n', '\r\n').encode('utf-8-sig')
    files['Запуск.cmd'] = ('@echo off\ncd /d "%~dp0"\nwhere py >nul 2>nul\nif not errorlevel 1 (\n  py -3 -I -B "start.py"\n) else (\n  python -I -B "start.py"\n)\nif errorlevel 1 pause\n').replace('\n', '\r\n').encode('ascii')
    files['start.py'] = files['Разведчик.pyw']
    files['manifest_check.py'] = (here / 'manifest_check.py').read_bytes()
    # Manual standalone tools; neither entry point imports or starts them.
    files['history_catalog.py'] = (here / 'history_catalog.py').read_bytes()
    files['catalog_launch.py'] = (here / 'catalog_launch.py').read_bytes()
    files['Каталог истории.txt'] = (here / 'Каталог истории.txt').read_text(encoding='utf8').replace(
        '\r\n', '\n').replace('\n', '\r\n').encode('utf-8-sig')
    # Optional HTML report, also manual. history_page.py is its trust root.
    files['history_page.py'] = (here / 'history_page.py').read_bytes()
    files['history_report.py'] = (here / 'history_report.py').read_bytes()
    # The same with proven costs, also manual. history_cost_report.py is its own trust root.
    files['history_cost_report.py'] = (here / 'history_cost_report.py').read_bytes()
    files['history_money.py'] = (here / 'history_money.py').read_bytes()
    # A window over that one command, also manual. history_cost_dialog.py is its own trust root.
    files['history_cost_dialog.py'] = (here / 'history_cost_dialog.py').read_bytes()
    files['Отчёт расходов.cmd'] = files['Запуск.cmd'].replace(b'start.py', b'history_cost_dialog.py')
    files['Отчёт истории.txt'] = (here / 'Отчёт истории.txt').read_text(encoding='utf8').replace(
        '\r\n', '\n').replace('\n', '\r\n').encode('utf-8-sig')
    files[html.name] = html.read_bytes()
    files['manifest.json'] = json.dumps({k: sha256(v).hexdigest() for k, v in files.items()},
                                        ensure_ascii=False, indent=2).encode()
    # Same filesystem for atomic replacement; a failed check leaves no new
    # public target and never overwrites a previous target.
    # Pinned by history_cost_dialog.py itself. Listing it would change manifest_check.py and every pin above it.
    files['episode_view.py'] = (here / 'episode_view.py').read_bytes()
    with tempfile.TemporaryDirectory(dir=path.parent, prefix='.enot-build-') as tmp:
        candidate = Path(tmp) / 'candidate.zip'
        with zipfile.ZipFile(candidate, 'w', zipfile.ZIP_DEFLATED) as z:
            for name, data in files.items():
                z.writestr(name, data)
        target = Path(tmp) / 'Енот учебный экран'
        with zipfile.ZipFile(candidate) as z:
            names = z.namelist()
            if len(names) != len(files) or set(names) != files.keys() or z.testzip() is not None:
                raise ValueError('Incorrect archive inventory or CRC')
            z.extractall(target)
        for name, data in files.items():
            if (target / name).read_bytes() != data:
                raise ValueError('Incorrect extracted bytes: ' + name)
        verify_manifest(target)
        for action in STEPS:
            subprocess.run([sys.executable, '-I', '-B', str(here / 'verify.py'), action], cwd=target, check=True)
        # Verify again after the smoke tests, before publication.
        verify_manifest(target)
        size = candidate.stat().st_size
        os.replace(candidate, path)
    print('OK', len(files), size)
    for name in ('history_page.py', 'history_cost_report.py', 'history_cost_dialog.py'):
        print(name, sha256(files[name]).hexdigest())


if __name__ == '__main__':
    pack(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
