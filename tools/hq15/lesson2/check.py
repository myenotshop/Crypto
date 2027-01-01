"""python3 -B check.py   Цитаты rules.md дословно есть в источнике по указанному адресу; каждый титр, раздел и рисунок урока 2 учтён; каждое правило имеет адрес."""
import html, re, sys
from pathlib import Path
HERE, ROOT = Path(__file__).parent, Path(__file__).resolve().parents[3]
flat = lambda s: re.sub(r'\s+', ' ', s).strip()
titles = {}
for b in re.split(r'\n\s*\n', (ROOT / 'курс-транскрипции/2. Лекція «Ліквідність».srt').read_text('utf-8-sig').strip()):
    n, _, *t = b.strip().split('\n')
    titles[int(n)] = ' '.join(t)
raw = {f'03.{n}': (ROOT / f'учебная-база/уроки/03.{n}.md').read_text('utf-8') for n in range(1, 8)}
text = {k: flat(html.unescape(re.sub(r'<[^>]+>', ' ', v))) for k, v in raw.items()}
bad, rules = [], {}
for line in (HERE / 'rules.md').read_text('utf-8').splitlines():
    if not re.match(r'\| \d', line):
        continue
    n, _, kind, _, where, quote = [x.strip() for x in line.strip('|').split('|')]
    rules[int(n)] = where
    quote = quote.strip('«»')
    m = re.fullmatch(r'№(\d+)(?:–(\d+))?', where)
    src = flat(' '.join(titles[k] for k in range(int(m[1]), int(m[2] or m[1]) + 1))) if m else text[where]
    if quote not in src:
        bad.append(f'правило {n}: цитаты нет по адресу {where}')
next_, used, parts = 1, set(), set()
for line in (HERE / 'cover.tsv').read_text('utf-8').splitlines()[1:]:
    where, _, ids = line.split('\t')
    used |= {int(x) for x in ids.split(',') if x != '-'}
    if m := re.fullmatch(r'№(\d+)-(\d+)', where):
        if int(m[1]) != next_:
            bad.append(f'титры: после {next_ - 1} идёт {where}')
        next_ = int(m[2]) + 1
    else:
        parts.add(where)
if next_ != len(titles) + 1 or sorted(titles) != list(range(1, len(titles) + 1)):
    bad.append(f'титры кончились на {next_ - 1} из {len(titles)}')
want = set(raw) | {f'{k}·{i}' for k, v in raw.items() for i in range(1, len(re.findall(r'!\[', v)) + 1)} | {'кадр 01:06:00', 'кадр 02:02:09'}
bad += [f'не учтено: {x}' for x in sorted(want ^ parts)]
bad += [f'правило {n} без места в описи' for n in sorted(set(rules) ^ used)]
bad += [] if list(rules) == list(range(1, len(rules) + 1)) else ['номера правил не подряд']
print(f'правил {len(rules)}, титров {len(titles)}, разделов {len(raw)}, рисунков и кадров {len(want) - len(raw)}')
print('\n'.join(bad) or 'всё сошлось')
sys.exit(bool(bad))
