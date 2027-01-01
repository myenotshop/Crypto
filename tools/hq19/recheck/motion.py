"""Учебная поправка к Б4 и к метке времени основания при сломе без признанной точки."""
import mover77
class Motion(mover77.Mover):
 def reverse(self,how):
  missing=self.tip is None
  first=self.start
  super().reverse(how)
  if missing:
   k,v=self.base
   # Указать время единственного края, не создавать рабочую линию.
   self.base_one=(sum(self.far(j,-self.side)==-self.side*v for j in range(first,len(self.bars)))==1 and self.far(k,-self.side)==-self.side*v)
 def range(self):
  if not self.log or self.log[-1]['kind']!='точка хода' or not self.lead or not self.guard:return None
  if len(self.bars)-1-self.log[-1]['at']<30:return None
  bottom,top=sorted((self.lead.price,self.guard.price))
  if bottom==top:return None
  visits=0
  for _,_,h,l,_ in self.bars[self.tip[0]:]:
   upper=3*h>=2*top+bottom
   lower=3*l<=top+2*bottom
   if upper==lower:continue
   if upper==((self.side>0)==(visits%2==0)):visits+=1
   if visits==4:return [bottom,top]
def solve(rows):
 p=Motion()
 for row in rows:p.add(row)
 if not p.sure:return {'ждать':'напрямок'}
 if edges:=p.range():return {'тип':'боковик','межі':edges}
 if not p.legs:return {'ждать':'відкат'}
 g=p.legs[-1]
 pts={name:[rows[g[key][0]][0] if single else None,g[key][1]] for name,key,single in zip(('початок','кінець','відкат'),('begin','end','pull'),g['one'])}
 return {'опори':pts,'тип':mover77.mover.zone(abs(g['end'][1]-g['pull'][1]),abs(g['end'][1]-g['begin'][1]))}
