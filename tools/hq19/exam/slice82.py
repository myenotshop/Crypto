"""Read only the requested OHLC for reviewed M15 exam ZIPs. No shared cache between runs."""
from fast80 import index
def sliced(folder,t):
    raw,by_time,k=index(folder/t['файл'])
    start=by_time[t['с']]
    n=t['свечей']
    def num(s):
        a,_,b=s.partition(b'.')
        if not a.isdigit() or (b and not b.isdigit()): raise ValueError(s)
        return int(a+b.ljust(k,b'0'))
    if len(by_time)!=len(raw) or type(n)!=int or n<2:
        raise ValueError('duplicate timestamp or incorrect size')
    rs=[[int(r[0])//1000,*map(num,r[1:])] for r in raw[start:start+n]]
    if len(rs)!=n or any(row[0]!=t['с']+i*900 for i,row in enumerate(rs)):raise ValueError('grid')
    if any(not (0<l<=min(o,c)<=max(o,c)<=h) for _,o,h,l,c in rs):raise ValueError('OHLC')
    return rs
