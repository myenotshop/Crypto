import cv2,glob,json,subprocess,sys,numpy as np
W,H,F,D=1280,720,10,90
fs=sorted(glob.glob(str(__import__('pathlib').Path(__file__).resolve().parents[2]/'курс-кадры/*/*.jpg')))
def load(p): return cv2.resize(cv2.imdecode(np.fromfile(p,np.uint8),1),(W,H),interpolation=cv2.INTER_AREA)
bg=[load(fs[i]) for i in (0,5,12,20)]
E=[] # t, name, kind, fn(img)
def add(t,name,fn,big=False): E.append((t,name,big,fn))
S={'bg':0,'on':set()}
line=lambda i,c,w,a,b:cv2.line(i,a,b,c,w,cv2.LINE_AA)
def pale(i,a,b,d):
    r=i[a[1]:b[1],a[0]:b[0]].astype(np.int16); m=np.where(r.mean()>128,-d,d); i[a[1]:b[1],a[0]:b[0]]=np.clip(r+m,0,255)
draw={
 'линия 2 px':lambda i:line(i,(60,60,230),2,(300,400),(620,330)),
 'бледная линия':lambda i:pale(i,(250,250),(700,252),12),
 'подпись HH':lambda i:cv2.putText(i,'HH',(640,300),0,.6,(0,170,0),2,cv2.LINE_AA),
 'вспышка 0,2 с':lambda i:cv2.circle(i,(800,420),7,(0,140,255),-1),
 'уровни':lambda i:[line(i,(200,120,20),1,(200,y),(900,y)) for y in (200,260,320,380)],
 'цифра 30':lambda i:cv2.putText(i,'30',(500,500),0,.7,(20,20,220),2,cv2.LINE_AA),
 'цифра 13':lambda i:cv2.putText(i,'13',(500,500),0,.7,(20,20,220),2,cv2.LINE_AA),
 'бледная зона':lambda i:pale(i,(400,300),(760,380),8),
}
# (время, что, показать/убрать, крупное)
plan=[(10,'слайд',1,True),(15,'линия 2 px','+',0),(20,'бледная линия','+',0),(25,'подпись HH','+',0),(30,'подпись HH','-',0),(35,'вспышка 0,2 с','+',0),(35.2,'вспышка 0,2 с','-',0),
(45,'слайд',2,True),(50,'уровни','+',0),(55,'уровни','-',0),(60,'цифра 30','+',0),(63,'цифра 30>13','~',0),(80,'слайд',3,True),(85,'бледная зона','+',0)]
json.dump([dict(t=t,name=n+(' стёрта' if o=='-' else ''),big=b) for t,n,o,b in plan],open('truth.json','w'),ensure_ascii=False)
cmd=lambda o,*c:subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(F),'-i','-',*c,o],stdin=subprocess.PIPE)
ps=[cmd('clean.mkv','-c:v','libx264rgb','-qp','0','-preset','ultrafast'),cmd('real.mp4','-c:v','libx264','-crf','23','-preset','veryfast','-pix_fmt','yuv420p')]
cur,on=0,[]
for n in range(F*D):
    t=n/F
    for (tt,name,o,b) in plan:
        if round(tt*F)==n:
            if name=='слайд': cur=o;on=[]
            elif o=='+': on.append(name)
            elif o=='-': on.remove(name)
            else: on[on.index('цифра 30')]='цифра 13'
    i=bg[cur].copy()
    for k in on: draw[k](i)
    x,y=(200+int((t-68)*150),600) if 68<=t<72 else (200,600) if t<68 else (800,600)  # курсор едет 68–72 с
    cv2.fillPoly(i,[np.array([(x,y),(x,y+16),(x+11,y+11)])],(255,255,255));cv2.polylines(i,[np.array([(x,y),(x,y+16),(x+11,y+11)])],True,(0,0,0),1)
    for p in ps:p.stdin.write(i.tobytes())
for p in ps:p.stdin.close();assert p.wait()==0
