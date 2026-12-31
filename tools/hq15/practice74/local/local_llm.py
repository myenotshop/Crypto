"""Бесплатная проверка локальной модели на ПК: чтение фраз 02.1 через Ollama. Ничего платного, сеть не нужна, ключей нет.

Запуск на ПК с установленным Ollama и скачанной моделью:
    python local_llm.py ИМЯ_МОДЕЛИ            по умолчанию серии natural3, natural4 и natural5 (с контекстом)
Пишет ответы в local/ИМЯ-СЕРИЯ.jsonl один раз и печатает скорость. Ответы оценивает Светочка по закрытым ключам, в этой папке ключей нет.
Определения терминов читаются из урока 02.1 во время запуска, в файл программы не копируются.
"""
import json, re, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
URL = 'http://127.0.0.1:11434/api/generate'
REASONS = ['так', 'згадка', 'питання', 'ні', 'невідомо', 'бракує']
SCHEMA = {'type': 'object', 'properties': {'термін': {'type': 'integer', 'minimum': 0, 'maximum': 19}, 'причина': {'type': 'string', 'enum': REASONS}},
          'required': ['термін', 'причина']}
EXAMPLES = [('Чи працює конфірм з слабкими свічками?', 0, 'питання'),
            ('І будь-яке продовження трендового руху буде коротко називатися конфірм.', 16, 'так'),
            ('Я їх накину від мінімуму до максимуму.', 0, 'згадка'),
            ('Так, чув десь, що якщо одна свічка поглинає попередні п\'ять проти тренду, то це є зміна тренду.', 0, 'невідомо'),
            ('Намагається продовжити тренд нисхідний, але поки що робить фейковий винос.', 15, 'так'),
            ('І мені складно торгувати імпульсні трендові рухи.', 0, 'згадка')]


def terms():
    """19 термінів з уроку: рядок назви і рядок означення після тире."""
    (path,) = (ROOT / 'учебная-база' / 'уроки').glob('02.1*.md')
    lines = [l.strip() for l in re.sub(r'<br>|</?p>', '\n', path.read_text(encoding='utf-8')).split('\n') if l.strip()]
    out = [(a, b.lstrip('— ').strip()) for a, b in zip(lines, lines[1:]) if b.startswith('—')]
    assert len(out) == 19, len(out)
    return out


def prompt(phrase, context=''):
    t = '\n'.join(f'{n}. {a} — {b}' for n, (a, b) in enumerate(terms(), 1))
    ex = '\n'.join(f'Фраза: {p}\nВідповідь: {json.dumps({"термін": n, "причина": why}, ensure_ascii=False)}' for p, n, why in EXAMPLES)
    before = f'Попередні фрази (лише щоб зрозуміти, про що мова; їх не оцінюй): {context}\n' if context else ''
    return (f'Терміни уроку:\n{t}\n\n'
            'Прочитай одну фразу з лекції. Якщо фраза стверджує означення терміна, називає ним місце на графіку, повідомляє, що подія відбулася, '
            'або дає правило «якщо умова, то це термін», дай номер терміна і причину «так». Інакше дай 0 і причину: «питання» (фраза лише питає), '
            '«ні» (термін заперечується), «невідомо» (мовець сам не певен), «бракує» (не названо потрібної умови), '
            '«згадка» (слово лише згадано, йдеться про інше або про план, або термін стоїть в умові, а не в наслідку).\n'
            'Якщо мовець виправляє себе («не X, а Y», «X, сорі, Y»), зважай лише на остаточний варіант. '
            'Заперечення при іншому слові термін не заперечує. Запитання-хвіст «так?» після твердження не робить фразу питанням. '
            'Види тренду «класичний», «імпульсний», «боковик» не є термінами цього списку.\n\n'
            f'{ex}\n\n{before}Фраза: {phrase}\nВідповідь:')


def ask(model, phrase, context=''):
    body = json.dumps({'model': model, 'prompt': prompt(phrase, context), 'stream': False, 'format': SCHEMA, 'options': {'temperature': 0, 'num_predict': 300}}).encode()
    start = time.time()
    with urllib.request.urlopen(urllib.request.Request(URL, body, {'Content-Type': 'application/json'}), timeout=600) as r:
        got = json.loads(r.read())
    try:
        answer = json.loads(got.get('response', ''))
    except ValueError:
        answer = {'сбой': got.get('response', '')[:200]}
    return answer, got.get('eval_count', 0), got.get('eval_duration', 0), got.get('prompt_eval_count', 0), time.time() - start


if __name__ == '__main__':
    model = sys.argv[1]
    for series in sys.argv[2:] or ('natural3', 'natural4', 'natural5'):
        rows = [l.split('\t') for l in (HERE.parent / 'words' / f'{series}.tsv').read_text(encoding='utf-8').splitlines()]
        rows = [(r[0], r[2], r[3]) if len(r) == 4 else (r[0], r[1], '') for r in rows]     # серия 5: адрес, слой, фраза, контекст
        out, tokens, nanos, seconds = [], 0, 0, 0.0
        for address, phrase, context in rows:
            answer, n, d, p, wall = ask(model, phrase, context)
            tokens, nanos, seconds = tokens + n, nanos + d, seconds + wall
            out.append({'адрес': address, 'ответ': answer, 'токенов_ответа': n, 'токенов_запроса': p, 'секунд': round(wall, 2)})
        name = re.sub(r'[^\w.-]+', '_', model)
        with (HERE / f'{name}-{series}.jsonl').open('x', encoding='utf-8') as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in out)
        speed = f'{tokens / (nanos / 1e9):.1f} токенов в секунду' if nanos else 'скорость не сообщена'
        print(f'{series}: фраз {len(out)}, {seconds:.0f} с всего, {speed}, сбоев {sum("сбой" in r["ответ"] for r in out)}')
