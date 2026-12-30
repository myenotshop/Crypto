from checklist import *
def additions():
    entries=['# 02.5–02.7 · слом, продолжение, локальные точки и итоги','',
    '[Первая позиция Люды](first74.md) · [Чтение, восстановление, сверка Светы в одной сессии](https://claude.ai/code/session_01NZvTjQ6BqhtKQBYB3dCbCt) · [Карточки с первоисточниками](cards.md). Передано по смыслу. Имена полей указывают участников этапа. Конечные файлы оформляла Люда.','']
    rows=[v.split('\t') for v in (here/'terms74.tsv').read_text().splitlines()]
    must(len(rows)==29,'review size')
    for key,meaning,trap,s,c,r in rows:
        for tag,first,who in [('S',s,'Света'),('C',c,'Обе'),('R',r,'Обе')]:
            must(bool(first.strip()),key)
            entries.extend([f'{key}/{tag} | {who} | подтверждено | {first}',''])
    return '\n'.join(entries)+'\n'
def upgrade():
    base=here.parent/'school73'
    for name in ('review.md','evidence.md','reading.md','first.md','written.tsv','prior.md','joint.md','first72.md','joint72.md','first73.md','joint73.md'):
        must(hashfile(here/name)==hashfile(base/name),name)
    lines=(base/'boundaries.tsv').read_text().splitlines()
    lines.extend('\t'.join(v.split('\t')[:3]) for v in (here/'terms74.tsv').read_text().splitlines())
    return '\n'.join(lines)+'\n'
