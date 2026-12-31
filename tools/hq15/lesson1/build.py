"""Собрать страницу для показа.  python3 -B build.py ПАПКА_ЦЕН   Последние 500 свечей сентября 2026, участки не подбирались."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'practice73'))
from survey import load
data = []
for coin in ('BTC', 'ETH', 'SOL'):
    for tf, name in (('15m', '15 минут'), ('1h', '1 час')):
        rows, step = load(Path(sys.argv[1]) / f'{coin}USDT-{tf}-2026-09.zip')
        data.append({'name': f'{coin} · {name}', 'step': step, 'rows': rows[-500:]})
page = (HERE / 'page.html').read_text(encoding='utf-8')
page = page.replace('/*LESSON*/', (HERE / 'lesson1.js').read_text(encoding='utf-8')).replace('/*DATA*/', json.dumps(data, ensure_ascii=False, separators=(',', ':')))
(HERE / 'Урок-1.html').write_text(page, encoding='utf-8')
