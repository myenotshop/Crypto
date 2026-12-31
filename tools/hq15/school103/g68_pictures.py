"""Г68. Измерения по двум рисункам 02.5 и JPG 01-22-51. Только чтение файлов репозитория.

python3 -B g68_pictures.py          сверить с g68_pictures.tsv
python3 -B g68_pictures.py --write  пересобрать таблицу
Нужны Pillow и numpy.
"""
import hashlib, sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FILES = {
    '02.5-1': ('учебная-база/img/file_00000000151871f4bd0cf27764526d65.png',
               '578bb55b34d9f5db30d687a1c344c52cc729f2cf95962680697f9bac15ec4a74'),
    '02.5-2': ('учебная-база/img/file_00000000adbc72439ed7119c81496b92.png',
               'bd301f646fd7913e90a07577fdbd3edf88a41bc17b436f7dfba06a4b6883107f'),
    'JPG': ('курс-кадры/1. Лекція Структура ринку/01-22-51.jpg',
            '19aeb799ac76d4a2'),
}


def need(ok, text):
    if not ok:
        raise SystemExit('НЕ СОШЛОСЬ: ' + text)


def load(key):
    path, digest = FILES[key]
    raw = (ROOT / path).read_bytes()
    need(hashlib.sha256(raw).hexdigest().startswith(digest), 'сумма ' + path)
    return np.asarray(Image.open(ROOT / path).convert('RGB')).astype(int)


def hline(a, y0, y1, x0, x1, least):
    """Самый длинный тёмный или красный горизонтальный отрезок в окне."""
    best = (0, 0, 0)
    for y in range(y0, y1):
        mark = a[y, x0:x1].min(1) < 200
        run = start = 0
        for i, v in enumerate(np.append(mark, False)):
            if v:
                start = i if not run else start
                run += 1
            else:
                if run > best[0]:
                    best = (run, y, x0 + start)
                run = 0
    need(best[0] >= least, 'нет линии')
    return best[1], best[2], best[2] + best[0] - 1


def body(a, x0, x1):
    """Верх и низ тела: строки, где все столбцы от x0 до x1 не фон."""
    p = a[:, x0:x1 + 1]
    rows = np.where(((p.max(2) < 235) & (p[..., 0] - p[..., 2] < 6)).all(1))[0]  # без цветных меток
    need(len(rows), 'нет тела')
    groups = np.split(rows, np.where(np.diff(rows) > 3)[0] + 1)
    g = max(groups, key=len)
    return int(g[0]), int(g[-1])


def main():
    out = [('источник', 'что', 'значение', 'карточка')]
    a = load('02.5-1')
    # опоры линий и пропущенные промежуточные экстремумы
    for name, box in (('BOS вниз от HL', (430, 452, 640, 1010)), ('BOS вверх от LH', (408, 426, 1430, 1755))):
        y, x0, x1 = hline(a, *box, 250)
        out.append(('02.5-1', name, f'y={y} x={x0}-{x1}', '73'))
    dark = a.max(2) < 120
    low = [(x, int(np.where(dark[200:430, x])[0].max()) + 200) for x in range(870, 900) if dark[200:430, x].any()]
    x, y = max(low, key=lambda t: t[1])
    need(y < 441 - 50, 'промежуточное дно должно быть выше HL')
    out.append(('02.5-1', 'промежуточное дно без линии BOS', f'x={x} y={y}', '73'))
    top = [(x, int(np.where(dark[430:800, x])[0].min()) + 430) for x in range(1615, 1648) if dark[430:800, x].any()]
    x, y = min(top, key=lambda t: t[1])
    need(y > 416 + 50, 'промежуточная вершина должна быть ниже LH')
    out.append(('02.5-1', 'промежуточная вершина без линии BOS', f'x={x} y={y}', '73'))

    a = load('02.5-2')
    y, x0, x1 = hline(a, 368, 380, 870, 1080, 150)
    out.append(('02.5-2', 'BOS слева', f'y={y} x={x0}-{x1}', '75'))
    for i, x in enumerate(((1074, 1077), (1077, 1080), (1081, 1084)), 1):
        t, b = body(a, *x)
        need(b > y, 'закрытие ниже BOS')
        out.append(('02.5-2', f'BOS слева, тело {i}, светлое, вниз', f'верх={t} низ={b}', '75'))
    need(not (a[380:, 1090:1125].min(2) < 200).any(), 'после третьего тела свечей слева нет')
    y, x0, x1 = hline(a, 598, 610, 1798, 1903, 80)
    out.append(('02.5-2', 'последний CONF справа', f'y={y} x={x0}-{x1}', '75'))
    for i, (x, up) in enumerate((((1902, 1905), 0), ((1906, 1908), 0), ((1910, 1913), 0), ((1914, 1916), 1)), 1):
        t, b = body(a, *x)
        need((t < y) if up else (b > y), 'сторона закрытия')
        out.append(('02.5-2', f'CONF справа, тело {i}, ' + ('светлое, вверх' if up else 'тёмное, вниз'), f'верх={t} низ={b}', '75'))
    # поздняя тень почти на высоте отмеченной вершины, линия осталась от первой
    wick = a.max(2) < 150
    tip = lambda x: int(np.where(wick[195:240, x])[0].min()) + 195
    out.append(('02.5-2', 'HH слева и более поздняя тень до CONF', f'x=868 y={tip(868)}; x=931 y={tip(931)}', '67'))

    a = load('JPG')
    y, x0, x1 = hline(a, 455, 475, 1291, 1580, 250)
    # тень 8 мая открыта; у 10 мая поверх лежит бордовый зигзаг, тень видна сразу под ним
    first = int(np.where(a[455:500, 1268].max(1) < 110)[0].min()) + 455
    g = a[455:500, 1290, 1]
    gap = max(i for i in range(1, len(g)) if g[i - 1] > 90 and g[i] < 75)
    tips = [first, gap + 455]
    out.append(('JPG 01-22-51', 'линия BOS у LH; верх 8 мая; верх 10 мая', f'y={y}; x=1268 y={tips[0]}; x=1290 y={tips[1]}', '49'))
    need(tips[1] == y and tips[0] > y, 'верх 10 мая на линии, 8 мая ниже')
    text = '\n'.join('\t'.join(r) for r in out) + '\n'
    path = HERE / 'g68_pictures.tsv'
    if '--write' in sys.argv:
        path.write_text(text, encoding='utf-8')
    need(path.read_text(encoding='utf-8') == text, 'таблица')
    print(text, end='')


main()
