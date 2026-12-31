class VideoQueue:
    def __init__(self,home,folder):
        self.home=home
        self.base=home/'EnotL1-015'/'EnotQuick'
        self.path=folder/'videos.json'
        self.lock=threading.RLock()
        self.busy=False
        self.stop=threading.Event()
        self.cancelled=threading.Event()
        self.active=None
        self.generation=uuid.uuid4().hex
        self.started=None
        self.note=''
        old=folder.parent/'v4.4'/'videos.json'
        if not old.exists():old=folder.parent/'v4.3'/'videos.json'
        self.rows=read(self.path) if regular(self.path) else []
        if not self.path.exists() and regular(old):
            self.rows=read(old)
            for row in self.rows:
                if row['state']!='ok':row.update(state='halted',note='Перенесено без автозапуска')
            save(self.path,self.rows)
        for x in self.rows:
            if x['state']=='run':x.update(state='wait',note='Прервано · продолжить с проверкой кэша')
    def state(self):
        with self.lock:
            return dict(busy=self.busy,token=self.generation,note=self.note,elapsed=int(time.monotonic()-self.started) if self.busy else None,rows=[dict(name=Path(x['src']).name,state=x['state'],note=x['note']) for x in self.rows])
    def start(self,names,voice=False):
        with self.lock:
            need(not self.busy,'Редактор занят.')
            if names:
                files=[]
                for name in names:
                    p=local(Path(name))
                    need(regular(p) and p.suffix.lower() in ('.mp4','.webm','.mkv'),'Выберите обычные файлы MP4, WebM или MKV.')
                    files.append(p)
                keys=set()
                for p in files:
                    key=(p.stat().st_dev,p.stat().st_ino) if p.stat().st_ino else str(p)
                    if key in keys:continue
                    keys.add(key)
                    prior=next((x for x in self.rows if Path(x['src'])==p),None)
                    if prior:prior.update(voice=voice,state='wait',note='Проверка сохранённого комплекта')
                    else:self.rows.append(dict(src=str(p),voice=voice,state='wait',note='В очереди'))
            else:
                for row in self.rows:
                    if row['state']=='error':row.update(state='wait',note='Повтор подготовки')
            need(any(x['state']=='wait' for x in self.rows),'Все видео подготовлены.')
            save(self.path,self.rows)
            self.generation=uuid.uuid4().hex;self.started=time.monotonic();self.busy=True;self.cancelled.clear();self.stop.clear();self.note='Подготовка'
            threading.Thread(target=self.run,daemon=True).start()
    def run(self):
        try:
            with exclusive(self.base),tempfile.TemporaryDirectory() as root:
                raw=base64.b64decode(EDITOR)
                need(sha(raw)==EDITOR_SHA,'Повреждён видеоредактор.')
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    need(all(re.fullmatch('[a-zA-Z0-9_]+[.]py',n) for n in z.namelist()),'Проверьте состав редактора.')
                    z.extractall(root)
                for i,row in enumerate(self.rows):
                    with self.lock:
                        if self.stop.is_set():break
                        if row['state']!='wait':continue
                        row.update(state='run',note='Запуск');save(self.path,self.rows)
                        self.note='Видео %d из %d'%(i+1,len(self.rows))
                    try:
                        src=local(Path(row['src']))
                        need(regular(src),'Видео перемещено.')
                        args=[sys.executable,'-I','-B','-X','utf8','video_worker.py',str(self.base.parent),str(self.base),str(src),'1' if row.get('voice') else '0']
                        hit=False;result={};issue=''
                        with self.lock:
                            if self.cancelled.is_set():raise InterruptedError('Остановлено')
                            child=self.active=OwnedVideo(args,root)
                        try:
                            proc=child.proc
                            with proc.stdout:
                                for line in proc.stdout:
                                    msg=json.loads(line)
                                    if 'note' in msg:row['note']=msg['note']
                                    if 'result' in msg:result=msg
                                    if 'error' in msg:issue=msg['error']
                                    hit=hit or msg.get('hit',False)
                            need(proc.wait()==0 and result,issue or 'Редактор прервал обработку.')
                        finally:
                            with self.lock:
                                if child.proc.poll() is None:child.halt();child.proc.wait()
                                child.close();self.active=None
                        file=local(Path(result['result']))
                        need(file.is_relative_to(self.base) and regular(file) and file.name=='index.html','Проверьте результат.')
                        row.update(state='ok',output=str(file),note=('Из кэша · ' if hit else '')+result['note'])
                    except Exception as e:
                        if self.cancelled.is_set():row.update(state='halted',note='Остановлено')
                        else:row.update(state='error',note=describe(e))
                    with self.lock:save(self.path,self.rows)
                self.note='Остановлено · готовые файлы сохранены' if self.cancelled.is_set() else 'Пауза' if self.stop.is_set() else 'Обработано · '+str(sum(x['state']=='ok' for x in self.rows))+' из '+str(len(self.rows))
        except Exception as e:self.note=describe(e)
        finally:
            with self.lock:
                if self.cancelled.is_set():
                    for row in self.rows:
                        if row['state'] in ('run','wait','error'):row.update(state='halted',note='Остановлено · выбери файл для нового запуска')
                    self.note='Остановлено · готовые файлы сохранены'
                self.busy=False
                save(self.path,self.rows)
    def action(self,cmd,obj):
        if cmd=='video-open':
            x=self.rows[int(obj['id'])]
            p=local(Path(x['output']))
            need(x['state']=='ok' and p.is_relative_to(self.base) and regular(p) and p.name=='index.html','Проверьте путь отчёта.')
            os.startfile(str(p))
        elif cmd in ('video-stop','video-pause'):
            with self.lock:
                need(obj.get('token')==self.generation,'Окно устарело. Проверь текущую очередь.')
                self.stop.set()
                if cmd=='video-stop':
                    self.cancelled.set()
                    self.note='Останавливаю редактор'
                    if self.active:self.active.halt()
                    if not self.busy:
                        for row in self.rows:
                            if row['state'] in ('wait','run','error'):row.update(state='halted',note='Остановлено')
                        self.note='Остановлено';save(self.path,self.rows)
                elif self.busy and not self.cancelled.is_set():self.note='Пауза после текущего видео'
        elif cmd=='video-resume':self.start([])
        elif cmd in ('video-files','video-folder'):
            names=picker(cmd)
            if not names:return {}
            if cmd=='video-folder':
                names=sorted([p for p in local(Path(names)).iterdir() if regular(p) and p.suffix.lower() in ('.mp4','.webm','.mkv')],
                    key=lambda p:[int(s) if s.isdigit() else s.casefold() for s in re.split(r'(\d+)',p.name)])
                need(names,'В папке нет видео MP4, MKV, WebM.')
            self.start(names,obj.get('voice') is True)
        return {}
