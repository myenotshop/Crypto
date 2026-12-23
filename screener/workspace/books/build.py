"""Layer the local two-book player on a trusted Flow 3 build."""
from pathlib import Path
import json
import sys


def build(base, series, dest):
    source = base.read_text(encoding='utf-8')
    frames = json.loads(series.read_bytes())
    assert len(frames)==2 and all(len(f)==601 for f in frames)
    data = json.dumps(frames, allow_nan=False, separators=(',', ':'))
    if '<' in data or base.resolve() == dest.resolve():
        raise ValueError('unsafe source or destination')
    root = Path(__file__).parent
    def read(name):
        return (root/name).read_text(encoding='utf-8')
    for anchor, addon in [
        ('</style>',read('books.css')),
        ('<button id="fLive"', '<button id="obOpen" title="Отдельный архив ETH, 1 мая 2025">Стаканы ETH</button>'),
        ("    plot(v);tape(v);", "    document.getElementById('obOpen').hidden=!!(linked||feed);\n"),
        ('<dialog id="aLab"',read('books.html')+'<script>\n'+read('books.js')+'\nmountBooks('+data+');</script>')]:
        if source.count(anchor)!=1:
            raise ValueError('incompatible base: '+anchor)
        source = source.replace(anchor, addon+anchor)
    dest.write_text(source, encoding='utf-8')


if __name__=='__main__':
    build(*map(Path,sys.argv[1:]))
