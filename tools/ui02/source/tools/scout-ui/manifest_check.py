"""Check portable release contents for accidental loss or corruption, not authenticity."""
import json
import re
from hashlib import sha256
from pathlib import Path, PurePosixPath

MODULES = {
    'brain02': 'fixture focus_session journal link_m1 review',
    'enot-eval': '''audit_schedule capital case_desktop case_export case_pairs case_screen costs
efficiency entry_eligibility equity_grid exit_eligibility filter_evidence linked listing_radar
m1_horizon m1_turnover memory minute_chart paired_order panel partial_results radar_rehearsal
test_intent test_listing_radar test_m1_turnover test_trial test_verified_radar tick_horizon trial volume_scan''',
}
ROOT_FILES = {'Разведчик.pyw', 'Как открыть.txt', 'Запуск.cmd', 'start.py', 'manifest_check.py',
              'history_catalog.py', 'catalog_launch.py', 'Каталог истории.txt',
              'history_page.py', 'history_report.py', 'Отчёт истории.txt',
              'history_cost_report.py', 'history_money.py',
              'history_cost_dialog.py', 'Отчёт расходов.cmd'}


def module_paths():
    return {f'tools/{folder}/{name}.py'
            for folder, names in MODULES.items() for name in names.split()}


def html_name(name):
    return (isinstance(name, str) and PurePosixPath(name).name == name
            and name.endswith('.html') and len(name) > 5
            and not any(c in name for c in '/\\:*?"<>|')
            and not any(ord(c) < 32 for c in name)
            and name.split('.')[0].upper() not in
            {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(1, 10)),
             *(f'LPT{i}' for i in range(1, 10))})


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate manifest path: ' + key)
        result[key] = value
    return result


def verify_manifest(root):
    manifest = root / 'manifest.json'
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError('Missing or linked manifest')
    entries = json.loads(manifest.read_text(encoding='utf-8'), object_pairs_hook=_unique)
    required = module_paths() | ROOT_FILES
    if not isinstance(entries, dict) or not required <= entries.keys():
        raise ValueError('Missing required package entries')
    extra = entries.keys() - required
    if len(extra) != 1 or not html_name(next(iter(extra))):
        raise ValueError('Unexpected manifest paths')
    for name, digest in entries.items():
        if not isinstance(digest, str) or not re.fullmatch(r'[a-f0-9]{64}', digest):
            raise ValueError('Invalid hash: ' + name)
        path = root
        for part in PurePosixPath(name).parts:
            path = path / part
            if path.is_symlink() or getattr(path, 'is_junction', lambda: False)():
                raise ValueError('Linked package path: ' + name)
        if not path.is_file() or sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError('Missing or changed package file: ' + name)
    return entries


if __name__ == '__main__':
    print('OK', len(verify_manifest(Path(__file__).resolve().parent)))
