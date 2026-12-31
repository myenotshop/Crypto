"""Local-only evidence. Never change either transcript or a previous result."""
from collections import Counter
from pathlib import Path
import bisect, hashlib, html, json, math, re, statistics, time, unicodedata

def fill(rows,selected):
    # Work in source timestamps, not inferred frame rate. Leave existing picks intact.
    covered={math.floor(rows[i][0]) for i in selected}
    best={}
    for i,(t,d) in enumerate(rows):
        k=math.floor(t)
        if k<0 or k in covered:continue
        rank=(d,-abs(t-k-.5),-i)
        if k not in best or rank>best[k]:best[k]=rank
    selected.update(-v[2] for v in best.values())

def coverage(rows,indices,duration):
    bins={math.floor(rows[i][0]) for i in indices if rows[i][0]>=0}
    stop=max(math.ceil(duration),max(bins,default=-1)+1)
    gaps=[];prev=-1
    for k in sorted(bins)+[stop]:
        if k>prev+1:gaps.append([prev+1,k])
        prev=k
    return dict(total=stop,covered=len(bins),missing_seconds=gaps)

def words(text):
    return re.findall(r"\w+(?:'\w+)*",unicodedata.normalize('NFC',text).casefold().replace('’',"'").replace('ʼ',"'"))

def compare(a,b):
    # Unique word triples in both sources, longest ordered subsequence.
    # Group by anchors so split/merged captions do not shift every later cue.
    def flatten(rows):
        return [(w,j) for j,r in enumerate(rows) for w in words(r['text'])]
    x,y=flatten(a),flatten(b)
    def unique(z):
        d={}
        for i in range(len(z)-2):
            key=tuple(w for w,j in z[i:i+3])
            d[key]=None if key in d else i
        return d
    u,v=unique(x),unique(y)
    tails=[];nodes=[]
    for k,i in u.items():
        j=v.get(k)
        if i is None or j is None:continue
        p=bisect.bisect_left(tails,j)
        node=(i,j,nodes[p-1] if p else None)
        if p==len(tails):tails.append(j);nodes.append(node)
        else:tails[p]=j;nodes[p]=node
    pairs=[]
    node=nodes[-1] if nodes else None
    while node:
        i,j,node=node
        pairs.append((i,j))
    def region(z,lo,hi):
        if lo>=hi:return []
        return [z[lo][1]+1,z[hi-1][1]+1]
    i=j=0;diff=[]
    for p,q in list(reversed(pairs))+[(len(x),len(y))]:
        if p<i or q<j:continue
        if [w for w,_ in x[i:p]]!=[w for w,_ in y[j:q]]:
            diff.append([region(x,i,p),region(y,j,q)])
        i,j=p+3,q+3
    def keys(rows):return [tuple(words(r['text'])) for r in rows]
    ka,kb=keys(a),keys(b)
    ca,cb=Counter(ka),Counter(kb)
    other={k:r for k,r in zip(kb,b) if k and cb[k]==1}
    times=[[r['number'],other[k]['number'],other[k]['start_ms']-r['start_ms'],other[k]['end_ms']-r['end_ms']]
        for k,r in zip(ka,a) if ca[k]==1 and k in other]
    return dict(words=[len(x),len(y)],differences=diff,times=times,
        median_abs_start_ms=statistics.median(abs(t[2]) for t in times) if times else None)

def voice(src,home,cache,digest,srt,cues,note,audio):
    from engine import linked,fingerprint,normalized,watch,auto_subs,dump,write,IntakeError
    from os import getenv
    if not audio or not cues or note.startswith('Whisper'):
        return None,'Нет двух расшифровок для сравнения'
    text=cache/'check45.srt';info=cache/'check45.json'
    def saved():
        if linked(text) or linked(info) or not text.is_file() or not info.is_file():return None
        try:
            record=json.loads(info.read_bytes())
            if record['movie']!=digest or record['model']!=auto_subs.DIGEST:return None
            raw=text.read_bytes()
            if hashlib.sha256(raw).hexdigest()==record['sha']:return raw
        except (ValueError,KeyError,TypeError,OSError):pass
    raw=saved()
    seconds=None
    if raw is not None:
        seconds=json.loads(info.read_bytes()).get('seconds')
        if type(seconds) not in (float,int) or not math.isfinite(seconds) or seconds<0:seconds=None
    if raw is None:
        # Legacy cache is bound to the same movie and subtitle bytes.
        old=cache/'whisper.srt';pin=cache/'whisper.json'
        try:
            if not linked(old) and not linked(pin) and old.is_file() and pin.is_file():
                tag=json.loads(pin.read_bytes())
                if tag['movie']==digest and tag['sha']==fingerprint(old):
                    previous=old.read_bytes()
                    if hashlib.sha256(previous).hexdigest()==tag['sha']:
                        normalized(previous)
                        raw=previous
        except (OSError,TypeError,ValueError,KeyError,IntakeError):pass
    if raw is None:
        if getenv('ENOT_COMPARE_VOICE')!='1':
            return None,'Второе распознавание не запрашивалось'
        watch.stage('Независимая расшифровка Whisper на этом ПК')
        try:
            start=time.monotonic()
            path,meta=auto_subs.create(src,home)
            raw=path.read_bytes()
            check=hashlib.sha256(raw).hexdigest()
            if check!=meta['caption_sha256'] or fingerprint(src)!=digest or meta['model_sha256']!=auto_subs.DIGEST:
                raise IntakeError('Исходник или результат распознавания изменился')
            normalized(raw)
            write(text,raw)
            seconds=round(time.monotonic()-start,2)
            dump(info,dict(movie=digest,sha=check,model=auto_subs.DIGEST,seconds=seconds))
        except (OSError,IntakeError,ValueError) as e:
            return None,'Нет независимой сверки · '+str(e)[:180]
    other,rows=normalized(raw)
    if other==srt:return None,'Файлы совпали. Независимость двух текстов не подтверждена'
    result=compare(cues,rows)
    result.update(sha=hashlib.sha256(raw).hexdigest(),rows=rows,seconds=seconds)
    return result,'Сравнение с локальным Whisper'

def report(meta):
    c=meta['coverage']
    out=[f"<p><strong>Секунды с кадром · {c['covered']} из {c['total']}</strong>. Это подборка. Полнота речи и движений не подтверждена.</p>"]
    if c['missing_seconds']:
        out.append('<details><summary>Промежутки без кадра, с (правая граница исключена)</summary>'+', '.join(f'{lo}–{hi}' for lo,hi in c['missing_seconds'])+'</details>')
    out.append('<p>'+html.escape(meta['voice_status'])+'</p>')
    r=meta['comparison']
    if r:
        duration='время не записано' if r['seconds'] is None else f"{r['seconds']} с"
        out.append(f"<p>Распознавание Whisper · {duration}. Слов в исходном тексте и Whisper · {r['words'][0]} и {r['words'][1]}. Участков для проверки · {len(r['differences'])}.</p>")
        if r['times']:
            out.append(f"<p>Полностью совпавших уникальных реплик после нормализации · {len(r['times'])}. Медиана расхождения начала · {r['median_abs_start_ms']} мс.</p>")
        else:out.append('<p>Недостаточно одинаковых реплик для сравнения времени.</p>')
        def show(rows,span):
            if not span:return '—'
            return '<br>'.join(html.escape(row['stamp']+' '+row['text']) for row in rows[span[0]-1:span[1]])
        out.append('<details><summary>Сверить текст и время. Отличие не определяет, кто прав.</summary>')
        for a,b in r['differences']:
            out.append('<article><b>Исходник</b> '+show(meta['cues'],a)+'<br><b>Whisper</b> '+show(r['rows'],b)+'</article>')
        out.append('</details><details><summary>Разница начала и конца в мс, Whisper минус исходник</summary>')
        for a,b,x,y in r['times']:out.append(f'<p>№{a} ↔ №{b} · {x:+} / {y:+}</p>')
        out.append('</details>')
    return ''.join(out)

def reuse(cache,out,source,digest,cues,indices,rows):
    """Copy only first-party 4.5 PNGs with the same source, timeline and cue geometry."""
    from engine import linked, get_ready, fingerprint,pic,LAYOUT,watch
    if not cues:return False
    def geometry(lines):return [(r['number'],r['start_ms'],r['end_ms'],r['frame']) for r in lines]
    expected=geometry(cues)
    for old in cache.iterdir():
        if not re.fullmatch('[0-9a-f]{18}',old.name) or linked(old) or not old.is_dir():continue
        try:
            def raw(name):
                p=old/name
                if linked(p) or not p.is_file():raise ValueError()
                return p.read_bytes()
            meta=json.loads(raw('lesson.json'))
            if meta.get('layout')!=LAYOUT or meta['source_sha256']!=digest or meta['source_name']!=source.name:continue
            if meta['count']!=len(rows) or geometry(meta['cues'])!=expected:continue
            if meta['picks']!=[dict(i=i,t=rows[i][0],change=rows[i][1]) for i in indices]:continue
            key=hashlib.sha256((LAYOUT+digest+source.name).encode()+raw('subtitles.srt')+meta['voice_key'].encode()).hexdigest()
            if key[:18]!=old.name or meta['key']!=key:continue
            receipt=raw('receipt.json')
            if get_ready(old,key)!=meta or receipt!=raw('receipt.json'):continue
            hashes=json.loads(receipt)['hashes']
            if fingerprint(cache/'timeline.csv')!=hashes['timeline.csv']:continue
        except (OSError,ValueError,AttributeError,KeyError,TypeError):continue
        watch.stage('Проверка и копирование готовых кадров',0,len(indices))
        for n,i in enumerate(indices,1):
            name=pic(i)
            data=raw(name)
            if hashlib.sha256(data).hexdigest()!=hashes[name]:raise ValueError('Изменён сохранённый кадр')
            (out/name).write_bytes(data)
            if n%128==0:watch.stage('Проверка и копирование готовых кадров',n,len(indices))
        watch.emit('log','Повторно использованы проверенные PNG при прежних метках времени')
        return True
    return False
