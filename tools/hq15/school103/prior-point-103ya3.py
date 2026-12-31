"""Fixed teacher examples. Check relative geometry only, no OHLC feed or learner."""
import io, sys
from zipfile import ZipFile
import numpy as np
from PIL import Image
from source_clock import ROOT,sha,require,tsv
from cut_check import records
from hl_window import lows,verify
from lh_window import bodies,peaks,check_pair

def last_local(a):
    keys=sorted(a)
    require(keys==list(range(keys[0],keys[-1]+1)),'hole')
    values=[d for d in keys[1:-1] if a[d]>max(a[d-1],a[d+1])]
    require(len(values)>0,'no prior')
    return values[-1]

def january(im):
    g=im[:,:,0]
    # Left portion of 254407/254482. y increases downwards.
    x=[816,832,847,863,879,894]
    prev={}
    for day,j in enumerate(x,3):
        yy=np.flatnonzero(g[580:1100,j]<135)+580
        prev[day]=max(y for y in yy if g[y-1,j]<135)
    require(list(prev.values())==[880,1034,957,830,721,713],'January')
    require(abs(x[-1]-x[0]-5*519/33)<1,'scale')
    require(np.all(g[509,960:1130]<138),'HH level')
    require(np.all(g[509:564,894]<138),'HH centre')
    low=lows(im,137)
    verify(low)
    require(low[8]==prev[8] and max(low,key=low.get)==22,'new low')
    earlier={int(r[3][-2:]):int(r[8]) for r in tsv('swing.tsv') if r[0]=='244847'}
    require(last_local(earlier)==4 and last_local(prev)==4,'local January')
    slope,bias=np.polyfit(list(prev.values()),[earlier[k] for k in prev],1)
    require(1.52<slope<1.53 and all(abs(slope*prev[k]+bias-earlier[k])<1 for k in prev),'registration')
    return prev,low[22],22

def april(im):
    g=im[:,:,0]
    # 294380 and 294509 at the same chart scale. Anchor dates 13–25 April.
    # Do not trace the green diagonal through the bodies as if it were a wick.
    xs=list(range(950,1083,11))
    require(len(xs)==13 and np.all(g[251,990:1130]<137),'HH level')
    require(np.all(g[251:288,961]<115),'April 14 upper segment')
    require(np.all(g[265:269,950]>160) and g[280,950]>160 and
            np.all(g[281:285,950]<115),'April 13')
    expected=[281,251,280,288,314,372,451,463,471,506,595,621,637]
    for j,y in zip(xs[2:],expected[2:]):
        require(g[y-1,j]>137 and np.all(g[y:y+3,j]<115),'April upper wick')
        require(np.min(g[265:y,j])>137,'ink above')
    x,level,bars=bodies(g)
    require((x,level)==(1281,735) and xs[-1]==x-18*11-1,'registration')
    end=12+len(bars)
    h,r=peaks(g,x,end,315,125)
    check_pair(h,r,end)
    require(h[-5]==expected[-1] and min(h.values())==394,'April overlap')
    # Use negative y for the mirror test. A smaller y means a higher price.
    prev={day:-y for day,y in enumerate(expected,13)}
    require(last_local(prev)==14,'local April')
    return prev,-h[10],10

def run(z,e):
    c,_,_,_,t,_,sv,h=records(z,e)
    lines=['png\tms\trole_B\tfrom_day\tthrough_day\tprior_y_in_order\tA_day\tA_y\tB_day\tB_y\tseparation_px\tlocal_gap_px']
    for n,fn,role in [(254407,january,'HL'),(254482,january,'HL'),
                      (294380,april,'LH candidate'),(294509,april,'LH candidate')]:
        raw=(z if '0' in sv[n][1] else e).read('frames/f%08d.png'%n)
        require(sha(raw)==h[str(n)],'PNG bytes')
        prev,b,day=fn(np.array(Image.open(io.BytesIO(raw)).convert('RGB')))
        a=last_local(prev)
        gap=prev[a]-max(prev[a-1],prev[a+1])
        require(gap>2 and prev[a]-b>2,'unstable relation')
        for d in prev:
            for delta in (-1,1):
                mod=prev|{d:prev[d]+delta}
                require(last_local(mod)==a and mod[a]>b+1,'unstable prior')
        lines.append('\t'.join(map(str,[n,t[n],role,min(prev),max(prev),','.join(str(abs(v)) for v in prev.values()),
                                    a,abs(prev[a]),day,abs(b),prev[a]-b,gap])))
    return '\n'.join(lines)+'\n'

if __name__=='__main__':
    with ZipFile(sys.argv[1]) as z, ZipFile(sys.argv[2]) as e:
        s=run(z,e)
    p=ROOT/'prior-point-103ya3.tsv'
    if sys.argv[3:]==['--write']:p.write_text(s,encoding='utf8')
    require(p.read_text(encoding='utf8')==s,'changed measurements')
    print(s,end='')
