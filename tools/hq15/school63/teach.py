"""Instruction cards in the order of 02.1. Source text and teacher interpretation stay separate."""
import json,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
def teach():
    source=(here.parent/'school61/course.json').read_bytes()
    if hashlib.sha256(source).hexdigest()!='974629e9566854e1224f311932528d7f9074839bdc50e5c2dda85a6143eced68':
        raise ValueError('recheck glossary')
    items=json.loads(source)[0]['terms']
    # Required predicates express the teacher's reading of these six definitions.
    notes=[
       ('leg', 'Между двумя фазами выделено движение цены.', 'Цикл охватывает всю цепочку фаз и движений.', 'Без указанной ориентации нельзя выбрать рост или снижение.'),
       ('leg build_first rise', 'Цена растёт от накопления к распределению.', 'Накопление — только начальная фаза этого пути.', 'Длительность, уровень и цель движения не заданы определением.'),
       ('leg release_first fall', 'Цена падает от распределения к накоплению.', 'Распределение — только начальная фаза этого пути.', 'Одна свеча вниз ещё не устанавливает обе фазы.'),
       ('narrow actor build sell_higher', 'В узком диапазоне крупный участник набирает позицию для продажи дороже. В описании курса далее следует рост.', 'При распределении участник отдаёт позицию.', 'Одна ширина коридора не доказывает набор или намерение.'),
       ('narrow actor release gain', 'В узком диапазоне крупный участник распределяет позицию ради прибыли. В описании курса далее следует снижение.', 'При накоплении позицию набирают.', 'По одной форме диапазона нельзя доказать действия участника.'),
       ('series actor phases motion', 'Рассматривается вся цепочка фаз и движений, которые инициирует крупный участник.', 'Тренд описывает движение между фазами.', 'Из этого не следует фиксированный период или симметрия.')
    ]
    out=[]
    for i,(required,why,contrast,limit) in enumerate(notes,1):
        out.append(dict(n=i,name=items[i-1]['term'],source=items[i-1]['meaning'],
                     require=required.split(),why=why,contrast=contrast,limit=limit))
    return out
if __name__=='__main__':print(json.dumps(teach(),ensure_ascii=False,indent=2))
