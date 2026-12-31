"""Render the teacher checklist using frozen observations, not scores inferred from the prose."""
import hashlib,json
from pathlib import Path
import sys
p=Path(__file__).resolve().parent
sys.path.insert(0,str(p))
from score import score
first=p/'first.jsonl'
if hashlib.sha256(first.read_bytes()).hexdigest()!='e4580a1bdc7cfd42f43c1e08ad66778c961c37e9a831fef9b80cae2e419dd899':
    raise ValueError('changed first answer')
key=json.loads((p/'review-b.json').read_bytes())
if key!=json.loads((p/'review-a.json').read_bytes()) or sorted(key)!=[0]*5+list(range(1,20)):
    raise ValueError('unresolved teacher or coverage difference')
if score(first,p/'review-b.json')!=json.loads((p/'result.json').read_bytes()):raise ValueError('score')
answers=[json.loads(s)[0] for s in first.read_text().splitlines()]
course=json.loads((p.parent/'school61/course.json').read_bytes())[0]['terms']
names=['отказ']+[r['term'].split(' (')[0] for r in course]
rows=[s.split(' | ') for s in (p.parent/'school61/first-cards.md').read_text().splitlines() if s.startswith('| ') and s.split(' | ')[0][2:].isdecimal()]
if [int(r[0][2:]) for r in rows]!=list(range(1,20)):raise ValueError('cards missing')
contrast=[
'Отличить движение между фазами от всей цепочки фаз.',
'Показать обе фазы и направление. Объяснить, где кончается набор.',
'Поменять порядок фаз и направление. Отличить от самого распределения.',
'Назвать описанное действие участника. Одного диапазона недостаточно.',
'Отличить разгрузку позиции от набора при одинаковых границах.',
'Различить последовательность фаз и один участок движения.',
'Объяснить, почему медленное движение по тренду тоже подходит.',
'Сохранить ход цены, сменить направление тренда, затем скрыть его.',
'Развести устройство рынка, его слом и продолжение.',
'Что сравнивается и какая точка выше? Отличить от просто верхней точки.',
'Сравнить два минимума. Отделить их от пары максимумов.',
'Объяснить, почему более низкая вершина сама не доказывает слом.',
'Назвать сторону сравнения и изменение. При равенстве не приписывать LL.',
'Отделить свершившийся слом от описания структуры и простого выхода.',
'Объяснить, чего не хватает, если запись прервана сразу за уровнем.',
'Отделить обновление от слома и от нейтрального названия структуры.',
'Назвать общий термин, когда роль задана, а сторона не указана.',
'Пояснить, достаточно ли верхней точки, чтобы сравнить её с прежней.',
'Пояснить, достаточно ли нижней точки, чтобы назвать её более высокой.'
]
print('# 02.1 · 19 терминов в порядке Хомяка\n')
print('Первая попытка проверяет только выбор термина по описанию. Вопросы на различие и границы подготовлены учителями. По каждому пункту объяснение, проверка границы и новый пример ещё открыты. Ни одна строка не помечена выученной.\n')
print('| № | Определение из 02.1 | Первая попытка | Следующая проверка | Чего не требовать из одного определения |')
print('|---|---|---|---|---|')
for i,r in enumerate(course,1):
    j=key.index(i)
    verdict='узнал' if answers[j]==i else 'ошибка — '+names[answers[j]]
    print(f"| {i} | **{r['term']}**. {r['meaning']} | №{j+1}, {verdict} | {contrast[i-1]} | {rows[i-1][-1].rstrip(' |')} |")
print('\nДополнительные случаи без однозначного термина — строки '+', '.join(str(j+1) for j,k in enumerate(key) if k==0)+'. Везде получен отказ. Механизм отказа пока основан на слабом сходстве формулировок. Причину недостаточности данных он ещё не объяснял.')
