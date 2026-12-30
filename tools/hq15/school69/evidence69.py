"""Bind the existing independent reading to its original source and retain all older receipts."""
from checklist import *
from copy import deepcopy
base=here.parent/'school67'
doc=here.parent/'school61/first-cards.md'
def build():
    for name in ['written.tsv','evidence.md','checklist.py']:
        must(hashfile(here/name)==hashfile(base/name),name)
    must(hashfile(doc)=='8e37326ffd0320fcd58f1629873e020e87521bae45b69c4949dd71398f6d9503','review changed')
    before=read(base/'receipts.json')
    out=deepcopy(before)
    targets={'02.1.01':(5,'Общее чтение 02.1 и 02.2. Раздел 02.1 охвачен как словарь из 19 терминов, рамка дана строками 7–29.')}
    rows=doc.read_text().splitlines()
    for idx in range(1,20):
        j=10+idx
        cols=[x.strip() for x in rows[j-1].strip('|').split('|')]
        must(len(cols)==4 and cols[0]==str(idx),'term address')
        targets[f'02.1.{idx*2+1:02}']=(j,cols[1]+'. '+cols[2]+'. Граница проверки — не требовать следующего: '+cols[3]+'.')
    targets.update({'02.2.01':(37,'Два компонента движения, по тренду и против него. Классификация относится к выбранному масштабу.'),
      '02.2.05':(37,'Встречное движение допускает перемену направления, само по себе не определяет момент разворота.'),
      '02.2.06':(35,'На рисунке BTCUSDT.P слева 1D, справа 1h. Точные границы и вход не размечены.'),
      '02.2.07':(37,'Внутри коррекции на меньшем масштабе появляется структура.'),
      '02.2.10':(37,'Дневной рост, на часовом графике ожидают коррекцию, направление в примере по старшему. Обязательность пары масштабов не доказана.')})
    # This is a cross-reference to an earlier review, not a new signature.
    lines=['# Привязка первичного чтения Светы к письменным пунктам','',
      '[Ранее сохранённые карточки](../school61/first-cards.md) · [исходный ответ после Л1-61-КАРТОЧКИ](https://claude.ai/code/session_01NZvTjQ6BqhtKQBYB3dCbCt).',
      'Сопоставление составила Люда по существующему ответу Светы и общей записи 61. Смысл передан по-русски. Это не новый ответ, сверка всей темы или подпись обеих. Для 02.2.05 оговорка о возможной смене направления взята из ответа Светы.','']
    for uid,(j,summary) in targets.items():
        k=uid+'/S'
        must(k in before and before[k] is None and before[uid+'/L'] is not None,k)
        lines.append(k+' | Света | подтверждено | '+summary+f' [Запись 61, строка {j}](../school61/first-cards.md?plain=1#L{j})')
        out[k]=dict(file='reading.md',line=len(lines),reviewer='Света')
        lines.append('')
    reading='\n'.join(lines)+'\n'
    for uid in targets:out[uid+'/S']['sha256']=hashlib.sha256(reading.encode()).hexdigest()
    return reading,out
if __name__=='__main__':
    content,claims=build()
    must(content==(here/'reading.md').read_text(),'wrong reading source')
    must(claims==read(here/'receipts.json'),'changed cross-reference')
    must(check(Path(sys.argv[1]),'check')==2,'admission must be closed')
    print('existing second readings',sum(v is not None and k.endswith('/S') for k,v in claims.items()))
