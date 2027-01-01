"""Два старта на каждом открытом примере. Все времена начала бара по UTC."""
from pathlib import Path
import json,sys,csv,zipfile
from structure import examples,tick
root=Path(sys.argv[1]);q=json.load((root/'prices.json').open())
cases=[]
for i,(name,rows,t) in enumerate(examples(root)):
 r=[x for x in list(q.values())[[0,2,3][i]] if x[0]<=rows[-1][0]] if i<3 else rows
 assert r[-len(rows):]==rows
 start=rows[0][0] if i<3 else tick('2024-12-04' if i==3 else '2021-01-08')
 cases.append((name,r,start))
for name,start,end,files in [('impulse','2023-03-12T16:30','2023-03-14T18:00',['chartcache/um30.zip']),('range','2023-03-19T10:00','2023-04-10T08:00',['cache/BTC-2h-2023-03.zip','cache/BTC-2h-2023-04.zip'])]:
 r=[]
 for f in files:
  with zipfile.ZipFile(root/f) as z:
   for row in csv.reader(z.read(z.namelist()[0]).decode().splitlines()):
    if row[0].isdigit() and int(row[0])<=tick(end):r.append([int(row[0]),*[round(float(x)*10) for x in row[1:5]]])
 cases.append((name,r,tick(start)))
 assert len([x for x in r if x[0]>=tick(start)])==(100 if name=='impulse' else 264)
print(json.dumps(cases))
