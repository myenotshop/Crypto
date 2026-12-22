"""Compare derived values against SCR-004, peer commit 6ba71a4831006a2f492e630696e331f4807c98e1."""
import csv,sys,json,hashlib
from pathlib import Path
from decimal import Decimal as D
day=json.loads(Path(sys.argv[1]).read_text())['markets']
def peer(name,digest):
    p=Path(sys.argv[2])/(name+'.csv')
    assert hashlib.sha256(p.read_bytes()).hexdigest()==digest
    return [list(map(D,r)) for r in list(csv.reader(p.read_text().splitlines()))[1:]]
for coin,h in [('eth','af30565c0e8cc11e2d1e38a07be74245bf4fb1cf18a2db12c5fbbf15fd1ac545'),('btc','f995694e5498d5666a5c18f11e697d9ec71ecb3af3e0fa91ccd77fdeb4675416')]:
    expected=peer(coin+'-oi-5m',h)
    assert expected==[[D(t),D(v)] for t,v in day[coin.upper()+'USDT']['oi']]
    print(coin,len(expected),'OI rows verified')
expected=peer('eth-tape-1m','5162debda1f2067e90f720e56d63bf1b52c29044b1fbb9b51dc33c4fede1efd9')
assert expected==[[D(r[0]),*map(D,r[5:9])] for r in day['ETHUSDT']['rows']]
print(len(expected),'ETH tape rows verified')
