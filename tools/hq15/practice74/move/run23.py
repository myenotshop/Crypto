"""Запуск ученика 02.3. Каждая задача в отдельном процессе: только 160 свечей, без номера, ключа и будущего.

python3 -B run23.py ПАПКА_ЦЕН ИМЯ_СЕРИИ [файл ответов]   пишет first.jsonl один раз
"""
import json, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
P73 = HERE.parents[1] / 'practice73'
sys.path.insert(0, str(P73))
from survey import load


def one(args):
    home, folder, t = args
    rows = [r for r in load(folder / t['файл'])[0] if r[0] >= t['с']][:t['длина']]
    out = subprocess.run([sys.executable, '-I', '-B', '-c', f'import sys; sys.path.insert(0, {str(home)!r}); import runpy; runpy.run_module("mover", run_name="__main__")'],
                         input=json.dumps({'ряды': rows}), capture_output=True, text=True, cwd=home, timeout=30)
    return {'id': t['id'], 'ответ': json.loads(out.stdout) if not out.returncode else {'сбой': out.stderr.strip().split('\n')[-1][:200]}}


if __name__ == '__main__':
    tasks = [json.loads(l) for l in (HERE / sys.argv[2] / 'tasks.jsonl').read_text(encoding='utf-8').splitlines()]
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / 'pupil'
        home.mkdir()
        shutil.copy(P73 / 'pupil.py', home)
        shutil.copy(HERE / 'mover.py', home)
        with ThreadPoolExecutor(4) as pool:
            rows = list(pool.map(one, [(home, Path(sys.argv[1]), t) for t in tasks]))
    with (HERE / sys.argv[2] / (sys.argv[3] if len(sys.argv) > 3 else 'first.jsonl')).open('x', encoding='utf-8') as f:
        f.writelines(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in rows)
    print('ответов', len(rows))
