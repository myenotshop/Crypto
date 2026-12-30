@echo off & setlocal DisableDelayedExpansion & chcp 65001 >nul & python.exe -I -B -X utf8 -x "%~f0" & if errorlevel 1 (pause & exit /b 1) else (exit /b 0)
VIDEO = '01d17cd1b82328fad1473c151c332d95883a03cdb645a5ead19b42fc5ab02581'
CAPTIONS = 'c82c18d8cafd3f4974945a0584457c06ffae876bc6a9530257bd9107bd64465c'
KEY = '03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea'
FRAMES = {293892: 4898200, 294000: 4900000, 294050: 4900833, 294051: 4900850, 294120: 4902000, 294121: 4902017, 294122: 4902033, 294137: 4902283, 294138: 4902300, 294199: 4903317, 294200: 4903333, 294201: 4903350, 294213: 4903550, 294361: 4906017, 294380: 4906333, 294509: 4908483, 294527: 4908783, 294590: 4909833, 294591: 4909850, 294594: 4909900, 294626: 4910433, 294627: 4910450, 294632: 4910533, 294633: 4910550, 294646: 4910767, 294647: 4910783, 294651: 4910850, 294652: 4910867, 294654: 4910900, 294655: 4910917, 294682: 4911367, 294693: 4911550, 294800: 4913333, 294831: 4913850, 294887: 4914783, 294888: 4914800, 294898: 4914967, 294900: 4915000, 295060: 4917667, 295061: 4917683, 295062: 4917700, 295119: 4918650, 295129: 4918817, 295207: 4920117, 295208: 4920133, 295209: 4920150, 295210: 4920167, 295211: 4920183, 295212: 4920200, 295230: 4920500, 295231: 4920517, 295235: 4920583, 295236: 4920600, 295237: 4920617, 295238: 4920633, 295240: 4920667, 295241: 4920683, 295242: 4920700, 295243: 4920717, 295287: 4921450, 295288: 4921467, 295337: 4922283, 295338: 4922300, 295341: 4922350, 295342: 4922367, 295351: 4922517, 295352: 4922533, 295372: 4922867, 295401: 4923350, 295406: 4923433, 295407: 4923450, 295408: 4923467, 295409: 4923483, 295423: 4923717, 295424: 4923733, 295426: 4923767, 295427: 4923783, 295428: 4923800, 295429: 4923817, 295430: 4923833, 295431: 4923850, 295432: 4923867, 295433: 4923883, 295434: 4923900, 295435: 4923917, 295436: 4923933, 295500: 4925000, 295561: 4926017, 295615: 4926917, 295616: 4926933, 295617: 4926950, 295622: 4927033, 295623: 4927050, 295624: 4927067, 295625: 4927083, 295626: 4927100, 295627: 4927117, 295628: 4927133, 295629: 4927150, 295630: 4927167, 295661: 4927683, 295662: 4927700, 295663: 4927717, 295664: 4927733, 295665: 4927750, 295666: 4927767, 295669: 4927817, 295670: 4927833, 295671: 4927850, 295678: 4927967, 295705: 4928417, 295725: 4928750, 295726: 4928767, 295727: 4928783, 295750: 4929167, 295786: 4929767, 295787: 4929783, 295788: 4929800, 295791: 4929850, 295802: 4930033, 295803: 4930050, 295812: 4930200, 295813: 4930217, 295854: 4930900, 295855: 4930917, 295880: 4931333, 230066: 3834433, 230080: 3834667, 230051: 3834183, 230181: 3836350, 230234: 3837233, 230151: 3835850, 230315: 3838583, 230349: 3839150, 230235: 3837250, 230460: 3841000, 230494: 3841567, 230556: 3842600, 230591: 3843183, 230680: 3844667, 230640: 3844000, 230816: 3846933, 230835: 3847250, 230809: 3846817, 273533: 4558883, 273560: 4559333, 273768: 4562800, 273821: 4563683, 273929: 4565483, 273961: 4566017, 274026: 4567100, 274010: 4566833, 274169: 4569483, 274192: 4569867, 274247: 4570783, 274288: 4571467, 259288: 4321467, 259316: 4321933, 259240: 4320667, 259419: 4323650, 259423: 4323717, 259400: 4323333, 259555: 4325917, 259568: 4326133, 259627: 4327117, 259598: 4326633, 259727: 4328783, 259689: 4328150, 259893: 4331550, 259837: 4330617, 260128: 4335467, 260149: 4335817, 260124: 4335400, 260360: 4339333, 260446: 4340767, 260303: 4338383, 289758: 4829300, 289768: 4829467, 289723: 4828717, 290007: 4833450, 290139: 4835650, 290217: 4836950, 290236: 4837267, 290172: 4836200, 290281: 4838017, 290293: 4838217, 290436: 4840600, 290326: 4838767, 364602: 6076700, 364699: 6078317, 364500: 6075000, 364896: 6081600, 364903: 6081717, 365153: 6085883, 365296: 6088267, 365346: 6089100, 365609: 6093483, 365500: 6091667, 365755: 6095917, 365789: 6096483, 365722: 6095367, 365845: 6097417, 365866: 6097767, 365803: 6096717, 366023: 6100383, 365953: 6099217, 366134: 6102233, 366104: 6101733, 366204: 6103400, 366202: 6103367, 366318: 6105300, 366367: 6106117, 366301: 6105017, 366368: 6106133, 347025: 5783750, 347052: 5784200, 347155: 5785917, 347177: 5786283, 347069: 5784483, 347294: 5788233, 347284: 5788067, 347527: 5792117, 347532: 5792200, 347646: 5794100, 347678: 5794633, 347737: 5795617, 347731: 5795517, 223700: 3728333, 223750: 3729167, 223858: 3730967, 223934: 3732233, 223778: 3729633, 223958: 3732633, 223948: 3732467, 224068: 3734467, 224143: 3735717, 223994: 3733233, 224225: 3737083, 224240: 3737333, 224455: 3740917, 224573: 3742883, 224371: 3739517, 229967: 3832783, 230935: 3848917, 230902: 3848367, 231047: 3850783, 231015: 3850250, 231235: 3853917, 231348: 3855800, 231142: 3852367, 231382: 3856367, 231397: 3856617, 231518: 3858633, 231604: 3860067, 231673: 3861217, 231618: 3860300, 231865: 3864417, 231910: 3865167, 231801: 3863350, 232084: 3868067, 231972: 3866200, 232318: 3871967, 232363: 3872717, 232457: 3874283, 232433: 3873883, 232607: 3876783, 232559: 3875983, 218943: 3649050, 218973: 3649550, 218892: 3648200, 219119: 3651983, 219193: 3653217, 219045: 3650750, 219377: 3656283, 219504: 3658400, 219604: 3660067, 219670: 3661167, 219531: 3658850, 219767: 3662783, 219827: 3663783, 219929: 3665483, 219983: 3666383, 219863: 3664383, 220048: 3667467, 220054: 3667567, 220109: 3668483, 220104: 3668400, 220203: 3670050, 220242: 3670700, 220153: 3669217, 220276: 3671267, 220354: 3672567, 220404: 3673400, 220301: 3671683, 220465: 3674417, 220424: 3673733, 304500: 5075000, 304250: 5070833, 304630: 5077167, 304528: 5075467, 304808: 5080133, 304778: 5079633, 305001: 5083350, 305030: 5083833, 305000: 5083333, 305187: 5086450, 305250: 5087500, 305347: 5089117, 305596: 5093267, 305528: 5092133, 377429: 6290483, 377563: 6292717, 377500: 6291667, 377706: 6295100, 377757: 6295950, 377792: 6296533, 377839: 6297317, 378100: 6301667, 378194: 6303233, 378271: 6304517, 378252: 6304200, 378370: 6306167, 378449: 6307483, 378521: 6308683, 378500: 6308333, 378590: 6309833, 378700: 6311667, 379015: 6316917, 379002: 6316700, 129662: 2161033, 129787: 2163117, 129872: 2164533, 129825: 2163750, 130081: 2168017, 130195: 2169917, 129976: 2166267, 130308: 2171800, 130337: 2172283, 308476: 5141267, 308592: 5143200, 308402: 5140033, 308599: 5143317, 308764: 5146067, 308822: 5147033, 308668: 5144467, 309031: 5150517, 308933: 5148883, 309141: 5152350, 309136: 5152267, 270735: 4512250, 270811: 4513517, 270647: 4510783, 270856: 4514267, 270869: 4514483, 270989: 4516483, 271064: 4517733, 270936: 4515600, 271178: 4519633, 271283: 4521383, 271385: 4523083, 271455: 4524250, 271582: 4526367, 271672: 4527867, 271560: 4526000, 384724: 6412067, 384750: 6412500, 385000: 6416667, 384853: 6414217, 385285: 6421417, 385366: 6422767, 385228: 6420467, 152150: 2535833, 152222: 2537033, 152507: 2541783, 152744: 2545733, 152383: 2539717, 152764: 2546067, 152752: 2545867, 152883: 2548050, 152920: 2548667, 153025: 2550417, 153096: 2551600, 152950: 2549167, 153377: 2556283, 153293: 2554883, 153515: 2558583, 153554: 2559233, 153656: 2560933, 153713: 2561883, 153827: 2563783, 153863: 2564383, 153750: 2562500, 154007: 2566783, 154053: 2567550, 153991: 2566517, 154461: 2574350, 154537: 2575617, 154533: 2575550}
import hashlib, json, os, re, shutil, subprocess, sys, zipfile
from pathlib import Path
from datetime import datetime

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def local(p):
    return p.is_file() and not p.is_symlink() and not p.is_junction()

def paths(base):
    root=base/VIDEO[:24]
    if root.is_symlink() or root.is_junction():return
    for file in root.glob('*/lesson.json'):
        if not local(file) or file.parent.is_symlink() or file.parent.is_junction():continue
        meta=json.loads(file.read_bytes())
        if meta.get('source_sha256')!=VIDEO or meta.get('count')!=411614:continue
        sub=file.parent/'subtitles.srt'
        if not local(sub) or digest(sub.read_bytes())!=CAPTIONS:continue
        receipt=file.parent/'receipt.json'
        if not local(receipt):continue
        rec=json.loads(receipt.read_bytes())
        if rec['key']==meta['key'] and rec['hashes']['lesson.json']==digest(file.read_bytes()):
            yield file.parent,meta,rec['hashes']

import tempfile

LIMIT=450*1024*1024

def say(t):print(t,flush=True)

def verify(src):
    sha=hashlib.sha256()
    size=src.stat().st_size
    with src.open('rb') as stream:
        for k,block in enumerate(iter(lambda:stream.read(4*1024*1024),b'')):
            sha.update(block)
            if k%32==0:say(f'Проверяю исходник Л1 — {100*stream.tell()//size}%')
    if sha.hexdigest()!=VIDEO:raise ValueError('Видео не совпало с оригиналом Л1. Выберите исходный файл Л1.')

def collect(src,ff,folder,meta,hashes,out):
    import tempfile
    picks={x['i']:round(1000*x['t']) for x in meta['picks']}
    if len(picks)!=16673 or any(picks.get(i)!=t for i,t in FRAMES.items()):
        raise ValueError('Не совпала шкала оригинала.')
    checks={i:hashes['f%08d.png'%i] for i in picks}
    if not all(re.fullmatch('[a-f0-9]{64}',s) for s in checks.values()):raise ValueError('Квитанция не совпала')
    if shutil.disk_usage(out).free<700*1024**2:raise ValueError('Нужно 700 МБ свободного места.')
    say('Извлекаю речь за весь урок. Видео и кэш остаются на месте.')
    with tempfile.TemporaryDirectory(dir=out) as td:
        temp=Path(td)
        snd=temp/'audio.flac'
        proc=subprocess.Popen([ff,'-nostdin','-v','error','-xerror','-progress','pipe:1',
            '-protocol_whitelist','file,pipe','-i',str(src),'-map','0:a:0','-vn','-sn','-dn','-map_metadata','-1',
            '-ac','1','-ar','16000','-sample_fmt','s16','-c:a','flac','-compression_level','2',str(snd)],
            stdout=subprocess.PIPE,text=True)
        latest=-1
        try:
            for line in proc.stdout:
                if line.startswith('out_time_us=') and line.split('=')[1].strip().isdigit():
                    t=int(line.split('=')[1])/1000000
                    if int(t//60)>latest:
                        latest=int(t//60)
                        say(f'Звук — {latest} из 114 минут')
            if proc.wait()!=0:raise ValueError('Ошибка извлечения звука.')
        finally:
            if proc.poll() is None:proc.kill();proc.wait()
            proc.stdout.close()
        with snd.open('rb') as f:
            raw=f.read(42)
        samples=int.from_bytes(raw[18:26],'big')&((1<<36)-1)
        if raw[:4]!=b'fLaC' or not 6855*16000<samples<6866*16000:raise ValueError('Звук неполный.')
        count=0
        with zipfile.ZipFile(temp/'pack.zip','x') as z:
            z.write(snd,'audio.flac')
            for i in FRAMES:
                path=folder/('f%08d.png'%i)
                if not local(path):raise ValueError('Нет кадра '+str(i))
                if z.fp.tell()+path.stat().st_size>LIMIT-3*1024**2:break
                data=path.read_bytes()
                if digest(data)!=checks[i] or data[:8]!=b'\x89PNG\r\n\x1a\n':
                    raise ValueError('Контрольная сумма кадра '+str(i)+' не совпала')
                z.writestr('frames/'+path.name,data)
                count+=1
                if count%25==0:say(f'Проверила {count} кадров')
            if count<126:raise ValueError('Слишком велик объём. Понадобится только оригинал Л1.')
            index=dict(video=VIDEO,captions=CAPTIONS,frame_hashes=checks,selected=dict(list(FRAMES.items())[:count]),
                       audio_samples=samples,rate=16000,channels=1)
            z.writestr('index.json',json.dumps(index,separators=(',',':')),compress_type=zipfile.ZIP_DEFLATED)
        say('Проверяю готовый ZIP')
        with zipfile.ZipFile(temp/'pack.zip') as z:
            if z.testzip() or len(z.namelist())!=count+2:raise ValueError('Ошибка ZIP')
        dst=out/'L1-00.zip'
        if dst.exists():raise FileExistsError(dst)
        (temp/'pack.zip').rename(dst)
        return dst

def split(src,out):
    size=src.stat().st_size
    if shutil.disk_usage(out).free<size+128*1024**2:raise ValueError('Нет места для полной копии. Первый ZIP готов.')
    sha=hashlib.sha256()
    with tempfile.TemporaryDirectory(dir=out) as td,src.open('rb') as data:
        n=(size+LIMIT-1)//LIMIT
        for k in range(1,n+1):
            say(f'Копия видео {k}/{n}')
            name=Path(td)/f'L1-{k:02d}-of-{n:02d}.zip'
            with zipfile.ZipFile(name,'x') as z,z.open('video.bin','w') as w:
                for i in range(0,LIMIT,2*1024**2):
                    block=data.read(min(2*1024**2,LIMIT-i))
                    if not block:break
                    sha.update(block)
                    w.write(block)
            with zipfile.ZipFile(name) as z:
                if z.testzip():raise ValueError('Не прошла проверка части')
        if sha.hexdigest()!=VIDEO:raise ValueError('Исходник изменился')
        for h in sorted(Path(td).glob('*.zip')):
            if (out/h.name).exists():raise FileExistsError(h.name)
            h.rename(out/h.name)

def main():
    say('Л1. Сбор материала для сверки. Редактор выключен. Ничего не отправляется.')
    from tkinter import Tk,filedialog,messagebox as box
    root=Tk();root.withdraw();root.attributes('-topmost',True)
    if sys.version_info<(3,12):raise ValueError('Нужен Python 3.12 или новее')
    if not box.askokcancel('Л1 · только чтение','Собрать рядом с этим файлом ZIP со звуком всего Л1, кадрами спорных мест и проверки, контрольными суммами кадров? Никакой отправки. Кэш останется на месте.',parent=root):return
    base=Path(os.environ['LOCALAPPDATA'])/'EnotL1-015'/'EnotQuick'
    rows=list(paths(base))
    if len(rows)!=1:raise ValueError('Не найден один комплект Л1. Нужен оригинал видео.')
    try:src=Path(json.loads((base/'last.json').read_bytes())[0])
    except (OSError,ValueError,KeyError,TypeError,IndexError):src=None
    if not src or not src.is_absolute() or str(src).startswith(chr(92)*2) or not local(src):
        name=filedialog.askopenfilename(title='Выберите оригинал Л1',filetypes=[('Видео','*.mkv *.mp4 *.webm')],parent=root)
        if not name:return
        src=Path(name)
    if not src.is_absolute() or str(src).startswith(chr(92)*2) or not local(src):raise ValueError('Нужен локальный файл')
    verify(src)
    ff=shutil.which('ffmpeg.exe',path=os.pathsep.join(d for d in os.get_exec_path() if Path(d).is_absolute() and Path(d).resolve()!=Path.cwd().resolve()))
    if not ff:raise ValueError('FFmpeg не найден.')
    out=Path(__file__).resolve().parent/('L1-'+datetime.now().strftime('%Y%m%d-%H%M%S'))
    out.mkdir()
    say(str(out))
    dest=collect(src,ff,*rows[0],out)
    say('Готово: '+str(dest))
    try:
        if box.askyesno('Л1 · первый ZIP готов',f'Для сплошной сверки также сделать точную копию ВСЕГО видео частями по 450 МБ? Потребуется ещё {src.stat().st_size/1024**3:.2f} ГБ. Нет — оставить только первый ZIP. Отправляете вручную.',parent=root):
            split(src,out)
    finally:
        os.startfile(str(out))
    box.showinfo('Л1 · готово','Передайте в этот чат ZIP из открывшейся папки. Первый — L1-00.zip.\n'+str(out),parent=root)
if __name__=='__main__':
    try:main()
    except Exception as exc:
        say('Ошибка. '+str(exc))
        from tkinter import messagebox
        messagebox.showerror('Л1 · сбор не закончен',str(exc))
        sys.exit(1)
