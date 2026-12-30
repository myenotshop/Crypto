"""Inspect ALL tied endpoints in the nine open exercises before consulting the key.
High/low only. This cannot determine candle direction or the event by itself.
"""
from pathlib import Path
import csv,re,json
from decimal import Decimal
HERE=Path(__file__).resolve().parent
DATA=[
('496 512 536 536 524 512 508 520 532 548 556','472 488 504 516 504 498 484 500 512 524 540'),
('108 120 120 116 112 114 124 128 132 140 140 134 128 122 116 110 102 100 98 99 102 106 112 110 104 96 90 88','96 104 112 108 102 102 110 120 124 128 130 124 118 112 106 98 96 94 91 91.6 95 98 102 100 94 86 82 82'),
('16.8 18 18 17.6 17.2 17.2 17.8 17.8 17 16.8 17.6 18.4 18.8 18.8','15.6 16.4 17.2 16.8 16.2 16.2 16.8 16.6 15.6 15.8 16.4 17.2 18 18.2'),
('336 360 360 352 344 348 368 376 384 400 400 388 376 364 352 340 324 320 316 318 324 332','312 328 344 336 324 324 340 360 368 376 380 368 356 344 332 316 312 308 302 303.2 310 316'),
('670 630 590 610 640 640 600 550 530 510 500 530 560 590 620 660 670 680','610 550 550 570 590 580 530 510 490 450 450 480 510 540 570 600 640 650'),
('194 186 178 182 188 188 180 170 166 162 160 166 172 178 184 192 194','182 170 170 174 178 176 166 162 158 150 150 156 162 168 174 180 188'),
('13.5 14.5 15.625 15.75 16.25 15.5 14.75 14.25','12 13 14 14.5 14.5 14.25 13.75 13.25'),
('16.8 17.6 18.8 18.8 18.2 17.6 17.4 18 18.6 19.4 19.8 20.2','15.6 16.4 17.2 17.8 17.2 16.9 16.2 17 17.6 18.2 19 19.4'),
('274 266 258 254 254 256 260 264 264 256 247.6 246','262 254 245 244 240 246 252 256 252 243.6 242 240')]

def ties():
    with (HERE/'extra.tsv').open(encoding='utf8') as f:
        rows=list(csv.reader(f,delimiter='\t'))[1:10]
    out=[]
    count=0
    for j,((high,low),row) in enumerate(zip(DATA,rows,strict=True),1):
        hi,lo=[list(map(Decimal,x.split())) for x in (high,low)]
        assert all(a>b for a,b in zip(hi,lo,strict=True)) and row[0]==f'Г{j:02d}'
        for mark in row[1].split(', '):
            kind,numbers,price=mark.split()
            indices=list(map(int,numbers.split('/')))
            edge=hi if kind in ('HH','LH') else lo
            assert all(edge[i-1]==Decimal(price) for i in indices)
            count+=1
            if len(indices)>1:
                assert indices[0]+1==indices[1]
                out.append([row[0],kind,indices,price])
    return dict(open_practice=True,exam=False,points=count,adjacent_equal=len(out),affected=len(set(x[0] for x in out)),ties=out)

if __name__=='__main__':print(json.dumps(ties(),ensure_ascii=False,indent=2))
