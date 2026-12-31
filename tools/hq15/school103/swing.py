"""Instructor check of particular frames only. No assignment, model, market feed or media export."""
import argparse
import io
from zipfile import ZipFile
import numpy as np
from PIL import Image
from cut_check import records
from clip_check import master
from source_clock import ROOT,require,sha

# Dates are readings of the daily axis, not data from an exchange. Day 32 is Jan 1.
D={20:977,21:989,22:1001,26:1048,27:1060,28:1072}
J={33:1131,34:1142,35:1154,36:1166}
FRAMES={
    241669: (1300,3,{20:1051,21:1062,22:1073,26:1116,27:1126,28:1137}),
    242608: (0,4,dict(enumerate([925,936,948,960,972,984,995,1007,1019,1031,1043,1055,1066,1078],17))),
    243787: (1313,4,D),
    244500: (0,4,{**D,**J}),
    244569: (1318,4,J),
    244847: (0,4,dict(enumerate([1040,1052,1064,1075,1087,1099,1111,1123,1134],33))),
    245132: (0,4,{38:1052,39:1063,40:1075,41:1087}),
    245754: (0,4,{38:1053,39:1065,40:1077,41:1088,42:1100}),
}
# Calendar anchors (day, x). Caption readings checked by eye, not OCR.
AXES={241669:((23,1083),(32,1180)),242608:((16,913),(26,1031)),
      243787:((21,989),(34,1142)),244500:((21,989),(37,1178)),
      244569:((21,989),(37,1178)),244847:((37,1087),(42,1146)),
      245132:((37,1040),(44,1122)),245754:((37,1041),(42,1100))}

def segments(mask):
    a=np.flatnonzero(mask)+165
    return [(int(t[0]),int(t[-1])) for t in np.split(a,np.flatnonzero(np.diff(a)>1)+1) if len(t)>=2]

def measure(im,n,x,w):
    # Ignore isolated dashed pixels. Require both body sides to span the same rows.
    ends=segments(im[165:1110,x,0]<138)
    if (n,x)==(242608,1078) and ends==[(368,381)] and im[513,x,0]<138:
        ends.append((513,513))  # flat lower edge. Both body sides checked below.
    require(len(ends)==2,'ambiguous ends')
    (h,t),(b,l)=ends
    require(h<t<b<=l and all((t,b) in segments(im[165:1110,x+v,0]<138) for v in (-w,w)),'sides')
    fill=int(im[(t+b)//2,x+1,0])
    require(145<=fill<=164 or 210<=fill<=235,'fill')
    return h,t,b,l,('dark' if fill<=164 else 'light')

def match(u,v):
    delta=[b-a for left,right in zip(u,v,strict=True) for a,b in zip(left[:4],right[:4])]
    return max(delta)-min(delta)<=1 and all(a[-1]==b[-1] for a,b in zip(u,v))

def group(data,k):
    require(all(i in data for i in [k-1,k,k+1]),'missing neighbour')
    return [data[i] for i in (k-1,k,k+1)]

def strict(trio,j):
    a,b,c=(v[j] for v in trio)
    return b<min(a,c) if j in (0,1) else b>max(a,c)

def check(data):
    for n in [241669,242608,243787,244500]:
        low,high=group(data[n],21),group(data[n],27)
        require(strict(low,3) and strict(high,0),'extreme')
        require(not strict(high,1),'upper body substitution')
    # Enumerate every possible centre with two measured neighbours on that view.
    for day in [21,27]:
        expected=group(data[241669],day)
        found=[i for i in range(18,30) if match(expected,group(data[242608],i))]
        require(found==[day],'date alignment')
    require(data[242608][29][0]>data[242608][27][0]>data[242608][30][0],'later high')
    require(not strict(group(data[242608],21),2),'lower body substitution')
    for n in [244500,244569,244847]:
        require(strict(group(data[n],34),0) and strict(group(data[n],35),3),'adjacent turns')
        require(not strict(group(data[n],34),1) and not strict(group(data[n],35),2),'wrong edge')
        require(data[n][35][-1]=='dark' and data[n][36][-1]=='light','next candle')
    require(match([data[244500][d] for d in J],[data[244847][d] for d in J]),'January identity')
    require(data[244847][37][0]<data[244847][34][0],'later January high')
    for n in [244847,245132,245754]:
        require(strict(group(data[n],39),0),'Jan 8')
        require([d for d in data[n] if d>39 and data[n][d][-1]=='dark']==list(range(40,43 if n==245754 else 42)),'after Jan 8')
    require(match([data[244847][k] for k in range(38,42)],[data[245132][k] for k in range(38,42)]),'repeat')

def negatives(data):
    for n,d,j,val in [(241669,21,3,785),(241669,27,0,335),(242608,20,1,816),
                      (242608,30,0,421),(244500,35,3,534),(244569,36,4,'dark'),
                      (244847,37,0,657),(245754,42,4,'light'),(245132,38,None,None)]:
        copy={k:v.copy() for k,v in data.items()}
        if j is None: del copy[n][d]
        else:
            row=list(copy[n][d])
            row[j]=val
            copy[n][d]=tuple(row)
        try: check(copy)
        except ValueError: continue
        raise AssertionError((n,d,j))
    print('9 rejected')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('source')
    parser.add_argument('evidence')
    parser.add_argument('--tables',action='store_true')
    args=parser.parse_args()
    data={}
    rows=['frame\tms\tcue\tday_axis\tx\thigh_y\tbody_top_y\tbody_bottom_y\tlow_y\tfill']
    with ZipFile(args.source) as z,ZipFile(args.evidence) as e:
        cues,_,_,_,times,_,saved,hashes=records(z,e)
        pcm=master(z)
        for a,b,expected in [
            (3989700,4044830,'3d8504d80cf8c742dc8af005aae7708830dd7bf7cc8d9623d87a474acbc0bb78'),
            (4044900,4100400,'1f87ed347aae6b6bed1c112ac58c71fbf256dee46e2afb13683723bdfc79edec')]:
            require(sha(pcm[a*32:b*32])==expected,'audio window')
        del pcm
        require(times[244847]-cues[1320-1][2]==3 and cues[1323-1][1]-times[244847]==5057,'two before count')
        require(times[245754]-cues[1326-1][2]==240 and cues[1328-1][1]-times[245754]==320,'three before decision')
        for n,(cue,w,columns) in FRAMES.items():
            t=times[n]
            require(saved[n]==(t,'E') and [i for i,a,b,_ in cues if a<=t<b]==([cue] if cue else []),'frame clock')
            raw=e.read('frames/f%08d.png'%n)
            require(sha(raw)==hashes[str(n)],'PNG')
            im=np.array(Image.open(io.BytesIO(raw)).convert('RGB'))
            require(im.shape==(1376,2560,3),'size')
            (d0,x0),(d1,x1)=AXES[n]
            data[n]={}
            for d,x in columns.items():
                require(abs(x0+(d-d0)*(x1-x0)/(d1-d0)-x)<1.6,'axis')
                data[n][d]=measure(im,n,x,w)
                date='2020-12-%02d'%d if d<32 else '2021-01-%02d'%(d-31)
                rows.append('\t'.join(map(str,[n,t,cue or '-',date,x,*data[n][d]])))
        for n,i in [(245457,1324),(247077,1336)]:
            a,b=cues[i-1][1:3]
            require(saved[n]==(times[n],'E') and a<=times[n]<b,'extra address')
            require(sha(e.read('frames/f%08d.png'%n))==hashes[str(n)],'extra PNG')
        require({n for n,(t,_) in saved.items() if 3990060<=t<=4117950}==set(FRAMES)|{245457,247077},'extra')
    check(data)
    negatives(data)
    result=('\n'.join(rows)+'\n').encode()
    path=ROOT/'swing.tsv'
    if args.tables:path.write_bytes(result)
    require(path.read_bytes()==result,'table drift')
    print('verified',len(data),'views',len(rows)-1,'candle observations')

if __name__=='__main__':main()
