import os,sys,json,html,re,shutil,time,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import budget
import watch
import resume_queue
import folder_plan
from engine import stamp,EXT,linked,doc,directory,locked,prepare,dump,write,IntakeError
from readers import Limit,review,NAMES
import delivery as hq
import course_srt
from url_import import VideoLink, sources, download
from video_memory_v2 import paths as hq_paths, MODES
from concurrent.futures import ThreadPoolExecutor
import legacy_delivery
import video_memory

def complete_pair(answers):
    return set(answers)==set(NAMES.values()) and all(a.get('ok') is True for a in answers.values())

def local_file(p):
    if os.name=='nt':
        import ctypes
        if not p.is_absolute() or p.drive.startswith('\\\\') or ctypes.windll.kernel32.GetDriveTypeW(p.anchor) not in (2,3):
            raise IntakeError('Укажите файлы на локальном диске.')
    if linked(p):raise IntakeError('Выберите папку без ссылок.')
    return p.resolve(strict=True)

def videos(folder):
    def key(x):return [int(s) if s.isdigit() else s.casefold() for s in re.split(r'(\d+)',x.name)]
    return sorted([p for p in local_file(folder).iterdir() if p.suffix.lower() in EXT and not linked(p) and p.is_file()],key=key)

def dashboard(file,entries,limit,dual):
    esc=html.escape
    result=doc('Материалы уроков')
    run=watch.audit.get()
    if run:
        result+='<h2>Контрольный прогон · 0.5.15 L1 R3</h2><p>От старта · '+watch.clock(time.monotonic()-run.t)+' · '+('с использованием сохранённых этапов' if run.raw['cached'] else 'без обнаруженного кэша')+'</p>'
        result+='<p>Привязки — гипотезы. Совпадение номеров и времени не подтверждает правильность трактовки. Урок не зачтён.</p>'
        if run.raw.get('defer_requested'):
            result+='<p>Пользователь выбрал «Завершить позже».</p>'
        verified=run.raw.get('cache_verify')
        if verified:
            result+=f'<p>Проверка комплекта · {verified["seconds"]:.2f} с · сверено файлов {verified["files"]}</p>'
        if run.raw.get('manual_pauses'):
            result+=f'<p>Ручные паузы · {run.raw["manual_pauses"]} · {run.raw["manual_pause_s"]:.1f} с. Включены в общее время.</p>'
        marks=list(run.raw['stages'])
        result+='<details open><summary>Время этапов</summary>'
        for (label,at),(_,end) in zip(marks,marks[1:]+[['',run.raw['seconds'] if run.raw['status']!='running' else time.monotonic()-run.t]]):
            result+=f'<div>{esc(label)} · {end-at:.2f} с</div>'
        result+='</details>'
    ok=sum('folder' in row or 'url' in row for row in entries)
    result+=f'<p>Материалы готовы для {ok} из {len(entries)} · Проверено в GitHub {sum('url' in r for r in entries)}　·　'
    if dual:
        result+=f'Запусков ИИ {limit.used}'+(f' из {limit.cap}' if limit.cap is not None else ' · без лимита редактора')
    else:result+='Локальный режим · ни один урок не отправлен'
    result+='</p>'
    for entry in entries:
        result+='<article><h2>'+esc(entry['name'])+'</h2><p>'+esc(entry['state'])+'</p>'
        if entry.get('estimate'):
            result+='<p>'+esc(budget.summary(entry['estimate'])+' · '+budget.details(entry['estimate']))+'</p>'
        if 'review_time' in entry:result+=f'<p>Два разбора со сводками и паузами · {entry["review_time"]:.1f} с</p>'
        if 'send_time' in entry:result+=f'<p>Передача и проверка · {entry["send_time"]:.1f} с</p>'
        if 'used' in entry:result+=f'<p>Допущено запросов за этот проход · {entry["used"]}</p>'
        if entry.get('url'):
            result+='<nav><a href="'+esc(entry['url'])+'">Отчёт Штаба</a><a href="'+esc(entry['kb'])+'">Запись Енота</a></nav>'
        if 'folder' in entry:
            folder=Path(entry['folder'])
            result+='<nav>'+''.join(f'<a href="{esc((folder/name).as_uri())}">{title}</a>' for name,title in [('index.html','Смотреть урок'),('lesson.zip','ZIP для передачи'),('timeline.csv','Журнал')])+'</nav>'
            result+='<small>'+esc(entry['source'])+' · ZIP содержит изображения и текст урока. Проверьте приватные данные перед передачей.</small>'
            if entry.get('alignment'):result+=entry['alignment']
            if entry.get('answers'):
                result+='<section>'
                for name,r in entry['answers'].items():
                    result+='<article><h3>'+esc(name)+(' · ответ получен' if r['ok'] else ' · незавершённый разбор')+'</h3><div style="white-space:pre-wrap">'+esc(r['text'])+'</div></article>'
                    if r.get('progress'):
                        pr=r['progress']
                        result+=f'<p>{pr["parts"]}/{pr["total"]} частей · {pr["pictures"]} кадров · {pr["cues"]} реплик</p>'
                    if r.get('review'):
                        result+='<details><summary>Все части, время и кадры</summary>'
                        for part in r['review']['parts']:
                            shown=[f"{n} · {ms} мс" for n,ms in part['shown']]
                            result+=f'<details><summary>Кадры {part["first"]}–{part["last"]} · {len(part["lines"])} реплик</summary>'
                            for field,title in [('observations','Наблюдения'),('rules','Условия'),('gaps','Пробелы')]:
                                result+='<h4>'+title+'</h4><div style="white-space:pre-wrap">'+esc(part[field])+'</div>'
                            result+='<small>'+esc(' / '.join(shown))+'</small></details>'
                        result+='</details>'
                result+='</section>'
                good=[(n,r['review']['parts']) for n,r in entry['answers'].items() if r.get('ok')]
                if len(good)==2:
                    result+='<details><summary>Сопоставить оба разбора по времени</summary>'
                    for a,b in zip(good[0][1],good[1][1]):
                        t=stamp(a['shown'][0][1]/1000)
                        nums=a['lines']
                        cues=f"реплики {nums[0]}–{nums[-1]}" if nums else 'без новых реплик'
                        result+=f'<details><summary>{t} · {cues} · кадры {a["first"]}–{a["last"]}</summary><section>'
                        for name,part in ((good[0][0],a),(good[1][0],b)):
                            result+='<article><h3>'+esc(name)+'</h3>'
                            for field,title in [('observations','Что увидел'),('rules','Что проверить'),('gaps','Что упущено')]:
                                result+='<b>'+title+'</b><p style="white-space:pre-wrap">'+esc(part[field])+'</p>'
                            result+='</article>'
                        result+='</section></details>'
                    result+='</details>'
        result+='</article>'
    write(file,(result+'</main></html>').encode())

def confirmed(row,key,head,legacy=False):
    from urllib.parse import quote
    root='https://github.com/'+hq.REPO+'/blob/'+head+'/'
    kb,report=video_memory.paths(key) if legacy else hq_paths(key)
    row.update(url=root+quote(report),kb=root+quote(kb))
    row['state']+=' · Оба разбора прочитаны из main · кандидат · '+head[:10]
    try:print(row['state'],flush=True)
    except OSError:pass


def prepare_next(p,home,base,catalog=None):
    print('Подготовка ·',p.name,flush=True)
    begin=time.monotonic()
    if isinstance(p,VideoLink):
        watch.stage('Загрузка с YouTube')
        p=download(p,home)
    p=local_file(p)
    folder,meta=prepare(p,home,base,catalog)
    watch.emit('log',f'Подготовка урока всего · {time.monotonic()-begin:.1f} с')
    watch.stage('Материалы готовы',1,1,f"{meta['count']} кадров · {len(meta['cues'])} реплик")
    meta=dict(meta,_src=str(p))
    return folder,meta,round(time.monotonic()-begin,1)


def delivery_action(pending, retry_only):
    if linked(pending):
        raise IntakeError('Проверьте папку передачи. Ссылка недопустима.')
    try:
        pending.lstat()
    except FileNotFoundError:
        if retry_only:
            raise IntakeError('Для этого урока нет пакета. Новый разбор не запускался.')
        return 'review'
    if not pending.is_file():
        raise IntakeError('Вместо пакета найден другой объект. Разбор остановлен.')
    if not retry_only:
        raise IntakeError('Есть готовый пакет. Не удаляйте его. Для передачи прежнего разбора выберите «Дослать». Новые кадры туда не войдут.')
    return 'deliver'


def retry_lesson(base, path, report, entries, limit):
    from media import fingerprint, local_path
    from l1_retry import resend, PacketError
    row=entries[0]
    with locked(base):
        watch.focus(1)
        watch.stage('Сверка выбранного видео и прежнего пакета')
        src=local_path(local_file(path))
        before=src.stat()
        digest=fingerprint(src)
        after=src.stat()
        if (before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_ino,after.st_size,after.st_mtime_ns):
            raise IntakeError('Видео изменилось во время проверки.')
        def close(key):
            resume_queue.Book(base).delivered(key)
        try:
            watch.checkpoint(final=True)
            key,head,obj,note,known=resend(base,digest,hq.GitHub(),hq,directory,linked,dump,close)
        except (PacketError,IntakeError) as exc:
            msg=str(exc)
            if msg.startswith('Нужен вход GitHub'):
                msg='Не удалось подтвердить доступ. Проверьте связь и права GitHub, затем повторите досылку.'
            row['state']=msg+' · Новый разбор не начат. При конфликте сохраните обе версии для сверки.'
        except Exception:
            row['state']='Нет подтверждения передачи. Проверьте связь, права и диск, затем повторите «Дослать».'
        else:
            row.update(already=known,packet_key=key,verified_head=head,**{k:obj[k] for k in ('frames','pictures','cues')})
            row['state']=note+f" · В записи Штаба {obj['frames']} кадров, {obj['pictures']} иллюстраций, {obj['cues']} реплик"
            confirmed(row,key,head)
        watch.emit('row','url' in row,row['state'])
    return report,entries,limit


def execute(home,paths,dual=False,cap=None,send=False,whole=False,mode='study',ticket=None,*,retry_only=False):
    if retry_only and (mode!="study" or whole or not send or ticket or len(paths)!=1 or os.environ.get('ENOT_FIRST_TEST')!='1'):
        raise IntakeError('Досылка доступна только для одного урока.')
    home=home.resolve()
    base=directory(home,'EnotQuick')
    if send and not dual:raise IntakeError('Для Штаба нужны два разбора.')
    if not paths and not send:raise IntakeError('Нет видео для обработки.')
    if mode not in MODES or (cap is None and (whole or (dual and len(paths)>1))) or (
            cap is not None and (type(cap)!=int or not 1<=cap<=budget.MAX)):
        raise IntakeError('Неверный лимит.')
    limit=Limit(cap)
    entries=[dict(name=p.name,state='В очереди') for p in paths]
    report=base/('queue-'+time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:5]+'.html')
    if retry_only:
        return retry_lesson(base,paths[0],report,entries,limit)
    for exe in (('ffmpeg','ffprobe') if paths else ()):
        if not shutil.which(exe):raise IntakeError('Не найден '+exe+'. Проверьте PATH.')
    with locked(base), ThreadPoolExecutor(max_workers=1,thread_name_prefix="EnotPrep") as prep:
        book=resume_queue.Book(base)
        book.begin(paths,(dual,cap,send,whole,mode),ticket)
        if ticket:watch.emit('log','Продолжаю с последнего сохранённого этапа. Проверяю готовые материалы.')
        if paths:
            dump(base/'last.json',[str(p) for p in paths])
        catalog=course_srt.Catalog() if send else None
        def next_job(index):
            row=book.current[index]
            key=row.get('key')
            if ticket and send and key and (base/'to-hq-v2'/(key+'.json')).is_file():
                return None
            if row['phase'] in ('wait','old','unknown'):book.update(index+1,'prep')
            return watch.submit(prep,prepare_next,index+1,paths[index],home,base,catalog)
        future=next_job(0) if paths else None
        api=None
        def connection():
            nonlocal api
            if api is None:api=hq.GitHub()
            return api
        if send and not ticket and os.environ.get('ENOT_FIRST_TEST')!='1':
            for pending in sorted(directory(base,'to-hq').glob('*.json'))+sorted(directory(base,'to-hq-v2').glob('*.json')):
                legacy=pending.parent.name=='to-hq'
                row=dict(name='Повтор доставки · '+pending.stem[:12],state='Сохранённый пакет')
                entries.append(row)
                watch.stage('Повторная передача в Штаб',detail=row['name'])
                try:
                    confirmed(row,pending.stem,(legacy_delivery if legacy else hq).deliver(connection(),pending),legacy)
                except Exception as exc:
                    row['state']+=' · '+hq.message(exc)
                    print(row['state'],flush=True)
                if 'url' in row and not legacy:
                    book.delivered(pending.stem)
                watch.emit('row','url' in row,row['state'])
        print('Отчёт ·',report,flush=True)
        dashboard(report,entries,limit,dual)
        watch.emit('report',report)
        for i,(p,e) in enumerate(zip(paths,entries),1):
            if limit.gate.snapshot()[3]:
                watch.emit('log','Очередь сохранена. Следующие уроки не запущены.')
                break
            watch.focus(i)
            current=future
            saved=book.current[i-1]
            previous=saved.get('key')
            print(f'\n{i}/{len(paths)} · {p.name}',flush=True)
            if current is None:
                future=next_job(i) if i<len(paths) else None
                watch.stage('Повторная передача в Штаб')
                try:
                    pending=directory(base,'to-hq-v2')/(previous+'.json')
                    head=hq.deliver(connection(),pending)
                    e['state']='Доставлен сохранённый разбор'
                    confirmed(e,previous,head)
                except Exception as exc:e['state']='Нет подтверждения Штаба. '+hq.message(exc)
                if 'url' in e:book.delivered(previous)
                watch.emit('row','url' in e,e['state'])
                dashboard(report,entries,limit,dual)
                continue
            try:
                try:
                    folder,m,elapsed=current.result()
                finally:
                    if i<len(paths):
                        entries[i]['state']='Готовится на компьютере'
                        future=next_job(i)
                m=dict(m,mode=mode)
                if ticket and saved.get('sha',m['source_sha256'])!=m['source_sha256']:
                    raise IntakeError('Видео изменилось. Для новой записи выберите её заново в обычном списке.')
                if ticket and previous and hq.source_id(folder,m)[0]!=previous:
                    raise IntakeError('Изменились субтитры. Для новой версии выберите видео заново в обычном списке.')
                e.update(folder=str(folder),source=m['note']+(' · '+MODES[mode] if dual else ''),state=f"Готово за {elapsed} с · {m['count']} кадров в журнале · {len(m['cues'])} реплик · {len(m['picks'])} иллюстраций")
                e.update(frames=m['count'],pictures=len(m['picks']),cues=len(m['cues']))
                print(e['state'],flush=True)
                dashboard(report,entries,limit,dual)
            except Exception as exc:
                reason=str(exc) if isinstance(exc,(OSError,IntakeError)) else "Не удалось подготовить этот файл. Проверьте метки времени и формат SRT."
                e.update(state='Ошибка · '+reason)
                print(e['state'],flush=True)
            if e.get('folder'):
                if dual:
                    book.update(i,'check' if send else 'read',sha=m['source_sha256'],key=hq.source_id(folder,m)[0])
                else:
                    book.finish(i)
            if send and e.get('folder'):
                try:
                    key,captions=hq.source_id(folder,m)
                    pending=directory(base,'to-hq-v2')/(key+'.json')
                    delivery_action(pending,False)
                    watch.stage('Сверка с базой Штаба')
                    head,known=hq.retry(lambda:hq.existing(connection(),key))
                    if known is not None:
                        e['already']=True
                        e['state']+=' · В Штабе уже есть пакет. Новая подборка не отправлена'
                        confirmed(e,key,head)
                        book.finish(i)
                        watch.emit('row',True,'Прежняя запись в Штабе. Новые кадры не проверены')
                        dashboard(report,entries,limit,dual)
                        continue
                except Exception as exc:
                    e['state']+=' · '+(str(exc) if isinstance(exc,IntakeError) else 'Не удалось проверить передачу. Новый разбор не начат.')
                    watch.emit('row',False,e['state'])
                    dashboard(report,entries,limit,dual)
                    continue
            if dual and e.get('folder'):
                book.update(i,'read')
                start_used=limit.used
                limit.forecast=None
                try:
                    reading=time.monotonic()
                    watch.stage('Разбор урока')
                    e['answers']=review(folder,m,limit)
                    e['review_time']=time.monotonic()-reading
                    compare_links(e,m,folder)
                    watch.emit('log',f"Два разбора со сводками и паузами · {e['review_time']:.1f} с")
                    e.update(estimate=limit.forecast,used=limit.used-start_used)
                except Exception as exc:
                    e['review_time']=time.monotonic()-reading
                    e['state']+=' · Не удалось собрать части. '+hq.message(exc)
                    print(e['state'],flush=True)
                    watch.emit('row',False,e['state'])
                    dashboard(report,entries,limit,dual)
                    continue
                for name,r in e['answers'].items():
                    print(name,'·','ответ получен' if r['ok'] else r['text'],flush=True)
                if send:
                    if complete_pair(e['answers']):
                        book.update(i,'send')
                        try:
                            sending=time.monotonic()
                            watch.stage('Передача в Штаб и проверка записи')
                            key,captions=hq.source_id(folder,m)
                            pending=hq.queue(base,hq.compose(m,captions,e['answers']))
                            watch.checkpoint(final=True)
                            head=hq.deliver(connection(),pending)
                            e['send_time']=time.monotonic()-sending
                            watch.emit('log',f"Передача и проверка · {e['send_time']:.1f} с")
                            confirmed(e,key,head)
                        except Exception as exc:
                            e['send_attempt_s']=time.monotonic()-sending
                            e['state']+=' · Нет подтверждения Штаба. '+hq.message(exc)
                            print(e['state'],flush=True)
                    else:
                        e['state']+=' · Нет двух полных ответов. Успешные этапы сохранены. В Штаб не отправлено.'
                if ('url' in e if send else complete_pair(e['answers'])):
                    book.finish(i)
            watch.emit('row',('url' if send else 'folder') in e,e['state'])
            dashboard(report,entries,limit,dual)
    return report,entries,limit

def accounts(root):
    import tkinter as tk
    import tempfile,subprocess,webbrowser,threading
    from tkinter import ttk,messagebox
    from readers import check,program,env
    win=tk.Toplevel(root)
    win.title('Енот · подключения')
    win.transient(root)
    win.grab_set()
    p=ttk.Frame(win,padding=18)
    p.pack()
    ttk.Label(p,text='Проверка входа не отправляет уроки и не запускает модели. Для первого входа следуйте подсказкам в отдельном окне. Если программы нет, откройте инструкцию. После установки перезапустите Fast.cmd.',wraplength=490).grid(row=0,column=0,columnspan=3,sticky='w',pady=(0,12))
    specs=[('A','Codex CLI',['login'],'https://developers.openai.com/codex/cli/'),
           ('B','Claude Code',['auth','login'],'https://code.claude.com/docs/en/quickstart'),
           ('G','GitHub CLI',['auth','login','--web','--hostname','github.com','--git-protocol','https'],'https://cli.github.com/')]
    def login(side,args,url):
        try:
            exe=hq.binary('gh') if side=='G' else program(side)
            if not exe:raise IntakeError('Установите GitHub CLI.')
            subprocess.Popen([exe,*args],cwd=tempfile.gettempdir(),env=env(),creationflags=subprocess.CREATE_NEW_CONSOLE)
        except (OSError,IntakeError):
            if messagebox.askyesno('Установка','Клиент не запустился. Открыть официальную инструкцию?',parent=win):
                webbrowser.open(url)
    for i,(side,name,args,url) in enumerate(specs,1):
        ttk.Label(p,text=name).grid(row=i,column=0,sticky='w')
        ttk.Button(p,text='Войти',command=lambda k=side,a=args,u=url:login(k,a,u)).grid(row=i,column=1,pady=3)
        ttk.Button(p,text='Инструкция',command=lambda u=url:webbrowser.open(u)).grid(row=i,column=2)
    status=tk.StringVar(value='GitHub также можно подключить через сохранённый вход Git для Windows.')
    ttk.Label(p,textvariable=status,wraplength=490).grid(row=4,column=0,columnspan=3,sticky='w',pady=12)
    def inspect():
        result=[]
        def work():
            for side,name,_,_ in specs:
                try:
                    if side=='G':hq.snapshot(hq.GitHub())
                    else:check(side)
                    result.append(name+' · вход подтверждён')
                except Exception as exc:
                    result.append(name+' · '+hq.message(exc))
        worker=threading.Thread(target=work,daemon=True)
        btn.config(state='disabled')
        worker.start()
        def tick():
            if not win.winfo_exists():return
            active=worker.is_alive()
            status.set('\n'.join(result+(['Проверяю…'] if active else [])))
            if active:win.after(250,tick)
            else:btn.config(state='normal')
        tick()
    btn=ttk.Button(p,text='Проверить',command=inspect)
    btn.grid(row=5,column=0,sticky='w')
    ttk.Button(p,text='Вернуться',command=win.destroy).grid(row=5,column=2)
    inspect()


def compare_links(entry,meta,folder):
    from engine import pic
    frames={p['i']:p['t'] for p in meta['picks']}
    by_name={k:set(map(tuple,r['progress'].get('links',()))) for k,r in entry['answers'].items()}
    if not set(NAMES.values()).issuperset(by_name):raise IntakeError('Неизвестная сторона разбора.')
    per_side=[]
    for name in NAMES.values():
        by_name.setdefault(name,set())
        per_side.append(entry['answers'].get(name,{}).get('progress',{}).get('by_part',{}))
    mutual=set.intersection(*(set(by_part) for by_part in per_side))
    matched=[{pair for part in mutual for pair in source[part]} for source in per_side]
    comparable=set.union(*matched)
    common=set.intersection(*by_name.values())
    union=set.union(*by_name.values())
    used={n for n,i in union}
    missed=[c for c in meta['cues'] if c['number'] not in used]
    entry['audit']=dict(common=len(common),different=len(union-common),unlinked=len(missed),
                       no_links={k:sorted(r['progress'].get('empty_parts',[])) for k,r in entry['answers'].items()})
    entry['audit'].update(shared_parts=len(mutual),only_in_shared_parts=len(comparable-common),
                          without_peer=len(union-comparable))
    text=[f'<h3>Проверка привязок</h3><p>Одинаковых пар у двух моделей · {len(common)}. У одной модели · {len(union-common)}. Реплик без пары · {len(missed)}. Часть речи может не относиться к графику.</p>']
    text.append(f'<p>Частей, готовых у обоих · {len(mutual)}. Разные пары на общих частях · {len(comparable-common)}. Вне общего охвата · {len(union-comparable)}.</p>')
    if not complete_pair(entry['answers']):text.append('<p>Разбор неполный. Сравнение предварительное.</p>')
    for matches,title in ((comparable-common,'Разные привязки на общих участках'),(union-comparable,'Вторая сторона не завершила участок'),(common,'Совпали номера реплики и кадра')):
        text.append(f'<details><summary>{title} · {len(matches)}</summary>')
        for n,i in sorted(matches):
            cue=meta['cues'][n-1]
            who=' + '.join(k for k,x in by_name.items() if (n,i) in x)
            delta=frames[i]-cue['start_ms']/1000
            url=html.escape((folder/pic(i)).as_uri())
            text.append(f'<p>{html.escape(who)} · №{n} · {html.escape(cue["stamp"])} · <a href="{url}" target="_blank" rel="noopener">кадр {i} · {stamp(frames[i])}</a> · {delta:+.2f} с от начала реплики<br>{html.escape(cue["text"])}</p>')
        text.append('</details>')
    text.append('<details><summary>Реплики без привязки</summary>')
    text.extend('<p>№{} · {} · {}</p>'.format(c['number'],html.escape(c['stamp']),html.escape(c['text'])) for c in missed)
    entry['alignment']=''.join(text)+'</details>'

def publish_stats(api,record,run_id):
    from urllib.parse import quote
    from base64 import b64encode
    assert re.fullmatch('[0-9a-f]{32}',run_id)
    name='отчёты/замеры-редактора/L1-'+run_id+'.json'
    raw=json.dumps(record,ensure_ascii=False,indent=2).encode()
    _,fetch=hq.snapshot(api)
    old=fetch(name)
    if old is None:
        api('PUT','/contents/'+quote(name),dict(message='Енот · замер L1 '+run_id[:10],branch='main',content=b64encode(raw).decode()))
    _,fetch=hq.snapshot(api)
    if fetch(name)!=raw:raise IntakeError('Замер записан только локально.')

def benchmark(home,*args,send_metrics=False,retry_only=False):
    run_id=uuid.uuid4().hex
    base=directory(home,'EnotQuick')
    run=watch.Run(base/('L1-'+run_id+'.json'))
    token=watch.audit.set(run)
    power=None
    if os.name=='nt':
        import ctypes
        power=ctypes.windll.kernel32.SetThreadExecutionState
        power(0x80000001)
    try:
        watch.stage('Проверка входа')
        if args[1] and not retry_only:
            from readers import check
            for side in ('A','B'):check(side)
        if args[3] and not retry_only:hq.retry(lambda:hq.snapshot(hq.GitHub()))
        report,rows,limit=execute(home,*args,retry_only=retry_only)
        gate=budget.current.get()
        if gate is not None:gate.finish_pause()
        row=rows[0]
        sent='url' in row
        if retry_only or row.get('already') or 'folder' not in row and sent:run.raw['cached']=True
        run.raw.update({k:row[k] for k in ('frames','pictures','cues','audit','review_time','send_time','send_attempt_s') if k in row})
        if retry_only:
            run.raw.update(action='retry_only',counts_source='verified_remote' if sent else 'none')
            if sent:run.raw.update(packet_key=row['packet_key'],verified_head=row['verified_head'])
        run.raw.update(status='already_present' if row.get('already') else 'candidate_read_back' if sent else 'incomplete',
                       fresh=bool(sent and not run.raw['cached'] and 'review_time' in row and 'send_time' in row),
                       semantic_quality='unverified')
        try:
            run.flush()
            watch.emit('log','От запуска до результата · '+watch.clock(run.raw['seconds'])+' · '+run.path.name)
        except OSError:
            if not retry_only:raise
            watch.emit('log','Не удалось сохранить местный замер. Проверьте диск.')
        try:
            dashboard(report,rows,limit,args[1])
        except OSError:
            if not retry_only:raise
            report=None
            watch.emit('log','Местный отчёт не записан. После проверки диска повторите «Дослать».')
        if send_metrics and args[3] and not retry_only:
            try:
                hq.retry(lambda:publish_stats(hq.GitHub(),run.raw,run_id))
                watch.emit('log','Замер проверен в закрытом GitHub.')
            except Exception:
                watch.emit('log','Не подтверждена доставка замера. Локальный файл · '+run.path.name)
        return report,rows,limit
    finally:
        gate=budget.current.get()
        if gate is not None:gate.finish_pause()
        if power:power(0x80000000)
        watch.audit.reset(token)
        if run.raw['status']=='running':
            run.raw['status']='interrupted'
            run.flush()


def ui(home,ready=None):
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    root=tk.Tk()
    title='Енот · Видео 0.5.15 L1 R3 · контрольный прогон'
    root.title(title)
    root.geometry('740x'+str(min(785,root.winfo_screenheight()-95)))
    root.minsize(540,450)
    root.configure(background='#f4f6f9')
    panel=ttk.Frame(root,padding=22)
    report_dir=directory(home,'EnotQuick')
    chosen=tk.StringVar()
    publish=tk.BooleanVar(value=True)
    def pick():
        raw=filedialog.askopenfilename(parent=root,title='1. Лекція Структура ринку',filetypes=[('Видео','*.mp4 *.mkv *.webm')])
        if raw:chosen.set(raw)
    def suggest():
        try:
            last=report_dir/'last.json'
            if last.is_file() and not linked(last):
                f=Path(json.loads(last.read_bytes())[0])
                if f.is_absolute() and not f.drive.startswith(chr(92)) and f.is_file():return str(f)
            folder=Path(r'D:\Рабочий стол\Crypto\курс-видео')
            found=[f for f in folder.glob('1. Лекція Структура ринку.*') if f.suffix.lower() in EXT and f.is_file()]
            if len(found)==1:return str(found[0])
        except Exception:pass
        return ''
    chosen.set(suggest())
    def last_report():
        last=max(report_dir.glob('queue-*.html'),key=lambda p:p.stat().st_mtime,default=None)
        if last:os.startfile(str(last))
        else:os.startfile(str(report_dir))
    def start(retry_only=False):
        if not chosen.get():pick()
        if not chosen.get():return
        try:
            path=local_file(Path(chosen.get()))
            if path.suffix.lower() not in EXT or not path.is_file():raise IntakeError('Выберите локальное видео.')
        except Exception as exc:
            messagebox.showerror('Видео',str(exc),parent=root)
            return
        if retry_only and not messagebox.askyesno('Дослать', 'Передать в закрытый Штаб прежний пакет выбранного урока без нового разбора? Новые кадры не добавятся. Если пакета нет, только проверить запись в Штабе.',parent=root):return
        send_metrics=publish.get() and not retry_only
        panel.pack_forget()
        progress=ttk.Frame(root,padding=12)
        progress.pack(fill='both',expand=True)
        def back():
            root.protocol('WM_DELETE_WINDOW',root.destroy)
            progress.destroy()
            root.title(title)
            panel.pack(fill='both',expand=True)
        def measured(*args):
            try:return benchmark(*args,send_metrics=send_metrics,retry_only=retry_only)
            except Exception as exc:
                if isinstance(exc,(OSError,IntakeError)):raise
                raise IntakeError('Проверка прервана. Проверьте Подключения и повторите запуск. '+type(exc).__name__) from exc
        watch.show(root,progress,home,measured,([path],True,None,True,False,'study'),back)
    panel.pack(fill='both',expand=True)
    def label(text,color='#253e55',font=('Segoe UI',11)):
        ttk.Label(panel,text=text,wraplength=490,justify='left',foreground=color,font=font).pack(anchor='w',pady=5)
    label('01   /   Структура рынка','#087768',('Segoe UI',18,'bold'))
    label('Проверка видео и 2 324 реплик, разбор графиков, передача в Штаб.')
    line=ttk.Frame(panel)
    line.pack(fill='x',pady=8)
    ttk.Button(line,text='Выбрать видео',command=pick).pack(side='right',padx=4)
    ttk.Entry(line,textvariable=chosen,state='readonly').pack(fill='x',expand=True,side='left')
    label('Время считаем после нажатия «Начать». После 0.5.15 L1 будут заново собраны PNG и архив. Ответы L1 подойдут только для совпадающих частей. Возможен повтор запросов.')
    label('Кадры и текст получат Codex и Claude Code. Оба разбора отправятся в закрытый myenotshop/Crypto как кандидат. Действуют квоты сервисов, возможны расходы. Внутреннего лимита на один урок нет.','#81501c')
    ttk.Checkbutton(panel,text='Сохранить также время и счётчики в закрытом GitHub',variable=publish).pack(anchor='w',pady=8)
    ttk.Button(panel,text='Начать разбор и передать в Штаб',command=start).pack(fill='x',pady=8,ipady=6)
    ttk.Button(panel,text='Дослать',command=lambda:start(True)).pack(side='left',padx=4)
    ttk.Button(panel,text='Открыть отчёт',command=last_report).pack(side='left')
    ttk.Button(panel,text='Папка замеров',command=lambda:os.startfile(str(report_dir))).pack(side='left',padx=8)
    ttk.Button(panel,text='Подключения',command=lambda:accounts(root)).pack(side='right')
    if ready:root.after_idle(ready)
    root.mainloop()

def start_editor(home):
    # The short-lived console launcher returns only after the new window is ready.
    if os.name!='nt':
        return ui(home)
    import subprocess,tempfile
    if len(sys.argv)==3 and sys.argv[1]=='--window':
        signal=Path(sys.argv[2])
        return ui(home,lambda:signal.touch(exist_ok=False))
    with tempfile.TemporaryDirectory() as tmp:
        signal=Path(tmp)/'ready'
        try:
            child=subprocess.Popen([sys.executable,'-I','-B','-X','utf8',str(Path(__file__).resolve()),'--window',str(signal)],
                stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,close_fds=True)
        except OSError:
            return ui(home)
        while not signal.exists():
            if child.poll() is not None:
                if child.returncode:return ui(home)
                break
            time.sleep(.08)


if __name__=='__main__':
    try:
        os.environ['ENOT_FIRST_TEST']='1'
        start_editor(directory(local_file(Path(os.environ['LOCALAPPDATA'])),'EnotL1-015'))
    except Exception as exc:
        print("Ошибка ·",str(exc),flush=True)
        raise SystemExit(2)
