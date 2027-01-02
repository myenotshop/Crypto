"""Локальный контроль уже прочитанных руками слоёв, только для этих кадров 2560 x 1376."""
import csv,sys,json,hashlib
from pathlib import Path
from PIL import Image
from collections import Counter
if not __debug__: raise RuntimeError('Не отключайте проверки')
root=Path(sys.argv[1])
hashes=json.loads((root/'frameset/index.json').read_bytes())['frame_hashes']
def original(k,sub='received'):
 p=root/sub/'frames'/('f%08d.png'%k)
 assert hashlib.sha256(p.read_bytes()).hexdigest()==hashes[str(k)]
 im=Image.open(p);assert im.size==(2560,1376)
 return im
def bar(im):
 options={'5м':290,'1ч':375,'4ч':410,'Д':445,'Н':475}
 lit=[key for key,x in options.items() if all(45<im.getpixel((x+i,63))[0]<90 for i in (-4,0,4))]
 assert len(lit)==1,lit
 return lit[0]
count=Counter()
for r in csv.DictReader(Path(sys.argv[2]).open(encoding='utf8'),delimiter='\t'):
 n,k=int(r['SRT']),int(r['кадр'])
 assert abs(k*2000-60*(int(r['начало'])+int(r['конец'])))<=1000
 expected='4ч' if n<=259 else 'Н' if n in (1224,1276) else '1ч' if n==1973 else '5м' if n==1253 else 'Д'
 with original(k) as im:
  actual=bar(im);assert actual==expected,(n,actual,expected)
  if n==1224:assert actual!='Д' and 'недел' in r['наблюдение_и_граница']
 count[actual]+=1
assert sum(count.values())==73
print('Панель',count)
with original(58634) as im:
 def dot(x,y):
  r,g,b=im.getpixel((x,y))[:3]
  assert r-max(g,b)>40,(x,y)
 # Границы по пунктирной ломаной, без красной линии от руки ниже впадины.
 for p in [(590,1044),(677,583),(763,828),(886,363),(1015,630)]:dot(*p)
 for bottom,top,pull in [(1044,583,828),(828,363,630)]:
  print('№343, оценка %',round(100*(pull-top)/(bottom-top),1))
for k in (384724,384750,384853):
 with original(k,'frameset') as im:
  # Первая и вторая закрашены, третья светлая. Y растёт вниз. Контур третьей по обе стороны BOS.
  red=lambda x,y:im.getpixel((x,y))[0]
  assert all(red(1580,y)<130 for y in (545,778))
  assert all(215<red(1580,y)<234 for y in (550,705,765))
  assert 130<red(1552,700)<180 and 130<red(1552,721)<180 and 130<red(1566,765)<180
  assert min(red(x,712) for x in range(1495,1515))<180
  print('BOS',k,hashes[str(k)],'545 < 712 < 778')
