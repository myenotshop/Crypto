"""Запуск ученика на открытой практике. Каждая задача в отдельном процессе без номера, ключа и будущих свечей.

python3 -B run73.py ПАПКА   пишет first.jsonl один раз, повторно не перезаписывает
Для вопроса 10 первый ответ сохраняется до создания второго среза.
"""
import hashlib, json, subprocess, sys, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from survey import load

HERE = Path(__file__).resolve().parent
TAIL = 20


def ask(home, task):
    out = subprocess.run([sys.executable, '-I', '-B', '-c', f'import sys; sys.path.insert(0, {str(home)!r}); sys.argv=["ask"]; '
                          'import runpy; runpy.run_module("ask", run_name="__main__")'],
                         input=json.dumps(task, ensure_ascii=False), capture_output=True, text=True, cwd=home, timeout=30)
    if out.returncode:
        return {'сбой': out.stderr.strip().split('\n')[-1][:200]}
    return json.loads(out.stdout)


def one(args):
    home, folder, t = args
    rows = [r for r in load(folder / t['файл'])[0] if r[0] >= t['с']]
    prompt = lambda cut: {'вопрос': t['вопрос'], 'ряды': {'15m': rows[:cut + 1]}, 'начало': rows[max(0, cut - TAIL)][0], 'вид': t['вид']}
    if t['вопрос'] != '10':
        return {'id': t['id'], 'ответ': ask(home, prompt(t['срез']))}
    first = ask(home, prompt(t['срез'] - 1))
    stamp = hashlib.sha256(json.dumps([t['id'], first], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    (home.parent / 'locked' / (t['id'] + '.json')).open('x').write(json.dumps(first, ensure_ascii=False))
    second = ask(home, prompt(t['срез']))
    assert json.loads((home.parent / 'locked' / (t['id'] + '.json')).read_text()) == first
    return {'id': t['id'], 'ответ': [first, second], 'первый_закреплён': stamp}


if __name__ == '__main__':
    tasks = [json.loads(l) for l in (HERE / sys.argv[2] / 'tasks.jsonl').read_text(encoding='utf-8').splitlines()]
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / 'pupil'
        home.mkdir()
        (Path(tmp) / 'locked').mkdir()
        for n in ('ask.py', 'pupil.py'):
            shutil.copy(HERE / n, home / n)
        with ThreadPoolExecutor(4) as pool:
            rows = list(pool.map(one, [(home, Path(sys.argv[1]), t) for t in tasks]))
    with (HERE / sys.argv[2] / (sys.argv[3] if len(sys.argv) > 3 else 'first.jsonl')).open('x', encoding='utf-8') as f:
        f.writelines(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in rows)
    print('ответов', len(rows))
