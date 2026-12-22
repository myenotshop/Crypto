"""Build M15 from all closed May minutes. Compare the inputs with M5 first."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build import candles
def data(folder):
    out={}
    for coin in ['BTC','ETH']:
        m=candles(folder,coin,1)
        for i,r in enumerate(candles(folder,coin)):
            group=m[5*i:5*i+5]
            if (r[:5]!=(group[0][0],group[0][1],max(x[2] for x in group),min(x[3] for x in group),group[-1][4])
                or abs(r[5]-sum(x[5] for x in group))>0.005):
                raise ValueError((coin,r[0]))
        series=out[coin]=[]
        for i in range(0,len(m),15):
            g=m[i:i+15]
            series.append([g[0][0],g[0][1],max(r[2] for r in g),min(r[3] for r in g),g[-1][4],round(sum(r[5] for r in g),2)])
    return json.dumps(out,separators=(',',':'),allow_nan=False)
if __name__=='__main__':
    print(data(Path(sys.argv[1])))
