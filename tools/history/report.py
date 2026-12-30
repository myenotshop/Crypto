"""Standalone HTML handout built only from pinned diagnostic outputs."""
from pathlib import Path
import csv,json,sys,hashlib
from decimal import Decimal
ROOT=Path(__file__).resolve().parent
def make(out,path):
    pins=json.loads((ROOT/'outcomes.json').read_text())
    stats=json.loads((ROOT/'summary.json').read_text())
    books=json.loads((ROOT/'portfolio.json').read_text())
    ledger=[]
    for sym,pin in sorted(pins.items()):
        file=out/(sym+'.csv')
        if hashlib.sha256(file.read_bytes()).hexdigest()!=pin:raise ValueError('altered ledger')
        for r in csv.DictReader(file.open()):
            if r['h']!='1' or r['known']!='1':continue
            tick=lambda name:format(Decimal(r[name+'1'])/(10**18),'f')
            ledger.append([int(r['t']),sym[:-4],tick('entry'),tick('exit'),int(r['exit_at1'])+60000,
                           int(r['stop1']),float(r['gross1']),float(r['adverse1']),float(r['gross2'])])
    ledger.sort()
    if len(ledger)!=sum(x['main']['H']['n'] for x in stats):raise ValueError('row count')
    data=json.dumps([stats,books,ledger],allow_nan=False,separators=(',',':')).replace('<',r'\u003c')
    page=(ROOT/'page.html').read_text().replace('/*DATA*/null',data)
    path.write_text(page,encoding='utf8')
if __name__=='__main__':make(Path(sys.argv[1]),Path(sys.argv[2]))
