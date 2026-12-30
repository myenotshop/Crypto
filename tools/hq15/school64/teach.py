"""Learn a minimum sufficient conjunction from positive and contrast examples.
No test text, id, number, row lookup, or labelled rows in the resulting memory."""
from pathlib import Path
import sys,json,itertools
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_item import observe
# Course-based training. One condition removed at a time.
examples=[
(1,'Рух між фазами накопичення та розподілу.'),
(1,'Один перехід ціни між фазою розподілу та фазою накопичення.'),
(0,'Фази накопичення та розподілу.'),
(0,'Рух ціни біля фази накопичення.'),
(0,'Ціна ходить усередині фази розподілу.'),
(6,'Ланцюг фаз, у яких великий гравець набирає позицію і цим викликає зростання.'),
(6,'Послідовність фаз, де великий учасник роздає позицію, що спричиняє падіння.'),
(0,'Великий учасник набирає позицію і цим викликає зростання.'),
(0,'Ланцюг фаз, де хтось набирає позицію і цим викликає зростання.'),
(0,'Ланцюг фаз, у яких великий гравець чимось викликає зростання.'),
(0,'Ланцюг фаз, де великий гравець набирає позицію. Ціна падає незалежно від нього.'),
(0,'Ланцюг фаз, де великий гравець набирає позицію і цим викликає зміни.')]
def learn(rows):
    data=[(k,observe('['+s+']')[1]) for k,s in rows]
    rules={}
    for cls in (1,6):
        common=set.intersection(*(f for k,f in data if k==cls))
        candidates=[]
        for size in range(1,len(common)+1):
            for terms in itertools.combinations(sorted(common),size):
                if all(not set(terms)<=f for k,f in data if cls!=k):
                    candidates.append(terms)
            if candidates:break
        if len(candidates)!=1:raise ValueError((cls,candidates,data))
        rules[cls]=candidates[0]
    return rules
if __name__=='__main__':print(json.dumps(learn(examples),sort_keys=True))
