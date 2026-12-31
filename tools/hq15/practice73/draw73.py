"""Чистый график для чтения глазами: только свечи и номера. Без меток, инструмента и ответов.

python3 -B draw73.py ПАПКА ВЫХОД   отбор по хешу адреса среди окон с согласованным направлением, ответы не печатаются
"""
import hashlib, json, sys
from pathlib import Path
from PIL import Image, ImageDraw
from survey import load


def draw(rows, path, first=0):
    w, W, H = 15, 15 * len(rows) + 70, 760
    img = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(img)
    hi, lo = max(r[2] for r in rows), min(r[3] for r in rows)
    y = lambda p: 20 + (hi - p) * (H - 60) / (hi - lo)
    for k in range(-first % 10, len(rows), 10):
        x = 10 + k * w + w // 2
        d.line((x, 15, x, H - 35), fill=(225, 225, 225))
        d.text((x - 8, H - 30), str(k + first), fill='black')
    for k, (t, o, h, l, c) in enumerate(rows):
        x = 10 + k * w + w // 2
        color = (30, 150, 90) if c >= o else (200, 50, 50)
        d.line((x, y(h), x, y(l)), fill=color, width=2)
        a, b = sorted((y(o), y(c)))
        d.rectangle((x - 5, a, x + 5, max(b, a + 1)), fill=color)
    img.save(path)


if __name__ == '__main__':
    folder, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(exist_ok=True)
    found = [x for x in json.loads((folder / 'found73.json').read_text()) if '1|рост' in x[2] or '1|снижение' in x[2]]
    found.sort(key=lambda x: hashlib.sha256(f'глаз/{x[0]}/{x[1]}'.encode()).hexdigest())
    picked = []
    for n, (name, t0, f) in enumerate(found[:6], 1):
        cut = (f.get('1|рост') or f['1|снижение'])[0]
        rows = [r for r in load(folder / name)[0] if r[0] >= t0][:cut + 1]
        draw(rows[-90:], out / f'{n}.png', len(rows) - 90)
        picked.append([n, name, t0, cut])
    (out / 'picked.json').write_text(json.dumps(picked))
    print('графиков', len(picked), 'свечей', [p[3] + 1 for p in picked])
