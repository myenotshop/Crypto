"""Numerical prerequisite only. Input minute timestamps are opening seconds UTC."""
import json,sys
from decimal import Decimal
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from terms import classify
def check(m,alignment=15):
    if not m or m[0][0]%(alignment*60):raise ValueError('unaligned')
    for i,row in enumerate(m):
        t,o,h,l,c=row
        if type(t)!=int or t!=m[0][0]+i*60:raise ValueError('gap')
        o,h,l,c=map(Decimal,(o,h,l,c))
        if not 0<l<=min(o,c)<=max(o,c)<=h:raise ValueError('ohlc')
def landmarks(values,p):
    price=(max if p=='H' else min)(values)
    return str(price),[i+1 for i,v in enumerate(values) if v==price]
def snapshot(minutes,tf):
    if tf not in (1,3,5,15):raise ValueError('scope')
    if len(minutes)!=tf*8:raise ValueError('length')
    check(minutes,tf)
    def compare(side,j,op):
        values=[op(Decimal(r[j]) for r in minutes[i:i+tf]) for i in range(0,len(minutes),tf)]
        a,ia=landmarks(values[:4],side);b,ib=landmarks(values[4:],side)
        x=classify(['pair',side,a,tf,side,b,tf])
        return [ia,[i+4 for i in ib],x['term'],x['reason']]
    return [tf,minutes[-1][0]+60,compare('H',2,max),compare('L',3,min)]
def stream(m):
    check(m)
    for tf in (1,3,5,15):
        width=tf*8
        for j in range(0,len(m)-width+1,width):yield snapshot(m[j:j+width],tf)
if __name__=='__main__':
    for inp in sys.stdin:
        print(json.dumps(list(stream(json.loads(inp))),separators=(',',':')))
