class VideoQueue:
    def __init__(self,home,folder):
        self.home=home
        self.base=home/'EnotL1-015'/'EnotQuick'
        self.path=folder/'videos.json'
        self.lock=threading.RLock()
        self.busy=False
        self.stop=threading.Event()
        self.note=''
        self.rows=read(self.path) if regular(self.path) else []
        for x in self.rows:
            if x['state']=='run':x.update(state='wait',note='Прервано · продолжить с проверкой кэша')
    def state(self):
        with self.lock:
            return dict(busy=self.busy,note=self.note,rows=[dict(name=Path(x['src']).name,state=x['state'],note=x['note']) for x in self.rows])
    def start(self,names):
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
                    if prior:prior.update(state='wait',note='Проверка сохранённого комплекта')
                    else:self.rows.append(dict(src=str(p),state='wait',note='В очереди'))
            else:
                for row in self.rows:
                    if row['state']=='error':row.update(state='wait',note='Повтор подготовки')
            need(any(x['state']=='wait' for x in self.rows),'Все видео подготовлены.')
            save(self.path,self.rows)
            self.busy=True;self.stop.clear();self.note='Подготовка'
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
                    if self.stop.is_set():break
                    if row['state']!='wait':continue
                    row.update(state='run',note='Запуск');save(self.path,self.rows)
                    self.note='Видео %d из %d'%(i+1,len(self.rows))
                    try:
                        src=local(Path(row['src']))
                        need(regular(src),'Видео перемещено.')
                        args=[sys.executable,'-I','-B','-X','utf8','video_worker.py',str(self.base.parent),str(self.base),str(src)]
                        hit=False;result={};issue=''
                        with subprocess.Popen(args,cwd=root,stdin=subprocess.DEVNULL,stderr=subprocess.DEVNULL,stdout=subprocess.PIPE,
                              env=env(),creationflags=HIDE) as proc:
                            for line in proc.stdout:
                                msg=json.loads(line)
                                if 'note' in msg:row['note']=msg['note']
                                if 'result' in msg:result=msg
                                if 'error' in msg:issue=msg['error']
                                hit=hit or msg.get('hit',False)
                            need(proc.wait()==0 and result,issue or 'Редактор прервал обработку.')
                        file=local(Path(result['result']))
                        need(file.is_relative_to(self.base) and regular(file) and file.name=='index.html','Проверьте результат.')
                        row.update(state='ok',output=str(file),note=('Из кэша · ' if hit else '')+result['note'])
                    except Exception as e:row.update(state='error',note=describe(e))
                    save(self.path,self.rows)
                self.note='Пауза' if self.stop.is_set() else 'Обработано · '+str(sum(x['state']=='ok' for x in self.rows))+' из '+str(len(self.rows))
        except Exception as e:self.note=describe(e)
        finally:self.busy=False
    def action(self,cmd,obj):
        if cmd=='video-open':
            x=self.rows[int(obj['id'])]
            p=local(Path(x['output']))
            need(x['state']=='ok' and p.is_relative_to(self.base) and regular(p) and p.name=='index.html','Проверьте путь отчёта.')
            os.startfile(str(p))
        elif cmd=='video-stop':self.stop.set();self.note='Пауза после текущего видео'
        elif cmd=='video-resume':self.start([])
        elif cmd in ('video-files','video-folder'):
            names=picker(cmd)
            if not names:return {}
            if cmd=='video-folder':
                names=sorted([p for p in local(Path(names)).iterdir() if regular(p) and p.suffix.lower() in ('.mp4','.webm','.mkv')],
                    key=lambda p:[int(s) if s.isdigit() else s.casefold() for s in re.split(r'(\d+)',p.name)])
                need(names,'В папке нет видео MP4, MKV, WebM.')
            self.start(names)
        return {}
