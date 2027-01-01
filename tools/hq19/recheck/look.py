import probe as p
from PIL import Image,ImageDraw
img=Image.new('RGB',(1240,1230),'white')
d=ImageDraw.Draw(img)
answers=dict(p.read(p.answers))
for j,(i,name,a,n,t) in enumerate([x for x in p.read(p.tasks) if x[-1]['вопрос']=='график'][:12]):
 rows=p.load(p.folder/name)[a:a+n]
 lo=min(z[3] for z in rows);hi=max(z[2] for z in rows)
 X=lambda k:9+(j%2)*620+k*3
 Y=lambda v:j//2*205+178-136*(v-lo)/(hi-lo)
 idx=lambda t:(t-rows[0][0])//900
 d.rectangle((X(140),Y(hi)-3,X(199)+1,Y(lo)+3),'#f1f5ff')
 d.text((X(0),Y(hi)-39),i[:3]+' '+name,'black')
 for k,(_,o,h,l,c) in enumerate(rows):
  color='#09695e' if c>o else '#c63554'
  d.line((X(k),Y(h),X(k),Y(l)),color)
  d.line((X(k),Y(o),X(k),Y(c)),color,2)
 for role,v,tm,ok in answers[i].get('точки',[]):
  x=X(idx(tm));y=Y(v)
  d.ellipse((x-2,y-2,x+2,y+2),'#243399')
  d.text((x-7,y-15 if role[-1]=='H' else y+2),role,'#243399')
 for e,v,tm in answers[i].get('события',[]):
  x=X(idx(tm));d.line((x-32,Y(v),x,Y(v)), '#8d4a03',2);d.text((x,Y(v)-7),'B' if e=='слом' else 'C','#8d4a03')
img.save('vault/eyes.png')
