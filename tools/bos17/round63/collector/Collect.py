"""Л1, локальный сбор для преподавателей. Python 3.10+. Без отправки и установки."""
from pathlib import Path
import datetime
import hashlib
import importlib.util
import json
import os
import re
import secrets
import math
import shutil
import subprocess
import sys
import zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('cache_review', HERE / 'cache_review.py')
cr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cr)
# Суммы только из исходного индекса L1-00.zip. Дополнительно три края 103Я2.
HASHES = {
    245723: '1bfec326fe694a26a4b32ebf750839ec8219784fb1051e4b95044cb762ab1282',
    264071: '114bf706257c3614f2821d77c0bc3caed4278f3458d71bf091a2e3b97932579f',
    298064: '44fe6b67ae9b71ecee0c74bc605895812aabe332fdaf328665a732abf119f1b1',
    298292: '7224cdf6d122a24ebcba93168940444143e895c697a86ea33bbc802f81ebf585',
    286006: '97745f03ef0d747b422acee01193a104336291ae55d329692edc647da4745b2a',
    286073: 'b174fed440021c5a6c932f529f616d6bc34e8096a5f13d8b8653b8f3b0fee519',
    384886: '0523f8d9d17ca87a21669e7c3b0c011d0ca454da7003953e70252dc90e358faf',
}
# Округлённое время в журнале v2, миллисекунды. Не пересчитываем из номера.
AT = {245723:4095383, 264071:4401183, 298064:4967733, 298292:4971533,
      274026:4567100, 274155:4569250, 294380:4906333, 294509:4908483,
      294693:4911550, 294800:4913333, 286006:4766767, 286073:4767883,
      384886:6414767, 384941:6415683, 385126:6418767, 385228:6420467}


# A continuous gesture is different from a gap in the selection index.
# Include the prior state if earlier than speech and keep 250 ms margins.
SHOW = {
    (298064, 298292): (4964333, 4971520),  # 297860 before 1661, through 1662
    (328255, 328660): (5469320, 5479840),  # 1806-1808
}
AT.update({297860: 4964333, 328255: 5470917, 328660: 5477667})


def window(a, b):
    if b is None:
        return AT[a]-1, None
    start, stop = SHOW.get((a, b), (AT[a], AT[b]))
    start, stop = start-250, stop+250
    cr.check(0 <= start <= AT[a] < AT[b] < stop, 'window cut')
    return start, stop


def keep(z, key, raw):
    z.writestr(key, raw)
    return dict(file=key, bytes=len(raw), sha256=cr.sha(raw))


def cached(folder, z):
    rows, peaks = cr.review(folder, tuple(HASHES))
    items = []
    for n, ms, status in rows:
        cr.check(ms == AT[n], 'time mismatch')
        item = dict(frame=n, ms=ms, status=status)
        if status == 'MATCH':
            try:
                raw = cr.read(folder/cr.name(n))
                cr.check(cr.sha(raw) == HASHES[n], 'changed PNG')
            except (cr.Invalid, OSError):
                item['status'] = 'UNVERIFIED'
            else:
                item.update(keep(z, 'cache/'+cr.name(n), raw))
        items.append(item)
    return dict(status='INDEX_VERIFIED', png=items,
                peaks=[dict(bounds=pair, mafd=v, ties=len(pos), first=pos[0], last=pos[-1])
                       for pair,(v,pos) in peaks.items()])


def stamp(src):
    info = cr.regular(src)
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


def verify(src, parts):
    before = stamp(src)
    result = {'parts':'SKIPPED'}
    if parts:
        try:
            cr.compare(parts, src)
            result['parts'] = 'MATCH'
        except (cr.Invalid, OSError):
            result['parts'] = 'NOT_VERIFIED'
    if result['parts'] != 'MATCH':
        # Нельзя вырезать материалы из произвольного выбранного файла.
        cr.check(7*cr.LIMIT < before[2] <= 8*cr.LIMIT, 'unexpected length')
        digest = hashlib.sha256()
        with src.open('rb') as f:
            for block in iter(lambda:f.read(4194304), b''):
                digest.update(block)
        cr.check(digest.hexdigest() == cr.VIDEO, 'wrong source')
    cr.check(stamp(src) == before, 'file changed')
    result.update(status='MATCH', bytes=before[2], sha256=cr.VIDEO)
    return result, before


def tool(name):
    # Не запускать программу из текущей папки по неявному поиску Windows.
    base = name + ('.exe' if os.name == 'nt' else '')
    for entry in os.get_exec_path():
        path = Path(entry)
        if path.is_absolute() and not entry.startswith(('//', chr(92)*2)):
            exe = path/base
            if exe.is_file() and os.access(exe, os.X_OK):
                return exe


def invoke(cmd):
    env = dict(os.environ)
    env.pop('FFREPORT', None)
    return subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, check=True, timeout=90, env=env,
                          creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)).stdout


def probe(exe, src):
    fields = 'format=duration,start_time:stream=index,codec_type,codec_name,width,height,sample_rate,channels,avg_frame_rate,start_time,duration'
    data = invoke([exe,'-v','error','-protocol_whitelist','file,pipe',
                   '-show_entries',fields,'-of','json',src])
    return json.loads(data)


def extract(exe, src, start, stop=None):
    command = [exe,'-v','error','-nostdin','-xerror','-protocol_whitelist','file,pipe',
               '-ss',f'{start/1000:.3f}','-i',src,'-map','0:v:0',
               '-map_metadata','-1','-map_chapters','-1','-vsync','0']
    if stop is None:
        command += ['-frames:v','1','-c:v','png','-f','image2pipe']
    else:
        command += ['-t',f'{(stop-start)/1000:.3f}','-map','0:a:0?',
                    '-c:v','ffv1','-level','3','-c:a','flac','-f','matroska']
    out = invoke(command+['pipe:1'])
    magic = b'\x89PNG\r\n\x1a\n' if stop is None else b'\x1aE\xdf\xa3'
    cr.check(out.startswith(magic) and len(out)>64, 'missing output')
    return out


def coverage(fp, raw, duration_ms):
    # A container header alone can also be present on an empty/truncated cut.
    if not fp:
        return 'NO_PROBE'
    env = dict(os.environ)
    env.pop('FFREPORT', None)
    out = subprocess.run([fp, '-v', 'error', '-protocol_whitelist', 'pipe',
        '-show_entries', 'packet=stream_index,pts_time', '-of', 'json', 'pipe:0'],
        input=raw, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
        timeout=90, env=env, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if out.stderr:
        return 'DECODE_WARNING'
    pts = [float(x['pts_time'])*1000 for x in json.loads(out.stdout).get('packets', [])
           if x['stream_index']==0]
    # 60 fps source, 1 ms muxer clock. Diagnostic only, not acceptance of sync.
    if (not pts or not all(map(math.isfinite, pts)) or abs(pts[0])>20 or
            abs(duration_ms-pts[-1])>20 or
            any(not 0<b-a<=20 for a,b in zip(pts,pts[1:]))):
        return 'CHECK_TIMES'
    return 'TIMES_ONLY'


def clips(src, before, z, report):
    ff, fp = tool('ffmpeg'), tool('ffprobe')
    if fp:
        try:
            report['tracks'] = probe(fp, src)
        except (ValueError, OSError, subprocess.SubprocessError):
            report['tracks'] = 'NOT_VERIFIED'
    if not ff:
        report['media'] = 'SKIPPED_NO_FFMPEG'
        return
    report['media'] = []
    tasks = list(cr.GAPS)+list(SHOW)+[(n,None) for n in cr.TARGETS]
    for a,b in tasks:
        cr.check(stamp(src)==before, 'source changed')
        start,stop = window(a, b)
        item = dict(from_ms=start, end_ms_exclusive=stop, addresses=[a,b] if b else [a])
        report['media'].append(item)
        try:
            raw = extract(ff, src, start, stop)
        except (OSError, cr.Invalid, subprocess.SubprocessError):
            item.update(status='EXTRACTION_FAILED')
            continue
        cr.check(stamp(src)==before, 'source changed')
        if b:
            try:
                item['timing']=coverage(fp,raw,stop-start)
            except (KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError):
                item['timing']='NOT_VERIFIED'
            item['status']='DERIVED_WINDOW' if item['timing']=='TIMES_ONLY' else 'WINDOW_UNVERIFIED'
            key=f'windows/{a}-{b}.mkv'
        else:
            exact=cr.sha(raw)==HASHES[a]
            item['status']='SOURCE_SHA_MATCH' if exact else 'TIME_CANDIDATE_ONLY'
            key=('match/' if exact else 'candidates/')+f'at-{AT[a]}ms.png'
        item.update(keep(z,key,raw))


def collect(folder=None, src=None, parts=None, destination=HERE):
    now = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    output = destination/f'L1-Review-{now}-{secrets.token_hex(3)}.zip'
    report = dict(revision='G60-1+103ya5',cache={'status':'SKIPPED'},source={'status':'SKIPPED'},
                  media='SKIPPED',tracks='SKIPPED',expected_source=cr.VIDEO,expected_png=HASHES,
                  note='Пути исключены. Исходные PNG только в cache с совпавшей суммой. '
                       'match — повторное извлечение с той же суммой. candidates — ориентир по времени, '
                       'не подтверждение номера. MKV — производные видео 0 и звука 0 при наличии, '
                       'границы по журналу или полным фразам с запасом 250 мс. Точная синхронизация и жесты не проверены. '
                       'Это не подтверждение полноты материалов или восстановления резервной копии.')
    with zipfile.ZipFile(output,'x') as z:
        if folder:
            try:
                report['cache']=cached(folder,z)
            except (cr.Invalid,OSError,LookupError,ValueError,TypeError,OverflowError,RecursionError):
                report['cache']={'status':'NOT_VERIFIED'}
        if src:
            print('Сверяю источник. Чтение нескольких гигабайт может занять время.', flush=True)
            try:
                source,before=verify(src,parts)
            except (OSError,cr.Invalid):
                report['source']={'status':'NOT_VERIFIED'}
            else:
                report['source']=source
                print('Источник совпал. Извлекаю короткие фрагменты при наличии FFmpeg.',flush=True)
                try:
                    clips(src,before,z,report)
                except (OSError,cr.Invalid):
                    report['media_status']='NOT_VERIFIED'
        z.writestr('report.json',json.dumps(report,ensure_ascii=False,indent=2).encode())
    with zipfile.ZipFile(output) as z:
        cr.check(z.testzip() is None and 'report.json' in z.namelist(),'zip check failed')
    return output,report


def main():
    import tkinter as tk
    from tkinter import filedialog as fd, messagebox as msg
    root=tk.Tk()
    root.withdraw()
    def ask(call, title):
        name=call(title=title,parent=root)
        if name and not name.startswith(('//',chr(92)*2)):
            return Path(name)
    try:
        folder=cr.locate()
    except (OSError,cr.Invalid,KeyError):
        folder=ask(fd.askdirectory,'Папка кэша с lesson.json. Если неизвестна, нажмите «Отмена»')
    src=ask(fd.askopenfilename,'Выберите исходное видео первого урока. Отмена — только кэш')
    parts=ask(fd.askdirectory,'Выберите L1-Unpacked. Отмена — пропустить проверку частей') if src else None
    if not folder and not src:
        msg.showinfo('Л1','Файлы не выбраны. Архив не создавался.',parent=root)
        return
    output,r=collect(folder,src,parts)
    good=sum(x['status']=='MATCH' for x in r['cache'].get('png',[]))
    video=sum(x.get('status')=='DERIVED_WINDOW' for x in r['media'] if isinstance(x,dict))
    if r.get('media_status') == 'NOT_VERIFIED':
        video = 'не проверено'
    msg.showinfo('Л1 · готов локальный архив',
        f'{output.name}\nРядом с программой. Ничего не отправлено.\n'
        f'PNG из кэша {good}/7. Окон с проверенным шагом времени {video}/{len(cr.GAPS)+len(SHOW)}.\n'
        f'Оригинал {r["source"]["status"]}. Части {r["source"].get("parts","SKIPPED")}.\n'
        'Состояние проверок записано в report.json. Архив содержит учебные материалы, храните его приватно.',
        parent=root)


if __name__=='__main__':
    try:
        main()
    except (ImportError,OSError,cr.Invalid,RuntimeError) as exc:
        print('Сбор не завершён. Проверьте Python с tkinter и разрешение записи рядом с программой.',file=sys.stderr)
        sys.exit(2)
