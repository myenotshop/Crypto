"""Г68. Проверка пяти правок Г67 и №1697 в рабочей карте. Только чтение.

python3 -B g68_check.py
Сравнивает карту с версией BASE, адреса в обе стороны, цитаты в титрах и сохранность остального.
"""
import re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = '5ec983d392876ddbe6e58ec3c4225459b60b5ea1'
CARDS = {32: 1, 63: 1, 64: 2, 69: 1, 73: 1, 75: 1}   # карточка: число новых абзацев
QUOTES = {424: 'а то й нижче', 471: 'і глибше', 472: '70%', 640: 'більше', 767: 'Саме в цей момент',
          768: 'закрилась тілом даної свічки', 769: 'вище даного', 1691: 'червоними свічками',
          1692: 'провалилась під конфірм', 1693: 'так', 1696: 'боссом', 1697: 'висходному'}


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
    need(set(table) == set(CARDS), 'карточки в таблице')
    for k in range(1, 90):
        if k not in CARDS:
            need(a[k] == b[k], f'изменилась карточка {k}')
            continue
        pa, pb = a[k].split('\n\n'), b[k].split('\n\n')
        if k == 32:
            old_line = 'в речи около половины. Это не строгое равенство.'
            new_line = 'в речи около половины, допускается и глубже, в №472 названо 70%. Это не строгое равенство.'
            need(sum(old_line in p for p in pb) == 1, 'граница 32')
            pb = [p.replace(old_line, new_line) for p in pb]
        fresh = [p for p in pa if '](g68.md#' in p]
        need(len(fresh) == CARDS[k], f'число абзацев {k}')
        need([p for p in pa if p not in fresh] == pb, f'прежний текст карточки {k}')
        # карточка -> источник и источник -> карточка
        from_card = set().union(*(cues(p) for p in fresh))
        rows = [r for r in table[k] if r[0] == 'SRT']
        from_table = {n for _, lo, hi, _ in rows for n in range(int(lo), int(hi) + 1)}
        need(from_card == from_table, f'адреса карточки {k}')
        need({r[3] for r in table[k]} == set(re.findall(r'\]\(g68\.md#(\w+)\)', '\n'.join(fresh))) |
             ({'q1691'} if k == 69 else set()), f'якоря карточки {k}')
        for r in table[k]:
            part = doc.split(f'<a id="{r[3]}"></a>')[1].split('<a id="')[0]
            need(f'(lesson.md#r{k})' in part, f'обратная ссылка {r[3]} -> {k}')
    blocks = srt.strip().split('\n\n')
    for n, q in QUOTES.items():
        num, _, text = blocks[n - 1].split('\n')
        need(int(num) == n and q in text, f'цитата {n}')
    return sum(1 for k in range(1, 90) if k not in CARDS)


def main():
    p = 'tools/hq15/school103/'
    here = lambda n: (HERE / n).read_text(encoding='utf-8')
    srt = (ROOT / 'курс-транскрипции/1. Лекція Структура ринку.srt').read_text(encoding='utf-8')
    data = dict(now=here('lesson.md'), base=old(p + 'lesson.md'), links=here('g68-links.tsv'), doc=here('g68.md'), srt=srt)
    same = check(**data)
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
          f'цитат {len(QUOTES)}, подмен отклонено {done}')


try:
    main()
except Bad as e:
    sys.exit('НЕ СОШЛОСЬ: ' + str(e))
