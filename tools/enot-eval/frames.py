"""Read a frozen git tree once. Match whole-second screenshots to all overlapping cues."""
import argparse, hashlib, re, subprocess, sys
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "video_lab"))
from speech import parse

BASE = 'https://github.com/myenotshop/Crypto/blob/'
CAP = 'курс-транскрипции/'
PIC = 'курс-кадры/'


def window(name):
    m = re.fullmatch(r'(\d{2,})-([0-5]\d)-([0-5]\d)(?:_\d+)?\.jpe?g', name, re.I)
    if not m:
        raise ValueError(name)
    h, minute, sec = map(int, m.groups())
    return ((h*60 + minute)*60 + sec)*1000


def link(rows, t):
    # Source PowerShell truncates to whole seconds, including suffix variants.
    return [r['number'] for r in rows if r['start_ms'] < t+1000 and r['end_ms'] > t]


def order(path):
    return tuple(map(int, re.findall(r'\d+',path.split(' ')[0])))


def build(head, files, read):
    if not re.fullmatch('[0-9a-f]{40}', head):
        raise ValueError('revision')
    sheets = {}
    for path in files:
        if path.startswith(PIC) and path.lower().endswith(('.jpg','.jpeg')):
            _,title,name = path.split('/')
            sheets.setdefault(title, []).append(name)
    url = BASE + head + '/'
    out = ['# Кадры и реплики курса', '',
           '**Для поиска по времени.** Смысловая связь требует отдельной проверки, в том числе с более ранними и поздними эпизодами. Выберите время, чтобы открыть оригинальный кадр. Номер справа открывает соответствующий отрывок SRT. В имени снимка секунды округлены вниз, поэтому указаны все реплики, пересекающие эту секунду. Суффикс различает снимки внутри секунды. Пауза означает, что эту секунду не покрывают субтитры. Речь в записи при этом возможна.', '',
           'Указатель относится к доступным снимкам. По нему нельзя судить о полноте просмотра, обучении или согласии участников. В этом срезе первый урок исключён.', '']
    matched = multi = count = cues = 0
    for title in sorted(sheets,key=order):
        path = CAP + title + '.srt'
        raw = read(path)
        if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=files[path]:
            raise ValueError('Версия субтитров изменилась')
        rows = parse(raw,'.srt')
        starts = [i+1 for i,l in enumerate(raw.decode('utf-8-sig').split('\n')) if '-->' in l]
        if len(starts)!=len(rows):
            raise ValueError('Не совпали номера строк')
        cues += len(rows)
        out += ['## '+title, '', '| Кадр | Реплики в эту секунду |','|---|---|']
        for name in sorted(sheets[title],key=lambda n:(window(n),order(n))):
            count+=1
            ids = link(rows,window(name))
            matched += bool(ids)
            multi += int(len(ids)>1)
            path_img=PIC+title+'/'+name
            label=name.split('.')[0].replace('-',':').replace('_',' · ')
            refs=', '.join(f'[№{n}]({url}{quote(path)}#L{starts[n-1]}-L{starts[n-1]+1})' for n in ids)
            out.append(f'| [{label}]({url}{quote(path_img)}) | {refs or "Пауза в SRT"} |')
        out.append('')
    remaining=[p[len(CAP):-4] for p in files if p.startswith(CAP) and p.endswith('.srt') and p[len(CAP):-4] not in sheets]
    out[2:2]=[f'Уроков со снимками — {len(sheets)}. В их субтитрах {cues} реплик. Снимков — {count}, с пересечением по времени — {matched}, из них с несколькими репликами — {multi}.','']
    if remaining:
        out+=['## Есть SRT, в папке курса нет снимков','']+['- '+s for s in sorted(remaining,key=order)]+['']
    return '\n'.join(out)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ref',default='HEAD')
    args=parser.parse_args()
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=HERE.parents[2])
    commit=git('rev-parse','--verify','--end-of-options',args.ref+'^{commit}').decode().strip()
    files={}
    for line in git('ls-tree','-rz',commit,'--',CAP,PIC).split(b'\0'):
        if not line:continue
        meta,path=line.decode().split('\t',1)
        mode,typ,sha=meta.split()
        if mode in ('100644','100755') and not path.split('/')[1].startswith('1. '):
            files[path]=sha
    # Read only the exact matching subtitle blobs, in a single git process.
    paths=sorted({CAP+p.split('/')[1]+'.srt' for p in files
                  if p.startswith(PIC) and p.lower().endswith(('.jpg','.jpeg'))})
    from io import BytesIO
    query=''.join(files[p]+'\n' for p in paths).encode('ascii')
    stream=BytesIO(subprocess.check_output(['git','cat-file','--batch'],
                                           input=query,cwd=HERE.parents[2]))
    contents={}
    for path in paths:
        oid,kind,length=stream.readline().decode('ascii').split()
        if kind!='blob' or oid!=files[path]:
            raise ValueError('Неверный объект Git')
        contents[path]=stream.read(int(length))
        if stream.read(1)!=b'\n':
            raise ValueError('Данные неполны')
    if stream.read(1):
        raise ValueError('Непредвиденный объект')
    result=build(commit,files,contents.__getitem__)
    sys.stdout.buffer.write(result.encode('utf8'))


if __name__=='__main__':main()
