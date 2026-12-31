"""Instructor audit. No media export or student examples."""
from pathlib import Path
from zipfile import ZipFile
import csv, io, re, sys
from source_clock import ROOT, require, sha, srt
from clip_check import master

PAIR = re.compile(r'(?<!\w)(hover|higher|lower|lover|хавер|ловер)[\s-]*(high|low|хай|лоу?)(?![a-z])',re.I)
def extract(sub):
    require(sha(sub)=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
    cues=srt(sub)
    text='\n'.join(' '.join(c[3]) for c in cues)
    hits=[]
    for m in PAIR.finditer(text):
        a,b=(text.count('\n',0,j)+1 for j in m.span())
        x,y=m.groups()
        label=('H' if x.lower() in ('hover','higher','хавер') else 'L')+('H' if y.lower() in ('high','хай') else 'L')
        hits.append((a,b,m[0].replace('\n','/'),label,cues[a-1][1],cues[b-1][2]))
    return hits,cues

# first pass by ear, order of occurrences including repeated words in a single cue
HEARD = (
'HH HH HL HH HL LL LH LH LL HH HL HH HH HH HH '
'HH HH LL LL HH LL HL HH HL HH HH HL HL HL HL '
'LH LL HH HH LH HH HL LL LH HL HL HL HL HL HH '
'HH HH HL HH HL HH HL HH HH LL LL LL LL LL LH '
'HH HL LH LH LH LH LH LH HL LL HL LL HH HL LH '
'LL HH HL LL LH HL HL HL HL HH HH HL HL HH LL '
'LL LH HL HL LL HL LL HL HL HL HL LL').split()

# Ordinal through which each local reading applies, extra teaching references
GROUPS=[
(5,'51','Определение на росте'), (7,'52','Снижение, иная первая часть слова'),
(9,'52','Повтор на снижении'), (13,'51','Возврат к росту'), (17,'67','Продолжение вверх'),
(19,'68','Обновление минимума'), (20,'67','Сравнение с ростом'),
(21,'68','Условие'), (22,'48','Следующая опора'), (23,'64','Отрицание требования целой свечи'),
(24,'62','Прежняя опора'), (26,'67','Постановка уровня'), (28,'48','Минимум'),
(30,'62','Условие слома'), (32,'52','Названия при снижении'), (34,'64,67','Вопрос и его повтор'),
(35,'63','Другой пример'), (36,'63','Прежняя опора'), (37,'66','Первое название до поправки'),
(38,'66','Поправка к названию минимума'), (39,'66,68','Коррекция перед продолжением вниз'),
(41,'48','Пример'), (42,'48','Возможный поспешный выбор'), (43,'48','Минимум участка'),
(44,'48','Заготовка подписи'), (47,'47','Разметка максимума'), (49,'51','Две метки'),
(53,'51','Примеры роста'), (54,'47','Возврат к примеру роста'), (56,'50','Встречное движение'),
(57,'50','Цвет и формирование LL'), (59,'68','Опора и тест'), (60,'49','Текущая вершина'),
(62,'51','Сравнение с прошлым ростом'), (63,'49','Возврат к снижению'),
(64,'63','Перенос ориентира'), (65,'63','Вопрос о CONF'), (66,'63','Ответ о BOS'),
(67,'63','Проверить направление по речи'), (68,'63','Сбитая фраза, не достраивать'),
(72,'48,50','Первое прочтение вопроса о появлении'), (74,'52','Запрет до слома при снижении'),
(76,'52','Допустимые при снижении'), (78,'51','Допустимые при росте'),
(80,'51','Исключённые при росте'), (83,'62','Вопрос об исключении'), (84,'62','Ответ об исключении'),
(86,'51','Рисунок к вопросу'), (87,'48','Итог слышен после конца субтитра, с поправкой'),
(88,'48','Вопрос о названии'), (89,'67','Новый максимум в примере'),
(90,'68','Краткое упоминание, без входа'), (94,'59','Перечень в вопросе с повтором'),
(95,'59','Пример края свечи'), (97,'48,50','Уточнение вопроса о влиянии'),
(98,'48,50','Повтор с обрывом'), (100,'48,50','Отрицание и указание'),
(102,'48,50','Повтор, ответ до №1940')]
POINT={'HH':47,'HL':48,'LH':49,'LL':50}

def load_tsv(name,expected):
    raw=(ROOT/name).read_bytes()
    require(sha(raw)==expected,name)
    return list(csv.reader(io.StringIO(raw.decode()),delimiter='\t'))[1:]

def build(sub,pcm):
    hits,cues=extract(sub)
    require(len(hits)==len(HEARD)==102 and len(cues)==2324,'count')
    require([i for i,j,*_ in hits if i!=j]==[683,814,1558,1748,1813],'split names')
    direct=load_tsv('lesson.tsv','047a2441c9cfdcf1b4737f9cbc2ee470b667c81d3190400272ff3236fa59df21')
    clips=load_tsv('clip-audio.tsv','27887628d7b213da782b536ded5053632eb088fe1dcc089422a99396e1084e6c')
    require(len(clips)==35 and len(direct)==len(cues),'index')
    require([(i,r) for i,_,_,r in cues if not any(h[0]<=i<=h[1] for h in hits)
             and re.search(r'(?i)\b(?:hover|higher|lower|lover|хавер|ловер|хай|лоу?|high|low)\b',' '.join(r))]==[],'unpaired')
    result=[['id','SRT_с','по','текст_через_стык','по_написанию','на_слух_00','роль','связи_для_сверки',
             'раньше_прямо','окно_с_мс','до_мс','клип_E_целиком','PCM_SHA256']]
    for k,((i,j,word,label,start,end),heard) in enumerate(zip(hits,HEARD),1):
        _,extra,role=next(v for v in GROUPS if k<=v[0])
        cards=sorted({POINT[heard],*map(int,extra.split(','))})
        prior=set()
        for n in range(i,j+1):
            row=direct[n-1]
            require(tuple(map(int,row[:3]))==cues[n-1][:3],'cue address')
            for cell in row[4:7]:
                if cell!='-':
                    prior.update(map(int,cell.split(',')))
        if i==1800:
            require(end==5438750 and cues[i][1]==5444010,'repair gap')
            end=cues[i][1]
        parts=[r[0] for r in clips if int(r[1])<=start<end<=int(r[2])]
        result.append([k,i,j,word.replace('/','↵'),label,heard,role,','.join(map(str,cards)),
                       ','.join(map(str,sorted(prior))) or '-',start,end,','.join(parts) or '-',
                       sha(pcm[start*32:end*32])])
    rows=result[1:]
    require([(r[1],r[4],r[5]) for r in rows if r[4]!=r[5]]==
            [(705,'HL','LL'),(708,'HH','LH'),(1645,'LH','HH'),(1647,'LL','HL')],'divergence')
    require([r[5] for r in rows if r[1]==1868]==['LL','LH','HL','HL'],'repeat')
    require([r[5] for r in rows if r[1]==1174]==['HL','LL'],'repair')
    require(sum(r[11]!='-' for r in rows)==11 and rows[86][11]=='-','clip limits')
    require(not any(int(r[1])<5442010 and int(r[2])>5438750 for r in clips),'gap vs E')
    require({int(r[0]):int(r[1]) for r in clips}[1801]==5442010,'E1801')
    print('mentions',len(rows),'distinct starts',len({r[1] for r in rows}),
          'unique cues incl split ends',len({n for r in rows for n in range(r[1],r[2]+1)}))
    print('outside three direct columns',sum(r[8]=='-' for r in rows),len({r[1] for r in rows if r[8]=='-'}))
    print('same totals',[(v,sum(r[4]==v for r in rows),sum(r[5]==v for r in rows)) for v in POINT])
    require([r[1] for r in rows if r[8]=='-']==[1069,1071,1109,1110,1125,1132,1391,1695,1696,
          1697,1738,1741,1742,1743,1744,1852,1868,1868,1868,1868,1930,1931,1933,1935,1936,1937,1938],
          'links')
    return ('\n'.join('\t'.join(map(str,r)) for r in result)+'\n').encode()

def verify(raw,expected):
    require(raw==expected,'changed names table')

def test(raw):
    lines=raw.splitlines(keepends=True)
    total=0
    for n in range(1,len(lines)):
        for changed in (lines[:n]+lines[n+1:],lines[:n]+[lines[n],lines[n]]+lines[n+1:],
                        lines[:n]+[lines[n][:-2]+b'X\n']+lines[n+1:]):
            try: verify(b''.join(changed),raw)
            except ValueError: total+=1
            else: raise AssertionError(n)
    print('rejected table changes',total)
    rows=[line.decode().split('\t') for line in lines]
    before=sorted(r[5] for r in rows[1:])
    for i,j in ((6,62),(7,61)):
        rows[i][5],rows[j][5]=rows[j][5],rows[i][5]
    require(before==sorted(r[5] for r in rows[1:]) and all(r[5]==r[4] for r in rows[1:]),'compensation')
    fake=''.join('\t'.join(r) for r in rows).encode()
    try: verify(fake,raw)
    except ValueError: print('balanced name swaps rejected')
    else: raise AssertionError('swapped names')

if __name__=='__main__':
    with ZipFile(sys.argv[1]) as z:
        pcm=master(z)
    sub=(ROOT/'../../../курс-транскрипции/1. Лекція Структура ринку.srt').read_bytes()
    raw=build(sub,pcm)
    test(raw)
    path=ROOT/'names.tsv'
    if sys.argv[2:]==['--create']:
        with path.open('xb') as out: out.write(raw)
    verify(path.read_bytes(),raw)
    print('names.tsv',sha(raw))
