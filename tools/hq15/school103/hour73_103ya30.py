"""Verify H1 on raw closed M15 records, no student imports."""
from collections import Counter
from pathlib import Path
from csv import DictReader
from decimal import Decimal
from hashlib import sha256
from zipfile import ZipFile
from functools import lru_cache
import sys
from audit73_103ya30 import lines, need, canon


@lru_cache(maxsize=48)
def read(path, seconds):
    data = path.read_bytes()
    expected, name = path.with_name(path.name+'.CHECKSUM').read_text().split()
    need(path.name==name and sha256(data).hexdigest()==expected, name)
    with ZipFile(path) as handle:
        all_rows = DictReader(handle.read(path.stem+'.csv').decode().splitlines())
        bars = {}
        for item in all_rows:
            t = int(item['open_time'])//1000
            need(t*1000==int(item['open_time']) and t%seconds==0 and
                 int(item['close_time'])==(t+seconds)*1000-1 and t not in bars, t)
            o,h,l,c = (Decimal(item[k]) for k in ('open','high','low','close'))
            need(0<l<=min(o,c)<=max(o,c)<=h, t)
            bars[t] = o,h,l,c
    return bars


def main(folder, earlier):
    tasks = lines(folder/'tasks.jsonl','b24b808d26f7df12b1e681c26edc87dcb556bb0e756b14205e4a9b6fe12d2c31')
    key = lines(folder/'expected.jsonl','216467c673968c2c4a9a09f1196965201cdb1fafc987bf74f2b4e0e9ebd0c774')
    first = lines(folder/'first.jsonl')
    need(len(tasks)==len(key)==len(first)==len({x['id'] for x in tasks})==35, 'count')
    seen = [(x['файл'],x['с'],x['с']+900*(1+x['срез']))
            for root in earlier for x in lines(root/'tasks.jsonl')]
    tally, unique = Counter(), set()
    for t,e,f in zip(tasks,key,first):
        p,s,n = (t[k] for k in ('файл','с','длина'))
        cut = s+n*900
        need(s%3600==0 and 717<=n<=719 and e['id']==t['id']==f['id'], 'bounds')
        need(canon(e)==canon(f) and e['ответ']['старший']==e['ответ']['периоды']['1h'], 'reply')
        tally['prior overlap'] += any(p==q and s<b and cut>a for q,a,b in seen)
        source = next(root/'raw'/p for root in (*earlier,folder) if (root/'raw'/p).exists())
        small = read(source,900)
        large = read(folder/'raw'/p.replace('-15m-','-1h-'),3600)
        need(all(i in small for i in range(s,cut,900)), 'missing')
        for i in range(s,cut-3599,3600):
            rows = [small[i+j*900] for j in range(4)]
            bar = rows[0][0],max(r[1] for r in rows),min(r[2] for r in rows),rows[-1][3]
            need(large[i]==bar and i+3600<=cut, (t['id'],i))
            unique.add((p,i))
            tally['closed']+=1
        tally['tail '+str(n%4)]+=1
        a,b = (e['ответ']['периоды'][k].get('направление',0) for k in ('15m','1h'))
        tally['opposed' if a*b==-1 else 'aligned' if a*b==1 else 'unresolved']+=1
        tally['both unresolved']+=a==b==0
    print(dict(tally),'unique',len(unique))


if __name__ == '__main__':
    main(Path(sys.argv[1]),list(map(Path,sys.argv[2:])))
