"""Г68–Г71. Проверка правок рабочей карты относительно BASE. Только чтение.

python3 -B g68_check.py
Сравнивает карту с версией BASE, адреса в обе стороны, цитаты в титрах и сохранность остального.
"""
import re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = '5ec983d392876ddbe6e58ec3c4225459b60b5ea1'
CARDS = {9: 1, 12: 1, 29: 1, 32: 1, 47: 0, 49: 2, 50: 1, 55: 1, 63: 2, 64: 4, 68: 1, 69: 2, 73: 1, 75: 2}   # карточка: число новых абзацев
QUOTES = {424: 'а то й нижче', 471: 'і глибше', 472: '70%', 640: 'більше', 767: 'Саме в цей момент',
          768: 'закрилась тілом даної свічки', 769: 'вище даного', 1691: 'червоними свічками',
          1692: 'провалилась під конфірм', 1693: 'так', 1696: 'боссом', 1697: 'висходному'}


SWAPS = [
    (32, 'в речи около половины. Это не строгое равенство.',
     'в речи около половины, допускается и глубже, в №472 названо 70%. Это не строгое равенство.'),
    (47, 'В журнале B он упомянут на 264071, этот кадр ещё требует проверки.',
     'На 264071 их уже три, кадр получен и просмотрен Людочкой, [103Я13](screen-103ya13.md).'),
    (47, 'На 245754 встречных три.',
     'Три видны уже на 245723, внутри №1326, поэтому для решения по двум свечам этот кадр не показывать.')]


class Bad(Exception):
    pass


def need(ok, text):
    if not ok:
        raise Bad(text)


def old(path):
    return subprocess.run(['git', '-C', str(ROOT), 'show', f'{BASE}:{path}'],
                          check=True, capture_output=True).stdout.decode()


def split(text):
    parts = text.split('<a id="r')
    need(len(parts) == 90, 'не 89 карточек')
    return parts


def cues(par):
    out = set()
    for a, b, x, y in re.findall(r'\[(\d+)(?:–(\d+))?\]\([^)]*\.srt#L(\d+)-L(\d+)\)', par):
        a, b = int(a), int(b or a)
        need((int(x), int(y)) == (4 * a - 3, 4 * b - 1), f'строки SRT у {a}')
        out |= set(range(a, b + 1))
    return out


def check(now, base, links, doc, srt):
    a, b = split(now), split(base)
    need(a[0] == b[0], 'вступление карты')
    table = {}
    for row in links.strip().split('\n')[1:]:
        kind, card, lo, hi, anchor, note = row.split('\t')
        need(f'<a id="{anchor}"></a>' in doc, 'нет якоря ' + anchor)
        table.setdefault(int(card), []).append((kind, lo, hi, anchor))
    need(set(table) == {k for k in CARDS if CARDS[k]}, 'карточки в таблице')
    for k in range(1, 90):
        if k not in CARDS:
            need(a[k] == b[k], f'изменилась карточка {k}')
            continue
        pa, pb = a[k].split('\n\n'), b[k].split('\n\n')
        for card, old_line, new_line in SWAPS:
            if card == k:
                need(sum(old_line in p for p in pb) == 1, f'прежняя строка {k}')
                pb = [p.replace(old_line, new_line) for p in pb]
        fresh = [p for p in pa if re.search(r'\]\((?:g6[89]|g71)\.md#', p)]
        need(len(fresh) == CARDS[k], f'число абзацев {k}')
        need([p for p in pa if p not in fresh] == pb, f'прежний текст карточки {k}')
        # карточка -> источник и источник -> карточка
        from_card = set().union(set(), *(cues(p) for p in fresh))
        rows = [r for r in table.get(k, []) if r[0] == 'SRT']
        from_table = {n for _, lo, hi, _ in rows for n in range(int(lo), int(hi) + 1)}
        need(from_card == from_table, f'адреса карточки {k}')
        need({r[3] for r in table.get(k, [])} == set(re.findall(r'\]\((?:g6[89]|g71)\.md#(\w+)\)', '\n'.join(fresh))),
             f'якоря карточки {k}')
        for r in table.get(k, []):
            part = doc.split(f'<a id="{r[3]}"></a>')[1].split('<a id="')[0]
            need(f'(lesson.md#r{k})' in part, f'обратная ссылка {r[3]} -> {k}')
    blocks = srt.strip().split('\n\n')
    for n, q in QUOTES.items():
        num, _, text = blocks[n - 1].split('\n')
        need(int(num) == n and q in text, f'цитата {n}')
    return sum(1 for k in range(1, 90) if k not in CARDS)


def pairs(text, srt):
    said = [b.split('\n')[2] for b in srt.strip().split('\n\n')]
    rows = [l.split('\t') for l in text.rstrip('\n').split('\n')[1:]]
    for i, r in enumerate(rows, 1):
        need(len(r) == 11 and int(r[0]) == i, 'строка пар')
        if r[2] != '-':
            page = (ROOT / f'учебная-база/уроки/{r[2]}.md').read_text(encoding='utf-8')
            need(r[3] in re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', page)), f'письменная цитата {i}')
        a, b = map(int, r[5].split('-'))
        need(r[6].lower() in ' '.join(said[a - 1:b]).lower(), f'речь {i}')
        need(all(1 <= int(x) <= 89 for x in r[10].split(',')), f'карточки {i}')
    return len(rows)


def main():
    p = 'tools/hq15/school103/'
    here = lambda n: (HERE / n).read_text(encoding='utf-8')
    srt = (ROOT / 'курс-транскрипции/1. Лекція Структура ринку.srt').read_text(encoding='utf-8')
    data = dict(now=here('lesson.md'), base=old(p + 'lesson.md'), links=here('g68-links.tsv'), doc=here('g68.md') + '\n' + here('g69.md') + '\n' + here('g71.md'), srt=srt)
    same = check(**data)
    n_pairs = pairs(here('pairs-g69.tsv'), srt)
    try:
        pairs(here('pairs-g69.tsv').replace('структурною точкою', 'локальною точкою'), srt)
        raise SystemExit('НЕ СОШЛОСЬ: подмена пары не замечена')
    except Bad:
        pass
    for name in ('lesson.tsv', 'remaining.md', 'contexts.md', 'additions.tsv', 'clarify.tsv', 'voice-103ya6.md', 'names.md'):
        need(here(name) == old(p + name), 'изменён ' + name)
    touched = subprocess.run(['git', '-C', str(ROOT), '-c', 'core.quotepath=false', 'diff', '--name-only', BASE, '--',
                              'курс-транскрипции', 'курс-тексты', 'курс-кадры', 'учебная-база/уроки', 'учебная-база/img',
                              'учебная-база/оригиналы.json'], check=True, capture_output=True).stdout.decode()
    need(not touched.strip(), 'изменены оригиналы: ' + touched)
    # контроль: каждая подмена обязана быть отклонена с ожидаемой причиной
    bad = [('now', 'Глубина в речи](g68.md#c32)', 'Глубина в речи](x.md#c32)', 'число абзацев 32'),
           ('now', '[766–771]', '[766–772]', 'строки SRT у 766'),
           ('links', 'SRT\t64\t766\t771', 'SRT\t64\t766\t770', 'адреса карточки 64'),
           ('links', 'SRT\t32\t470\t472', 'SRT\t33\t470\t472', 'карточки в таблице'),
           ('doc', '<a id="p73"></a>', '', 'нет якоря p73'),
           ('now', '[оставлен спорным](g68.md#q1691)', 'оставлен спорным', 'якоря карточки 69'),
           ('doc', '<a id="v10"></a>', '', 'нет якоря v10'),
           ('srt', 'закрилась тілом даної свічки', 'вийшла тінню даної свічки', 'цитата 768'),
           ('now', 'Аббревиатура не является сигналом.', 'Аббревиатура является сигналом.', 'изменилась карточка 10'),
           ('now', 'Привязка к актуальной структурной опоре', 'Привязка к любой опоре', 'изменилась карточка 62')]
    done = 0
    for key, x, y, why in bad:
        need(x in data[key], 'нет места для подмены: ' + why)
        try:
            check(**{**data, key: data[key].replace(x, y, 1)})
        except Bad as e:
            need(str(e) == why, f'другая причина: {e} вместо {why}')
            done += 1
        else:
            raise Bad('подмена не замечена: ' + why)
    print(f'карточек без изменений {same}, изменено {len(CARDS)}, новых абзацев {sum(CARDS.values())}, '
          f'цитат {len(QUOTES)}, пар письменное-видео {n_pairs}, подмен отклонено {done + 1}')


try:
    main()
except Bad as e:
    sys.exit('НЕ СОШЛОСЬ: ' + str(e))
