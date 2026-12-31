"""Л1, преподавательская проверка Г68. Только чтение. Печатает две таблицы."""
from pathlib import Path
from tempfile import TemporaryDirectory
from sys import argv
import re
from hearing_103ya10 import HERE, check, sha, material, read_clip, merge, table
from check_transfer_103ya15 import DIGEST, ms

# Номера исходных SRT, не номера в рабочей версии. Наблюдения одной стороны.
OBS = [
    (186,188,524200,533470,'период','дополнить','Пять минут в чужой стратегии. №188 после «п’ять хвилин» слышу «таймфрейм». В №186 есть заминка и «ну типу», в №187 ближе к «позицій».'),
    (340,340,965000,975300,'повтор','дополнить','«куди, куди ціна». Один ориентир, самоповтор.'),
    (621,621,2021000,2034300,'отклик','дополнить','В начале слышу «мгм», затем пауза и «так, секунду, будь ласка». Не ответ на предложение.'),
    (823,824,2681650,2694600,'длительность','оставить','Примерно пять минут объяснял процесс. Не период CONF.'),
    (992,993,3150480,3159410,'период','оставить','«на годинку або п’ятнадцять ем». Выбор.'),
    (999,1000,3164300,3175660,'период','дополнить','«але лонг цей я не буду шукати на денному таймфреймі». Сохранить «цей» и отрицание. В этом примере ищет на M15.'),
    (1006,1006,3181380,3191200,'период','оставить','Два упоминания одного периода. Переход на 15 и поиск местного слома на нём.'),
    (1016,1019,3214050,3223600,'период','исправить','№1016 перед «ми можем» слышу «от да». №1017 и 1019 слышу «п’ятнадцяти хвилинах». Между ними «одні, одні шорти», в первом слове окончание менее отчётливо.'),
    (1020,1021,3223700,3231800,'период','исправить','Сохранить «а не», незавершённое «п’ятнадцятихвилин…», заминку и «п’ятнадцятихвилинний злам». Конец проверить вместе с паузой.'),
    (1051,1052,3322380,3332800,'длительность','дополнить','В №1051 после «уважно» слышу «просто». Просит слушать эти 15 минут.'),
    (1547,1548,4661800,4669970,'период','дополнить','«можна було переходити на п’ятнадцять ем те еф», затем «там», обрыв и «на годинний те еф». Не доказывает переключения.'),
    (1960,1960,5853660,5868050,'момент','оставить','Текущий момент стрима, не M1.')
]
PAT = re.compile(r'\b(?:хвил\w*|вилин\w*|минут\w*|\d+\s*[мm](?:тф)?|[мm]\d+|п.ятна\w*|15)\b',re.I)
EXPECTED = {187,188,824,993,1000,1006,1017,1019,1021,1052,1547,1960}
OLD = '40f0f73ec2629b9c1c67c3cac2ffd95e61b04513714aa398ff58427cbad2279c'


def source(root):
    def get(path):
        s = (root/'tools/hq15'/path).read_text(encoding='utf8')
        check(sha(s.encode()) == DIGEST[path], path)
        return s
    def rows(path):
        return [l.split('\t') for l in get(path).splitlines()[1:]]
    raw = (root/'курс-транскрипции'/'1. Лекція Структура ринку.srt').read_text(encoding='utf8')
    check(sha(raw.encode()) == '1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
    cues = raw.strip().split('\n\n')
    work = get('speech68/L1-work.srt').strip().split('\n\n')
    txt = get('speech68/L1-work.txt').splitlines()[2:]
    lesson = rows('school103/lesson.tsv')
    mapping = rows('speech68/map.tsv')
    journal = {int(r[2]) for r in rows('speech68/corrections.tsv')}
    check(len(cues)==len(lesson)==2324 and len(mapping)==len(txt)==len(work)==2338,'count')
    ids, notes, allhits = {}, {}, set()
    for i,(m,b,line) in enumerate(zip(mapping,work,txt),1):
        label, time, text = b.split('\n')
        check(label==m[0]==str(i) and line.split('] ',1)[1]==text,'working text')
        if m[1].startswith('после '):
            check(not PAT.search(text),'insertion')
            continue
        n = int(m[1])
        c, original, *words = cues[n-1].split('\n')
        check(n==len(ids)+1 and c==m[1] and original==time,'match')
        check([str(ms(t)) for t in time.split(' --> ')]==m[2:4]==lesson[n-1][1:3],'time')
        if PAT.search(text) or PAT.search(' '.join(words)):
            allhits.add(n)
        ids[n] = i
        notes[n] = (m[4],text,' '.join(words))
    check(allhits==EXPECTED and len(ids)==2324,'selection')
    targets = [n for a,b,*_ in OBS for n in range(a,b+1)]
    check(len(targets)==len(set(targets)) and EXPECTED <= set(targets),'coverage')
    for n in targets:
        marker, text, orig = notes[n]
        check(n not in journal and marker=='-' and text==orig, 'already changed')
    return ids,lesson,notes


def run(root,archive):
    ids,lesson,_ = source(root)
    check(sha((HERE/'windows-103ya16.tsv').read_bytes())==OLD,'base')
    old = [(int(a),int(b)) for _,a,b,_ in table('windows-103ya16')]
    out = ['от_№\tдо_№\tот_раб\tдо_раб\tслух_с_мс\tдо_искл_мс\tсмысл\tГ68\tкарточки\t103Я16\tPCM_SHA256\tзаметка_первой_стороны']
    with TemporaryDirectory() as d:
        f = Path(d)/'audio.flac'
        f.write_bytes(material(archive))
        for a,b,x,y,kind,status,note in OBS:
            check(x<=int(lesson[a-1][1]) and y>=int(lesson[b-1][2]),'cut')
            cards = {int(v) for r in lesson[a-1:b] for col in r[4:7] for v in col.split(',') if v!='-'}
            prior = sum(max(0,min(hi,y*16)-max(lo,x*16)) for lo,hi in old)
            flag = 'полно' if prior==(y-x)*16 else ('часть' if prior else 'вне')
            out.append('\t'.join(map(str,[a,b,ids[a],ids[b],x,y,kind,status,
                ','.join(map(str,sorted(cards))) or '-',flag,sha(read_clip(f,x,y)),note])))
    new = merge(old+[(16*x,16*y) for a,b,x,y,*_ in OBS])
    new = merge(new + [(b,c) for (_,b),(c,_) in zip(new,new[1:]) if 0<c-b<=8000])
    check(all(any(l<=a<b<=r for l,r in new) for a,b in old),'lost interval')
    print('\n'.join(out))
    print('номер\tот_отсчёта\tдо_искл\tчастота_Гц')
    for n,(a,b) in enumerate(new,1):
        print(n,a,b,16000,sep='\t')


if __name__=='__main__':
    run(Path(argv[1]),argv[2])
