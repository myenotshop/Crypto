from checklist import *
def additions():
    entries=['# Встречное чтение 02.2.06 и 02.3','',
    '[Исходные наблюдения Люды](first72.md) · [Диалог в рабочей паре 155, 157, 159](https://claude.ai/code/session_01NZvTjQ6BqhtKQBYB3dCbCt) · [Полные карточки](cards.md). В 155 Света восстановила 02.2.06 по памяти и сверила с изображением, прочла 02.3 и оба рисунка. В 157 восстановила 02.3 по меткам, в 159 сопоставила с уже прочитанным и вернула пропуски. Записи оформлены Людой. Подтверждается смысл и видимые признаки в этой копии, не происхождение подписей, не проверка Светой конечного файла.','',
    '02.2.06/C | Обе | подтверждено | На исходнике две подписи BTCUSDT.P, D и 60M, одинаковая запись даты 9/5/2025, 1D TF и 1h TF, стрелка вправо. Нет размеченного входа, общих временных границ или подписанных экстремумов.','',
    '02.2.06/R | Обе | подтверждено | В памяти Светы не сохранились точные нижние подписи и число свечей. При сверке 17 видимых дневных свечей, первая обрезана. Утверждение о тех же волнах снято, датировка неоднозначна. Положение подписи в копии известно, привязка не доказана.','']
    rows=[v.split('\t') for v in (here/'terms72.tsv').read_text().splitlines()]
    must(len(rows)==15,'review size')
    for key,meaning,trap,s,c,r in rows:
        for tag,first,who in [('S',s,'Света'),('C',c,'Обе'),('R',r,'Обе')]:
            must(bool(first.strip()),key)
            entries.extend([f'{key}/{tag} | {who} | подтверждено | {first}',''])
    return '\n'.join(entries)+'\n'
def upgrade():
    base=here.parent/'school71'
    for name in ('review.md','evidence.md','reading.md','first.md','written.tsv','prior.md','joint.md'):
        must(hashfile(here/name)==hashfile(base/name),name)
    lines=(base/'boundaries.tsv').read_text().splitlines()
    must(lines[23].startswith('02.2.06\t'),'image link')
    lines[23]='02.2.06\tНа BTCUSDT.P слева 1D TF и D, справа 1h TF и 60M. Между ними стрелка вправо. Внизу обеих частей 9/5/2025. Внутри крупного движения видны более мелкие колебания.\tСходство не доказывает совпадение временных границ. Не выбирать толкование даты без основания, не дорисовывать опоры или точку входа. Назначение подписи в этой копии не доказано.'
    lines.extend('\t'.join(v.split('\t')[:3]) for v in (here/'terms72.tsv').read_text().splitlines())
    return '\n'.join(lines)+'\n'
