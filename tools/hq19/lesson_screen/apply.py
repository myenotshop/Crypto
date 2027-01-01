"""Собрать изолированную страницу для повтора проверки без изменения исходников."""
import os, subprocess
from pathlib import Path

root = Path(os.getenv('ENOT_CORE', 'source/screener/core'))
old = (root / 'chart.js').read_text()
archive = (root / 'history.json').read_text().strip()
def embedded(script):
    return script.replace('/* HISTORY */{}', archive).strip()

new = subprocess.run(['patch', '--batch', '-s', '-o', '-', str(root / 'chart.js'), 'chart.diff'],
                     check=True, text=True, capture_output=True).stdout
html = (root / 'Enot.html').read_text()
if html.count(embedded(old)) != 1:
    raise RuntimeError('В Enot.html нет единственной копии исходного chart.js с архивом')
Path('sandbox').mkdir(exist_ok=True)
Path('sandbox/Enot.html').write_text(html.replace(embedded(old), embedded(new)))
