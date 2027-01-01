"""Свечи с рисунков автора 02.4 и 02.5: python3 -B digitize.py ВЫХОД.json [ПАПКА_НАЛОЖЕНИЙ]
Цена — строка рисунка, вверх больше. Направление свечи берётся из непрерывности: открытие у прежнего закрытия, цвет не нужен (часть графиков автор перевернул)."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
IMG = Path(__file__).resolve().parents[4] / 'учебная-база/img'
P = {'02.4': 'file_00000000eb1871f4b37d25323fb94914.png', '02.5': 'file_00000000adbc72439ed7119c81496b92.png', '02.3': 'file_00000000ec88720aa4c599cb39fb11b2.png', '02.2': 'file_000000001d6871f4b9617d60c166885c.png'}
CHARTS = [('02.4 рост', '02.4', 14, 988, 95, 745), ('02.4 снижение', '02.4', 1092, 1908, 105, 650), ('02.5 рост', '02.5', 24, 1088, 155, 680), ('02.5 снижение', '02.5', 1133, 2000, 180, 660)]
EXTRA = [('02.3 боковик', '02.3', 709, 1556, 120, 480), ('02.3 импульсный', '02.3', 1555, 1992, 110, 695, (3.5, 5))]   # только максимумы и минимумы, для поиска инструмента


def ink(name):
    a = np.asarray(Image.open(IMG / P[name]).convert('RGB')).astype(float)
    lum, sat = a.mean(2), a.max(2) - a.min(2)
    d = np.clip(230 - lum, 0, None)
    d[sat > 30] *= .0                                        # подписи, линии CONF и BOS
    d[(sat > 12) & (lum > 175)] = 0                          # кружки точек
    return d


def read(d, x0, x1, y0, y1, span=(3.5, 4.6)):
    """Шаг и сдвиг сетки подбираются так, чтобы между свечами было светло, а по центрам темно."""
    col = d[y0:y1, x0 - 6:x1 + 6].sum(0); xs = np.arange(x0 - 6, x1 + 6)
    def score(s, o):
        ph = ((xs - o) / s + .5) % 1 - .5
        return (col * np.cos(2 * np.pi * ph)).sum()
    best = max((score(s, o), s, o) for s in np.arange(*span, .002) for o in (x0 + np.arange(0, s, .25)))
    _, s, o = best
    out = []
    for i in range(int((x1 - o) / s) + 2):
        c = o + i * s
        if c < x0 - 2 or c > x1 + 2:
            continue
        L, R = c - s / 2, c + s / 2
        cols = range(int(np.ceil(L - .5)), int(np.floor(R + .5)) + 1)
        w = np.array([max(0, min(R, x + .5) - max(L, x - .5)) for x in cols])
        row = d[y0:y1, cols[0]:cols[-1] + 1] @ w
        ys = np.nonzero(row > 45)[0]
        if not len(ys):
            continue
        # подписи висят отдельно от свечи: берём самый тёмный связный кусок, разрыв до 4 точек это снятая цветная линия
        runs = np.split(ys, np.nonzero(np.diff(ys) > 5)[0] + 1)
        ys = max(runs, key=lambda r: row[r].sum())
        # тело: темно и слева, и справа от центра
        left = d[y0:y1, int(round(c - 1.3))]; right = d[y0:y1, int(round(c + 1.3))]
        body = np.nonzero((row > 260) | ((np.minimum(left, right) > 25) & (row > 150)))[0]
        body = body[(body >= ys[0]) & (body <= ys[-1])]
        if not len(body):
            k = ys[np.argmax(row[ys])]; body = np.array([k])
        out.append([round(c, 2), y0 + ys[0], y0 + ys[-1], y0 + body[0], y0 + body[-1]])
    return s, out


def candles(raw):
    rows, prev, gaps = [], None, []
    for i, (c, top, bot, bt, bb) in enumerate(raw):
        t, b = -bt, -bb
        if prev is None:
            o, cl = b, t
        else:
            o, cl = (b, t) if abs(prev - b) <= abs(prev - t) else (t, b)
            gaps.append(abs(prev - o))
        rows.append([int(v) for v in (i, o + 2000, max(-top, t) + 2000, min(-bot, b) + 2000, cl + 2000)]); prev = cl
    return rows, gaps


if __name__ == '__main__':
    res = {}
    for name, pic, *box in CHARTS:
        d = ink(pic); s, raw = read(d, *box); rows, gaps = candles(raw)
        g = np.array(gaps)
        print(name, 'шаг', round(s, 3), 'свечей', len(rows), '| стык: ≤1 точки', round((g <= 1).mean() * 100), '%, ≤3', round((g <= 3).mean() * 100), '%, хуже всего', sorted(g)[-5:])
        res[name] = dict(x=[float(r[0]) for r in raw], rows=rows, gaps=[int(v) for v in gaps])
        if len(sys.argv) > 2:
            x0, x1, y0, y1 = box; im = Image.open(IMG / P[pic]).convert('RGB').crop((x0 - 8, y0, x1 + 8, y1)); k = 3
            im = im.resize((im.width * k, im.height * k), 0); dr = ImageDraw.Draw(im)
            for c, top, bot, bt, bb in raw:
                X = (c - x0 + 8.5) * k
                dr.line([X, (top - y0) * k, X, (bot - y0 + 1) * k], fill=(0, 90, 255)); dr.rectangle([X - 3, (bt - y0) * k, X + 3, (bb - y0 + 1) * k], outline=(255, 0, 0))
            im.save(Path(sys.argv[2]) / (name.replace(' ', '-') + '.png'))
    for name, pic, *box in EXTRA:
        box, span = box[:4], (box[4] if len(box) > 4 else (2.3, 5))   # импульсный: при (2.3, 5) ложная сетка 3,312 и 132 свечи вместо 100
        s, raw = read(ink(pic), *box, span); rows, _ = candles(raw)
        print(name, 'шаг', round(s, 3), 'свечей', len(rows)); res[name] = dict(x=[float(r[0]) for r in raw], rows=rows, gaps=[])
    json.dump(res, open(sys.argv[1], 'w'))
