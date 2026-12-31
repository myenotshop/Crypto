"""Для независимого чтения. По одному адресу на строку без ключа ответа."""
import csv, hashlib, sys
from pathlib import Path

if __name__=='__main__':
    rows=[]
    with (Path(__file__).parent/'picked12.csv').open(encoding='utf-8') as file:
        for row in csv.DictReader(file):
            values=[row[k] for k in ('instrument','tf','start_utc','last24_start_utc','end_exclusive_utc')]
            alias=hashlib.sha256('|'.join(values).encode('utf-8')).hexdigest()[:10]
            rows.append([alias,*values])
    if len(rows)!=12 or len(set(row[0] for row in rows))!=12:
        raise ValueError('нужны 12 разных адресов')
    with Path(sys.argv[1]).open('x',encoding='utf-8',newline='') as file:
        w=csv.writer(file,lineterminator='\n')
        w.writerow(['alias','instrument','tf','start_utc','last24_start_utc','end_exclusive_utc'])
        w.writerows(sorted(rows))
