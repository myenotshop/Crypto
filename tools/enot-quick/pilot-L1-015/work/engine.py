"""Single source, time-indexed RGB change scores, aligned lesson evidence."""
import bisect,contextlib,hashlib,html,json,math,os,re,shutil,subprocess,tempfile,time,zipfile
import watch
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from pathlib import Path
from media import IntakeError,LIMITS,local_path,fingerprint
from speech import parse
import auto_subs
import course_srt

EXT={".mkv",".mp4",".webm"}
VERSION="L1us1"
LAYOUT="L1-15edges-v102"
def linked(p):return p.is_symlink() or p.is_junction()

def directory(home, name):
    dest=home/name
    dest.mkdir(exist_ok=True)
    if linked(dest) or dest.resolve().parent != home or not dest.is_dir():
        raise IntakeError("Проверьте локальную папку " + name)
    return dest


def write(path, raw):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        try:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)


def dump(path, data):
    write(path,json.dumps(data,ensure_ascii=False,indent=1).encode("utf8"))


@contextlib.contextmanager
def locked(base):
    # OS lock is released on exit, including a power failure.
    lock=base/"queue.lock"
    if linked(lock):
        raise IntakeError("Некорректный файл блокировки.")
    with lock.open("a+b") as f:
        if not f.tell():
            f.write(b"0")
            f.flush()
        f.seek(0)
        try:
            if os.name=="nt":
                import msvcrt
                msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(f,fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            raise IntakeError("Одна очередь уже запущена. Дождитесь её окончания.") from e
        yield


def stamp(s):
    v=max(0,round(s*1000))
    return f"{v//3600000:02}:{v//60000%60:02}:{v//1000%60:02},{v%1000:03}"

def probe(src):
    try:
        res=subprocess.run(['ffprobe','-v','error',*LIMITS,'-show_entries',
            'stream=codec_type,codec_name,index,nb_frames,avg_frame_rate,width,height:stream_disposition=attached_pic,default,forced:stream_tags=language:format=duration',
            '-of','json',str(src)],stdin=subprocess.DEVNULL,capture_output=True,check=True,timeout=90)
        info=json.loads(res.stdout)
        video=[x for x in info["streams"] if x["codec_type"]=="video" and not x.get("disposition",{}).get("attached_pic")]
        if len(video)!=1:raise IntakeError("Нужна одна видеодорожка.")
        v=video[0]
        v['subtitles']=[x for x in info['streams'] if x.get('codec_type')=='subtitle']
        duration=float(info.get("format",{}).get("duration") or 0)
        if v['width']*v['height']>4096*2160:raise IntakeError("Слишком большое разрешение видео.")
        return v,max(0,duration),any(x["codec_type"]=="audio" for x in info["streams"])
    except IntakeError:raise
    except Exception as e:raise IntakeError("Не удалось прочитать дорожки видео.") from e

def normalized(raw):
    if len(raw)>16*1024*1024:raise IntakeError("Слишком большой файл субтитров.")
    data=raw.decode('utf-8-sig').strip().replace('\r\n','\n').replace('\r','\n')
    data=re.sub(r'(?m)^([0-9]+:[0-9]{2}:[0-9]{2})[.](\d{3}) --> ([0-9]+:[0-9]{2}:[0-9]{2})[.](\d{3})$',r'\1,\2 --> \3,\4',data)
    text=(data+'\n\n').encode('utf8')
    try:return text,parse(text,'.srt')
    except ValueError as e:raise IntakeError("Проверьте нумерацию и метки времени SRT в UTF-8.") from e

def captions(src,home,video_hash,duration,audio,cache,catalog=None,tracks=()):
    def announce(text,rows,note):
        print(note,'· реплик',len(rows),'· последняя метка',stamp(max(x['end_ms'] for x in rows)/1000),flush=True)
        return text,rows,note
    side=course_srt.sidecar(src)
    if side is None:
        alternatives=[p for p in src.parent.iterdir() if re.fullmatch(re.escape(src.stem)+r'\.enot(?:-\d+)?',p.stem,re.I) and p.suffix.lower()=='.srt' and p.is_file()]
        if len(alternatives)==1:side=alternatives[0]
        elif len(alternatives)>1:raise IntakeError("Несколько субтитров .enot. Дайте нужному SRT такое же имя, как у видео.")
    if side is not None:
        if not course_srt.readable(side):raise IntakeError('Проверьте файл SRT рядом с видео.')
        raw=side.read_bytes()
        note='SRT рядом с видео · '+side.name
    else:
        print('Проверяю папку курса'+(' и закрытый GitHub…' if catalog is not None else '…'),flush=True)
        ready=course_srt.lookup(src,cache,video_hash,duration,catalog,normalized,write,dump)
        if ready:return announce(*ready)
        ready=course_srt.embedded(src,tracks,duration,normalized)
        if ready:return announce(*ready)
        raw=None
        try:
            blob,info=cache/'whisper.srt',cache/'whisper.json'
            if course_srt.readable(blob) and course_srt.readable(info):
                pin=json.loads(info.read_bytes())
                if pin.get('movie')==video_hash and pin.get('sha')==fingerprint(blob):
                    raw=blob.read_bytes()
                    note='Whisper · сохранённый результат'
        except (OSError,ValueError,AttributeError):pass
    if raw is None and os.getenv('ENOT_FIRST_TEST')=='1':
        raise IntakeError('Для замера нужна готовая SRT первого урока. Проверьте вход GitHub или папку курс-транскрипции.')
    if raw is None and not audio:return b'',[],'Нет звуковой дорожки'
    if raw is None:
        print('Готовых подходящих субтитров нет. Распознаю речь с помощью Whisper…',flush=True)
        try:p,meta=auto_subs.create(src,home)
        except IntakeError as exc:
            if any(t in str(exc) for t in ('Реплик не найдено','не обнаружил речи')):
                return b'',[],'Речь не обнаружена'
            raise
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=meta['caption_sha256']:raise IntakeError("Изменён SRT.")
        write(cache/'whisper.srt',raw)
        dump(cache/'whisper.json',dict(sha=meta['caption_sha256'],movie=video_hash))
        note="Whisper · основная дорожка"
    text,rows=normalized(raw)
    if duration and max(r['end_ms'] for r in rows)>duration*1000+3500:
        raise IntakeError("Субтитры заканчиваются позже видео. Проверьте соответствие SRT.")
    return announce(text,rows,note)

def command(src,v):
    return ['ffmpeg','-nostdin','-hide_banner','-v','error','-xerror','-y','-copyts','-start_at_zero',
            *LIMITS,'-i',str(src),'-map','0:'+str(v['index']),'-an','-sn','-dn','-filter_threads','3']

class BadOverlap(Exception):
    pass

def save_chunk(pieces,chain,start,rows):
    data=json.dumps(rows,separators=(',',':')).encode('ascii')
    tag=hashlib.sha256(chain+data).hexdigest().encode('ascii')
    write(pieces/f'{start:012d}.part',tag+b'\n'+data)
    return tag

def restore_chunks(pieces,seed):
    chain=seed
    rows=[]
    while True:
        path=pieces/f'{len(rows):012d}.part'
        if not path.is_file() or linked(path) or path.stat().st_size>2000000:break
        try:
            tag,data=path.read_bytes().split(b'\n',1)
            if hashlib.sha256(chain+data).hexdigest().encode('ascii')!=tag:break
            block=[(float(t),float(x)) for t,x in json.loads(data)]
            if not block or any(not math.isfinite(t+x) for t,x in block):break
            if rows and rows[-1][0]>block[0][0]:break
            if any(a[0]>b[0] for a,b in zip(block,block[1:])):break
            chain=tag
            rows.extend(block)
        except (OSError,ValueError,TypeError):break
    return rows,chain

def scan_rest(src,v,duration,work,rows,pieces,chain,segment=None):
    skip=max(0,len(rows)-3)
    prefix=f'trim=start_frame={skip},' if skip else ''
    cmd=command(src,v)
    if segment:
        begin,end,show=segment
        cmd[cmd.index('-i'):cmd.index('-i')]=['-threads','3']+(['-ss',str(begin)] if begin else [])
        cmd[-1]='2'
        if end:prefix=f'trim=end={end},'+prefix
    args=cmd+['-vf',prefix+'settb=AVTB,format=rgb24,scdet,metadata=mode=print:key=lavfi.scd.mafd:file=-:direct=1','-fps_mode','passthrough','-f','null','-']
    number=0
    saved=len(rows)
    expected=saved-skip
    shown=checkpoint=time.monotonic()
    if saved and not segment:
        watch.stage('Анализ кадров',min(rows[-1][0],duration),duration,f'Проверяю стык · сохранено {saved} кадров')
        watch.emit('log',f'Восстанавливаю журнал · уже сохранено кадров {saved}')
    with tempfile.TemporaryFile() as err,subprocess.Popen(args,cwd=work,stdout=subprocess.PIPE,stderr=err,stdin=subprocess.DEVNULL) as p:
        try:
            for line in p.stdout:
                match=re.fullmatch(rb'frame:(\d+)\s+pts:\s*(-?\d+)\s+pts_time:\s*([^\s]+)\s*',line)
                if not match or int(match[1])!=number:raise IntakeError("Нарушен порядок кадров.")
                t=int(match[2])/1000000
                raw=p.stdout.readline().strip()
                if not raw.startswith(b'lavfi.scd.mafd='):raise IntakeError("Нет метрики изменения.")
                change=float(raw.split(b'=')[1])
                number+=1
                if number<=expected:
                    old=rows[skip+number-1]
                    if old[0]!=t or (number>1 and old[1]!=change):raise BadOverlap
                    continue
                if not math.isfinite(t+change) or (rows and t<rows[-1][0]):raise IntakeError("Неверные временные метки видео.")
                rows.append((t,change))
                now=time.monotonic()
                if now-checkpoint>=5 or len(rows)-saved>=12000:
                    chain=save_chunk(pieces,chain,saved,rows[saved:])
                    saved=len(rows)
                    checkpoint=now
                if segment and now-shown>=.75:
                    show(t)
                    shown=now
                elif now-shown>=.75:
                    watch.stage('Анализ кадров',min(t,duration),duration,
                                f'{len(rows)} кадров · {stamp(t)} из {stamp(duration)}')
                    print("Кадров",len(rows),"·",stamp(t),"из",stamp(duration),flush=True)
                    shown=now
            if number<expected:raise BadOverlap
            if p.wait(timeout=30) or not rows:raise IntakeError("FFmpeg не закончил проход по видео. Проверьте файл и наличие фильтра scdet.")
        finally:
            if p.poll() is None:p.kill()
    if not segment and str(v.get('nb_frames','')).isdigit() and int(v["nb_frames"])!=len(rows):
        raise IntakeError("Количество кадров и данные контейнера расходятся.")

def scan_width(duration,v):
    cpu=os.cpu_count() or 2
    if not math.isfinite(duration) or duration<240 or cpu<6:return 1
    return min(4,cpu//3,max(1,int(duration//100)))

def segmented(src,v,duration,work,width):
    # Decode with preroll, compare consecutive RGB scores across each cut.
    # FFmpeg keeps the source time base. No frame or timestamp is resampled.
    bounds=[int(duration*i/width) for i in range(width)]+[duration]
    guard=Lock()
    done=[0.]*width
    def run(i):
        a,b=bounds[i:i+2]
        begin=max(0,a-3)
        end=b if i+1<width else None
        parts=directory(work,f'scan-s{width}-{i}')
        seed=f"{VERSION}:{work.name}:{v['index']}:{begin}:{end}".encode()
        rows,chain=restore_chunks(parts,seed)
        if rows:watch.emit('log','Повторно использованы сегменты видео')
        def show(t):
            with guard:
                done[i]=max(0,min(b,t)-a)
                watch.stage('Анализ кадров',sum(done),duration,f'Участков одновременно · {width}')
        try:
            scan_rest(src,v,duration,work,rows,parts,chain,(begin,end,show))
        except BadOverlap:
            raise IntakeError('Нарушен стык участка.')
        show(b)
        return rows
    with ThreadPoolExecutor(width) as pool:
        tasks=[watch.same_job(pool,run,i) for i in range(width)]
        joined=tasks[0].result()
        for i,task in enumerate(tasks[1:],1):
            tail=task.result()
            edge=bounds[i]
            j=bisect.bisect_left(tail,edge-1.5,key=lambda row:row[0])
            if j<1:raise BadOverlap
            k=bisect.bisect_left(joined,tail[j][0],key=lambda row:row[0])
            size=len(joined)-k
            if size<3 or len(tail)<=j+size or joined[k:]!=tail[j:j+size]:raise BadOverlap
            if tail[j+size][0]<joined[-1][0]:raise BadOverlap
            joined.extend(tail[j+size:])
    if str(v.get('nb_frames','')).isdigit() and int(v['nb_frames'])!=len(joined):raise BadOverlap
    return joined

def scan(src,v,duration,work):
    watch.stage('Анализ кадров',0,duration)
    index=work/'timeline.csv'
    info=work/'timeline.json'
    if not linked(index) and not linked(info) and index.is_file() and info.is_file():
        obj=json.loads(info.read_bytes())
        if obj.get('version')==VERSION and obj.get('sha')==fingerprint(index):
            data=index.read_text().splitlines()[1:]
            if len(data)==obj['count']:
                watch.emit('log','Повторно использован журнал кадров')
                return [(float(a),float(b)) for _,a,b in (line.split(',') for line in data)]
    pieces=directory(work,'scan-v1')
    seed=(VERSION+'-'+work.name+'-'+str(v['index'])).encode('utf8')
    rows,chain=restore_chunks(pieces,seed)
    if rows:watch.emit('log','Повторно использована часть журнала')
    width=scan_width(duration,v) if not rows else 1
    if width>1:
        try:
            rows=segmented(src,v,duration,work,width)
            watch.emit('log',f'Проверены стыки участков · {width-1}')
        except (BadOverlap,IntakeError,OSError,IndexError,subprocess.SubprocessError):
            watch.emit('log','Не удалось сверить участки. Проверяю видео единым проходом.')
            width=1
    if width==1:
        try:
            scan_rest(src,v,duration,work,rows,pieces,chain)
        except BadOverlap:
            watch.emit('log','Стык кадров не совпал. Повторяю проход целиком.')
            rows=[]
            scan_rest(src,v,duration,work,rows,pieces,seed)
    write(index,("frame,time_s,mafd_percent\n"+''.join(f"{i},{t},{x}\n" for i,(t,x) in enumerate(rows))).encode())
    dump(info,dict(sha=fingerprint(index),version=VERSION,count=len(rows)))
    for section in [pieces,*work.glob('scan-s[234]-[0123]')]:
        if linked(section) or not section.is_dir():continue
        for part in section.glob('????????????.part'):
            if part.stem.isdigit() and not linked(part):
                with contextlib.suppress(OSError):part.unlink()
    return rows

def transition_edges(rows):
    # Keep both ends of each run above light pointer noise, including EOF.
    start = None
    peak = 0.0
    for i in range(1, len(rows) + 1):
        value = rows[i][1] if i < len(rows) else 0
        if value >= .05:
            if start is None:
                start = i
            peak = max(peak, value)
        elif start is not None:
            if peak >= .15:
                yield start - 1
                yield i - 1
            start = None
            peak = 0.0


def choose(rows,cues):
    times=[t for t,x in rows]
    duration=max(0,times[-1])
    def nearest(t):
        i=min(len(times)-1,bisect.bisect_left(times,t))
        return i-1 if i and abs(times[i-1]-t)<abs(times[i]-t) else i
    # Between subtitles keep a regular anchor. Include the strongest change per interval.
    step=5
    selected={0,len(rows)-1}
    def peak(a,b):
        lo=max(0,bisect.bisect_left(times,a))
        hi=min(len(rows),bisect.bisect_right(times,b))
        if lo>=hi:return nearest((a+b)/2)
        return max(range(lo,hi),key=lambda i:rows[i][1])
    for k in range(math.ceil(duration/step)):
        a=k*step
        j=peak(a,a+step)
        selected.add(j if rows[j][1]>0 else nearest(a+step/2))
        if j and rows[j][1]>=1.0:selected.add(j-1)
    for r in cues:
        lo,hi=r['start_ms']/1000,r['end_ms']/1000
        j=peak(lo,hi)
        selected.add(nearest((lo+hi)/2))
        if rows[j][1]>=.15:selected.add(j)
    # Keep action on either side of strong visual transitions, including silent spans.
    for i,(_,delta) in enumerate(rows):
        if i and delta>=2.5 and (i==1 or rows[i-1][1]<2.5):
            selected.update((i-1,i))
    # Keep both edges of a small pulse on a quiet background. This only adds
    # evidence, never substitutes a picture for any earlier pick.
    last=None
    for i,(t,change) in enumerate(rows):
        if change<.01:continue
        if last is not None:
            a,depth=rows[last]
            if (0<t-a<=2 and last>0 and i+1<len(rows)
                    and rows[last-1][1]<.01 and rows[i+1][1]<.01
                    and min(depth,change)>=.8*max(depth,change)):
                selected.update((last-1,last,i-1,i))
        last=i
    # A single change of chart scale need not be followed by a matching
    # inverse pulse. Preserve the previous frame as well on a quiet chart.
    for i in range(1,len(rows)-1):
        if rows[i][1]>=.15 and rows[i-1][1]<.01 and rows[i+1][1]<.01:
            selected.update((i-1,i))
    selected.update(transition_edges(rows))
    result=sorted(selected)
    for cue in cues:
        target=nearest((cue["start_ms"]+cue["end_ms"])/2000)
        cue["frame"]=target
    return result

def verify_pts(raw,picks,rows):
    times=[int(p) for p in re.findall(rb'(?m)^frame:\d+\s+pts:\s*(-?\d+)\s+pts_time:',raw)]
    if len(times)!=len(picks) or any(t!=round(rows[i][0]*1000000) for t,i in zip(times,picks)):
        raise IntakeError("Время PNG расходится с журналом кадров. Разбор и отправка остановлены.")

def extract(src,v,picks,out,rows):
    # A balanced if() visits logarithmically many nodes. No Windows argv limit.
    def choose_expr(lo,hi):
        if hi-lo==1:return f"eq(n,{picks[lo]})"
        m=(lo+hi)//2
        return f"if(lt(n,{picks[m]}),{choose_expr(lo,m)},{choose_expr(m,hi)})"
    expression="settb=AVTB,select='"+choose_expr(0,len(picks))+"',format=rgb24,metadata=mode=add:key=enot:value=1,metadata=mode=print:key=enot:file=pts.txt"
    watch.stage('Сохранение иллюстраций',0,len(picks))
    watch.checkpoint()
    script=out/'select.txt'
    script.write_text(expression,encoding='ascii')
    try:
        for switch in ('-/filter:v','-filter_script:v'):
            args=command(src,v)+[switch,script.name,'-fps_mode','passthrough','-frames:v',str(len(picks)),
                   '-map_metadata','-1','-c:v','png','-compression_level','2','-threads','3','shot-%08d.png']
            with tempfile.TemporaryFile() as err,subprocess.Popen(args,cwd=out,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=err) as proc:
                try:
                    deadline=time.monotonic()+14400
                    while proc.poll() is None:
                        try:proc.wait(timeout=2)
                        except subprocess.TimeoutExpired:
                            count=sum(1 for _ in out.glob('shot-*.png'))
                            watch.stage('Сохранение иллюстраций',min(len(picks),count),len(picks),f'{count} из {len(picks)} PNG')
                            if shutil.disk_usage(out).free<700*1024**2:raise IntakeError('Мало места. Остановлена подготовка PNG.')
                            if time.monotonic()>deadline:raise IntakeError('Превышено время извлечения PNG.')
                    err.seek(0)
                    detail=err.read(4096)
                finally:
                    if proc.poll() is None:proc.kill()
            if proc.returncode==0:break
            if b"Unrecognized option" not in detail:break
        if proc.returncode:
            print(detail[-350:].decode('utf8',errors='replace'),flush=True)
            raise IntakeError('Сбой извлечения PNG. Проверьте FFmpeg и место на диске.')
    finally:script.unlink(missing_ok=True)
    verify_pts((out/'pts.txt').read_bytes(),picks,rows)
    (out/'pts.txt').unlink()
    watch.checkpoint()
    for n,i in enumerate(picks,1):
        src_img=out/f'shot-{n:08}.png'
        if not src_img.is_file() or src_img.stat().st_size<40:raise IntakeError("Не хватает изображения.")
        src_img.rename(out/pic(i))

def pic(i):return f"f{i:08d}.png"

STYLE="""*{box-sizing:border-box}body{margin:0;background:#f2f5f8;color:#142733;font:16px/1.5 system-ui}main{max-width:1240px;margin:auto;padding:24px}h1{font-size:clamp(22px,4vw,34px);overflow-wrap:anywhere;margin:12px 0}h2{font-size:21px}small{color:#436473}header{color:#116f61;font-weight:700;letter-spacing:.1em}a{color:#08655d;text-decoration:underline;text-underline-offset:3px}article{background:white;border-radius:12px;padding:18px;margin-bottom:14px;overflow-wrap:anywhere}img{max-width:100%;height:auto;border-radius:6px}figure{margin:0;position:sticky;top:12px}figcaption{font-variant-numeric:tabular-nums;color:#47667b}#notes{white-space:pre-wrap}.stage{display:grid;grid-template-columns:1.6fr 1fr;gap:18px;align-items:start}.cue{font:inherit;color:inherit;text-align:left;display:block;border:0;border-left:4px solid transparent;border-bottom:1px solid #e1e9ee;background:white;width:100%;padding:12px;cursor:pointer}.cue:hover,.active{border-left-color:#198370;background:#dcf2eb}.cue small{display:block;font-variant-numeric:tabular-nums;color:#0c6a5f}.cue[hidden]{display:none}input{font:inherit;width:100%;padding:12px;border:1px solid #9cb4c0;border-radius:6px;margin:0 0 8px}button{font:inherit;padding:7px;cursor:pointer}nav{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:12px 0}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,350px),1fr));gap:12px}@media(max-width:760px){main{padding:12px}.stage{display:block}figure{background:#f2f5f8;top:0;padding-bottom:6px}}"""
def doc(title):
    return ('<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src \'self\' file:; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'">'
        '<title>'+html.escape(title)+'</title><style>'+STYLE+'</style><main><header>ЕНОТ　 /　 ВИДЕО</header><h1>'+html.escape(title)+'</h1>')

def lesson(out,meta):
    esc=html.escape
    ids=meta["picks"]
    data=[[x['i'],pic(x['i']),stamp(x['t'])] for x in ids]
    page=doc(meta["title"])+f'<p>{meta["count"]:,} кадров в журнале　·　{len(ids)} иллюстраций　·　{len(meta["cues"])} реплик</p>'
    page+='<nav><a href="timeline.csv">Журнал изменений</a><a href="lesson.json">Данные урока</a>'
    if meta['cues']:page+='<a href="subtitles.srt">Субтитры SRT</a>'
    page+='</nav><p><small>'+esc(meta["note"])+'. Журнал показывает среднее изменение изображения. Перемещение указателя и мелкие цифры могут не попасть в подборку.</small></p>'
    page+='<div class="stage"><figure><a id="zoom" target="_blank" rel="noopener"><img id="pic" alt="Иллюстрация урока"></a><nav><button id="back">←</button><button id="next">→</button><figcaption id="time"></figcaption></nav><small>Нажмите на изображение, чтобы увеличить. Стрелки листают сохранённые кадры.</small></figure><div><input id="search" type="search" placeholder="Найти слово в уроке">'
    lookup={row[0]:i for i,row in enumerate(data)}
    for cue in meta["cues"]:
        page+=f'<button class="cue" data-i="{lookup[cue["frame"]]}"><small>{esc(cue["stamp"])}</small>{esc(cue["text"])}</button>'
    page+='''</div></div></main><script>
const frames='''+json.dumps(data)+''',by=id=>document.getElementById(id),buttons=[...document.querySelectorAll(".cue")];let pos=0;
function show(i){pos=Math.max(0,Math.min(i,frames.length-1));const [n,file,ts]=frames[pos];by('pic').src=file;by('zoom').href=file;by('time').textContent=ts+' · кадр '+n+' · '+(pos+1)+' из '+frames.length;buttons.forEach(b=>b.classList.toggle('active',+b.dataset.i===pos))}
buttons.forEach(b=>b.onclick=()=>show(+b.dataset.i));by('next').onclick=()=>show(pos+1);by('back').onclick=()=>show(pos-1);
by('search').oninput=e=>buttons.forEach(b=>b.hidden=!b.textContent.toLowerCase().includes(e.target.value.toLowerCase()));
document.onkeydown=e=>{if(e.target===by('search'))return;if(e.key==='ArrowLeft')show(pos-1);if(e.key==='ArrowRight')show(pos+1)};show(0)</script></html>'''
    write(out/'index.html',page.encode())

def _cache_digest(path,buf):
    # Separate reusable buffers for the two readers. Hash every byte, including ZIP.
    digest=hashlib.sha256()
    view=memoryview(buf)
    with path.open('rb',buffering=0) as src:
        i=0
        while True:
            if i==16:
                watch.checkpoint()
                i=0
            i+=1
            n=src.readinto(view)
            if n==0:break
            digest.update(view[:n])
    return digest.hexdigest()

def get_ready(root,key):
    if not root.is_dir() or linked(root):return None
    start=time.monotonic()
    checked=0
    result='miss'
    try:
        watch.checkpoint()
        receipt_path=root/'receipt.json'
        if linked(receipt_path):return None
        receipt=json.loads(receipt_path.read_bytes())
        if receipt['key']!=key:return None
        wanted=receipt['hashes']
        if not isinstance(wanted,dict) or not {'index.html','lesson.json','timeline.csv','lesson.zip'}.issubset(wanted):return None
        archive=root/'lesson.zip'
        if linked(archive):return None
        small=bytearray(256*1024)
        with ThreadPoolExecutor(max_workers=1) as pool:
            z=watch.same_job(pool,_cache_digest,archive,bytearray(1024*1024))
            for i,(n,h) in enumerate(wanted.items()):
                if i%32==0:watch.checkpoint()
                if n=='lesson.zip':continue
                if n in ('','.', '..') or '/' in n or '\\' in n or ':' in n:return None
                path=root/n
                if linked(path) or _cache_digest(path,small)!=h:return None
                checked+=1
            if z.result()!=wanted['lesson.zip']:return None
            checked+=1
        meta=json.loads((root/'lesson.json').read_bytes())
        if any(pic(x['i']) not in wanted for x in meta['picks']):return None
        watch.checkpoint()
        result='hit'
        return meta
    except IntakeError:
        # IntakeError subclasses ValueError. A stop must never turn into a rebuild.
        result='stopped'
        raise
    except (OSError,ValueError,TypeError,KeyError):return None
    finally:
        journal=watch.audit.get()
        if journal is not None:
            with journal.lock:
                journal.raw['cache_verify']=dict(result=result,files=checked,seconds=round(time.monotonic()-start,3))
                journal.flush()

def prepare(src,home,base,catalog=None):
    src=local_path(src)
    watch.stage('Проверка исходного видео')
    original=src.stat()
    digest=fingerprint(src)
    cache=directory(base,digest[:24])
    v,d,a=probe(src)
    watch.stage('Поиск субтитров')
    started=time.monotonic()
    srt,cues,note=captions(src,home,digest,d,a,cache,catalog,v.get("subtitles",[]))
    watch.emit('log',f'{note} · реплик {len(cues)} · текст за {time.monotonic()-started:.2f} с')
    if os.getenv('ENOT_FIRST_TEST')=='1' and (hashlib.sha256(srt).hexdigest()!='c82c18d8cafd3f4974945a0584457c06ffae876bc6a9530257bd9107bd64465c' or abs(d-6860.233)>4):
        raise IntakeError('Нужна исходная «1. Лекція Структура ринку» (1:54:20) и её проверенный SRT из 2324 реплик.')
    watch.stage('Проверка сохранённых материалов')
    key=hashlib.sha256((LAYOUT+digest+src.name).encode()+srt).hexdigest()
    dest=cache/key[:18]
    meta=get_ready(dest,key)
    if meta:
        if meta['source_sha256']!=digest or meta['count']<=0 or (bool(srt)!=(dest/'subtitles.srt').exists()) or (srt and (dest/'subtitles.srt').read_bytes()!=srt):
            raise IntakeError('Контроль видео и субтитров не пройден.')
        watch.emit('log','Повторно использован готовый комплект')
        return dest,dict(meta,note=note)
    if shutil.disk_usage(base).free<400*1024**2:raise IntakeError("Мало места в профиле Windows.")
    started=time.monotonic()
    rows=scan(src,v,d,cache)
    watch.emit('log',f'Проверка {len(rows)} кадров · {time.monotonic()-started:.1f} с')
    if cues and max(c["end_ms"] for c in cues)>max(rows[-1][0],d)*1000+3500:
        raise IntakeError("SRT выходит за границу записи.")
    if not rows or (str(v.get('nb_frames','')).isdigit() and int(v['nb_frames'])!=len(rows)):
        raise IntakeError('Число кадров видео не совпадает с журналом.')
    indices=choose(rows,cues)
    print(f"Обработано {len(rows)} кадров. Связываю {len(cues)} реплик с {len(indices)} иллюстрациями…",flush=True)
    if linked(dest):raise IntakeError('Проверьте папку результатов.')
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        out=Path(tmp)/'ready'
        out.mkdir()
        started=time.monotonic()
        extract(src,v,indices,out,rows)
        watch.emit('log',f'Сохранение {len(indices)} PNG · {time.monotonic()-started:.1f} с')
        watch.stage('Проверка видео и привязка субтитров')
        if (src.stat().st_size,src.stat().st_mtime_ns)!=(original.st_size,original.st_mtime_ns) or fingerprint(src)!=digest:
            raise IntakeError("Исходное видео изменилось при обработке.")
        if srt:write(out/'subtitles.srt',srt)
        shutil.copyfile(cache/'timeline.csv',out/'timeline.csv')
        meta=dict(title=src.stem,key=key,source_sha256=digest,count=len(rows),note=note,cues=cues,
                  picks=[dict(i=i,t=rows[i][0],change=rows[i][1]) for i in indices],
                  metric="FFmpeg scdet MAFD RGB24, percent, rounded. Not a pixel map.",clock="seconds from container start",frame_base=0)
        dump(out/'lesson.json',meta)
        lesson(out,meta)
        files=sorted(out.iterdir())
        if shutil.disk_usage(out).free<sum(f.stat().st_size for f in files)+200*1024**2:
            raise IntakeError('Не хватает места для локального архива.')
        with zipfile.ZipFile(out/'lesson.zip','w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
            size=sum(f.stat().st_size for f in files)
            written=0
            watch.stage('Сборка архива',0,size)
            last=time.monotonic()
            for i,f in enumerate(files):
                if i%32==0:watch.checkpoint()
                z.write(f,f.name,compress_type=zipfile.ZIP_STORED if f.suffix=='.png' else zipfile.ZIP_DEFLATED)
                written+=f.stat().st_size
                if time.monotonic()-last>.5:
                    watch.stage('Сборка архива',written,size)
                    last=time.monotonic()
        watch.stage('Проверка архива')
        with zipfile.ZipFile(out/'lesson.zip') as z:
            if z.testzip():raise IntakeError("Не удалось проверить архив.")
        dump(out/'receipt.json',dict(key=key,hashes={f.name:fingerprint(f) for f in out.iterdir()}))
        if dest.exists():dest.rename(cache/('previous-'+str(time.time_ns())))
        out.rename(dest)
    return dest,meta
