"""Reproduce the teaching notes against the exact original lesson. No student data."""
import sys
from collections import Counter,defaultdict
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/name) for name in ('school83','gaps52')]
from reconcile import read_additions,sections,fixed,require,sha,serial
from gaps import parse
digest='102dd2a22eaefe6e4c097f778ace832e859eee5072ef45f3655324db87dc76c8'
def parse_review(raw,ids):
    entries=read_additions(raw.decode().splitlines(),ids)
    require(list(entries)==sorted(ids),'ordering')
    require(sha(raw)==digest,'unreviewed change')
    return entries

def run(root):
    data=(root/'курс-транскрипции/1. Лекція Структура ринку.srt').read_bytes()
    require(sha(data)=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','srt')
    cues=parse(data)
    fixed('scenes.txt','44d01de9d25050ddb6f067227c3fde590cc2df90712fcd1d03dd820e5e359338')
    cards,prev,_=sections()
    ids=set(prev)
    require(len(ids)==74,'themes')
    carried=read_additions(fixed('../school83/links.txt','0699c883d0c99159b631998e3ec6b62443adf3b24c097d2f2086d7319dd93f47'),set(range(1,90))-ids)
    raw=(here/'focus.txt').read_bytes()
    fresh=parse_review(raw,ids)
    rows=raw.splitlines(True)
    tests=[b''.join(rows[1:]),raw+rows[0],rows[1]+rows[0]+b''.join(rows[2:]),
           raw.replace(b'230-235',b'230-2500'),raw.replace(b'230-235',b'231-235'),
           raw.replace('|тема|'.encode(),'|правило|'.encode()),raw.replace(b'|-|',b'|457-458|')]
    for bad in tests:
        try:parse_review(bad,ids)
        except ValueError:pass
        else:raise ValueError('negative control failed')
    print('rejected deletion, duplicate, swapped cards, range overflow, shifted cue, false upgrade, fabricated link')
    full=carried|fresh
    print('new',len(fresh),dict(Counter(e[0] for e in fresh.values())))
    print('total',len(full),dict(Counter(e[0] for e in full.values())))
    inv=fixed('../school83/inverse.tsv','a25d00f6ff751a609d4fda12d197fb4ea0cc06183ee99789f79e4af8a70c7349')[1:]
    times=fixed('../school79/timeline.tsv','c4e760c1bd80d0a15c6a98a71f5d4e3028db99707818046445bbd218b4b91a65')[1:]
    require(len(cues)==len(times)==len(inv)==2324,'coverage')
    md=['# Как соотносятся методичка и расшифровка Л1','',
        '[Как читать оценки](README.md) · [Указатель по репликам](addresses.tsv) · [Разбор 15 прежних пропусков](../school83/README.md)','',
        'Нажми на название для перехода к полной письменной карточке. Номера справа относятся к SRT. Слово «правило» отмечает совпадение указанной мысли. Допуск к упражнениям закрыт.','']
    refs=defaultdict(list)
    for i,(ln,title) in enumerate(cards,1):
        cat,spans,msg,limit=full[i]
        if i in (1,21,31,46,61,77,88):
            md.extend(['## '+title[:4],'','| № | Карточка | Связь и реплики | Что совпадает или остаётся в тексте | Ограничение |','|---|---|---|---|---|'])
        for a,b in spans:
            for k in range(a,b+1):refs[k].append(i)
        loc=', '.join(str(a) if a==b else f'{a}–{b}' for a,b in spans)
        md.append(f'| {i} | [{title}](../school74/cards.md?plain=1#L{ln}) | {cat} {loc} | {msg} | {limit} |')
        if i in (20,30,45,60,76,87,89):md.append('')
    out=[['SRT','с_мс','до_мс','заметка','карточки_84']]
    for k,(v,t) in enumerate(zip(inv,times),1):
        n,_,note,*_=v.split('\t')
        j,s,e,note0,*_=t.split('\t')
        require(n==j==str(k) and note==note0 and (int(s),int(e))==(cues[k]['start_ms'],cues[k]['end_ms']),'address')
        out.append([k,s,e,note,','.join(map(str,refs.get(k,[]))) or '-'])
    print('SRT',len(cues),'specific refs',len(refs),'outside focused excerpts',2324-len(refs))
    print('no equivalent selected',[i for i in sorted(full) if not full[i][1]])
    return {'index.md':'\n'.join(md),'addresses.tsv':serial(out)}
if __name__=='__main__':
    require(len(sys.argv)==3 and sys.argv[2] in ('build','check'),'verify.py ROOT build|check')
    for name,content in run(Path(sys.argv[1])).items():
        if sys.argv[2]=='build':(here/name).write_bytes(content.encode())
        require((here/name).read_bytes()==content.encode(),name)
