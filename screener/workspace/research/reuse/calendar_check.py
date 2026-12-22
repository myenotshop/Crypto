"""Inspect public file names only, never fetch a ZIP. Freeze the upper date."""
from datetime import date,timedelta
from collections import defaultdict
from html.parser import HTMLParser
from urllib.request import urlopen
from urllib.parse import urlsplit,unquote
import re
class Index(HTMLParser):
    def __init__(self):
        super().__init__()
        self.names=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':
            path=unquote(urlsplit(dict(attrs).get('href','')).path)
            self.names.append(path.split('/')[-1])
def check(market,symbol):
    url='https://quote-saver.bycsi.com/orderbook/'+market+'/'+symbol+'/'
    with urlopen(url,timeout=20) as f:
        parser=Index()
        parser.feed(f.read().decode())
    days=defaultdict(list)
    other=[]
    cutoff=date(2026,12,21)
    for name in parser.names:
        match=re.fullmatch(r'(\d{4}-\d\d-\d\d)_'+symbol+r'_ob(\d+)\.data\.zip',name)
        if match:
            d=date.fromisoformat(match[1])
            if d<=cutoff:days[d].append(match[2])
        else:other.append(name)
    print(market,symbol,'other',len(other),other[:2])
    assert days
    first,last=min(days),max(days)
    missing=[(first+timedelta(i)).isoformat() for i in range((cutoff-first).days+1) if first+timedelta(i) not in days]
    duplicate=[d.isoformat() for d,v in days.items() if len(v)>1]
    starts={k:min(d for d,v in days.items() if k in v).isoformat() for k in set(sum(days.values(),[]))}
    print(first,last,len(days),'missing',len(missing),missing[:4],'duplicates',len(duplicate),duplicate[:4],'starts',starts,flush=True)
if __name__=='__main__':
    for market in ['linear','spot']:
        for symbol in ['ETHUSDT','BTCUSDT']:check(market,symbol)
