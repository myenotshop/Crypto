"""Сверка первых ответов на 40 фраз. Одна сторона, не зачёт."""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent
load = lambda n: [json.loads(l) for l in (H / n).read_text(encoding='utf-8').splitlines()]
key, got, text = load('key.jsonl'), load(sys.argv[1] if len(sys.argv) > 1 else 'first.jsonl'), (H / 'phrases.txt').read_text(encoding='utf-8').splitlines()
assert len(key) == len(got) == len(text)
for i, (k, g, t) in enumerate(zip(key, got, text), 1):
    if k != g:
        print(i, 'ожидалось', k, 'ответ', g, t)
print('термин', sum(k[0] == g[0] for k, g in zip(key, got)), 'термин и причина', sum(k == g for k, g in zip(key, got)), 'из', len(key))
