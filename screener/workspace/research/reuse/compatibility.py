"""Only read package metadata, do not install packages."""
from urllib.request import urlopen
import json

versions = {'nautilus_trader':'1.231.0','hftbacktest':'2.4.4','pyarrow':'27.0.0',
            'duckdb':'2.0.1','ccxt':'4.5.98','websockets':'17.4'}
for name, version in versions.items():
    with urlopen(f'https://pypi.org/pypi/{name}/{version}/json',timeout=15) as response:
        meta=json.load(response)
    files=[f['filename'] for f in meta['urls'] if not f['yanked']]
    candidates=[f for f in files if ('win_amd64' in f and
                ('cp315' in f or 'abi3' in f)) or 'none-any.whl' in f]
    print(name,version,meta['info']['requires_python'],sorted(candidates))
