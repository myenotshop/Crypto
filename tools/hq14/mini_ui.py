
def describe(error):
    if isinstance(error,InterruptedError):return str(error)
    if isinstance(error,ValueError):return str(error)[:210]
    if isinstance(error,subprocess.TimeoutExpired):return 'FFmpeg не завершил этап вовремя. Отчёт о скорости не создан.'
    if isinstance(error,subprocess.CalledProcessError):return 'FFmpeg завершился с ошибкой. Проверьте версию и свободное место.'
    if isinstance(error,(zipfile.BadZipFile,KeyError,EOFError)):return 'Архив повреждён или выбран другой ZIP. Нужен L1-00.zip.'
    if isinstance(error,PermissionError):return 'Нет доступа к файлу. Распакуйте программу в отдельную папку с правом записи.'
    if isinstance(error,OSError):return 'Ошибка чтения или записи. Проверьте место на диске и доступ к папке.'
    return 'Проверка остановлена ('+type(error).__name__+').'
def origin(base):
    for folder in (base,base.parent):
        p=folder/'L1-00.zip'
        if local(p):return p
    return None
def memory():
    if os.name!='nt':return None
    import ctypes
    class Status(ctypes.Structure):
        _fields_=[('length',ctypes.c_uint32),('load',ctypes.c_uint32)]+[(x,ctypes.c_uint64) for x in ('total','free','page','available','virtual','vfree','ext')]
    m=Status()
    m.length=ctypes.sizeof(m)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):return None
    return m.free//1048576
def export_slice(images,start,end,out):
    seq=[row for p in PILOT for row in p['frames']]
    check(0<=start<=end<len(seq),'Проверьте начало и конец выделения.')
    with zipfile.ZipFile(out,'x') as z:
        for i,t in seq[start:end+1]:
            z.writestr('frames/f%08d.png'%i,images[i])
        z.writestr('selection.json',json.dumps(dict(build=VERSION,source_index=ID,frames_ms=seq[start:end+1],
              note='Selected original PNGs only. Not continuous video.'),indent=2))
    with zipfile.ZipFile(out) as z:
        check(z.testzip() is None and all(z.read('frames/f%08d.png'%i)==images[i] for i,t in seq[start:end+1]),'Проверка копии не пройдена.')
def gui():
    import base64
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    root=tk.Tk()
    root.title('Енот   /   Видеоредактор   •   0.5.16 Pilot')
    root.configure(bg='#eff3f8')
    root.resizable(True,True)
    base=Path(__file__).resolve().parent
    events=queue.Queue()
    stop=threading.Event()
    state=dict(active=False,images=None,result=None,path=origin(base),closing=False)
    paper='#ffffff'
    ink='#132b41'
    muted='#4d6475'
    accent='#006e63'
    def label(parent,text,size=10,colour=ink,bold=False,**kw):
        return tk.Label(parent,text=text,bg=parent.cget('bg'),fg=colour,anchor='w',
                font=('Segoe UI',size,'bold' if bold else 'normal'),**kw)
    def button(parent,text,fn,primary=False):
        return tk.Button(parent,text=text,command=fn,bg=accent if primary else '#e9eff5',
             fg=paper if primary else ink,font=('Segoe UI',10,'bold'),activebackground='#c2e6df',
             activeforeground=ink,relief='flat',padx=12,pady=6,cursor='hand2')
    head=tk.Frame(root,bg='#132b41',padx=20,pady=14)
    head.pack(fill='x')
    label(head,'ЕНОТ    /    Л1    •    Структура ринку',15,paper,True).pack(side='left')
    label(head,'0.5.16   /   ЛОКАЛЬНЫЙ ТЕСТ',9,'#8de1d0',True).pack(side='right')
    panel=tk.Frame(root,bg=paper,padx=18,pady=14)
    panel.pack(padx=16,pady=(15,8),fill='both',expand=True)
    label(panel,'Сравнение скорости подготовки кадров',14,ink,True).pack(fill='x')
    label(panel,'126 кадров   •   33 листа   •   4 пары замеров   •   без вызовов ИИ',10,muted).pack(fill='x',pady=(2,10))
    top=tk.Frame(panel,bg=paper)
    top.pack(fill='x')
    def choose():
        name=filedialog.askopenfilename(parent=root,title='Выберите первый архив Л1',filetypes=[('Л1','*.zip')])
        if name:
            state['path']=Path(name)
            source.config(text=Path(name).name)
        return bool(name)
    browse=button(top,'Выбрать архив',choose)
    browse.pack(side='left')
    source=label(top,state['path'].name if state['path'] else 'Нужен L1-00.zip',10,muted)
    source.pack(side='left',padx=12)
    status=label(panel,'Нажмите «Начать тест». Если нужно, выберите L1-00.zip.',11,ink,True,wraplength=605,justify='left')
    status.pack(fill='x',pady=(16,6))
    bar=ttk.Progressbar(panel,maximum=8,length=570)
    bar.pack(fill='x',pady=(0,9))
    results={}
    for k in 'AB':
        line=tk.Frame(panel,bg='#f3f6f9',padx=9,pady=6)
        line.pack(fill='x',pady=2)
        label(line,MODES[k],10,ink,True).pack(side='left')
        results[k]=label(line,'—',10,muted)
        results[k].pack(side='right')
    summary=label(panel,'Скорость полного урока и работа моделей здесь не измеряются.',10,muted,wraplength=605,justify='left')
    summary.pack(fill='x',pady=(10,4))
    detail=label(panel,'Исходный ZIP и кэш остаются без изменений.',10,muted,wraplength=600,justify='left')
    detail.pack(fill='x')
    def open_folder():
        if state['result'] and os.name=='nt':
            try:os.startfile(str(state['result'].parent))
            except OSError:messagebox.showinfo('Папка отчёта',str(state['result'].parent),parent=root)
    def viewer():
        if not state['images']:return
        w=tk.Toplevel(root)
        w.title('Л1   /   Просмотр и отбор кадров')
        w.configure(bg=paper)
        seq=[row for p in PILOT for row in p['frames']]
        v=tk.IntVar(w,value=1)
        marks=[1,126]
        caption=label(w,'',11,ink,True)
        caption.pack(fill='x',padx=14,pady=6)
        image=tk.Label(w,bg='#132b41')
        image.pack()
        scale=max(3,(2560+max(1,w.winfo_screenwidth()-100)-1)//max(1,w.winfo_screenwidth()-100),
                   (1376+max(1,w.winfo_screenheight()-315)-1)//max(1,w.winfo_screenheight()-315))
        def display(*_):
            k=v.get()
            i,t=seq[k-1]
            raw=tk.PhotoImage(master=w,data=base64.b64encode(state['images'][i]),format='png')
            image.picture=raw.subsample(scale)
            image.configure(image=image.picture)
            caption.config(text=f'{k} / 126      Кадр {i}      {t//3600000:02d}:{t//60000%60:02d}:{t//1000%60:02d}.{t%1000:03d}')
        v.trace_add('write',display)
        tk.Scale(w,from_=1,to=126,variable=v,orient='horizontal',showvalue=False,bg=paper,
                 highlightthickness=0).pack(fill='x',padx=12)
        controls=tk.Frame(w,bg=paper,padx=12,pady=6)
        controls.pack(fill='x')
        selection=label(w,'Выбраны кадры 1–126. Копия без звука, только выбранные PNG.',10,muted)
        selection.pack(fill='x',padx=14,pady=(0,8))
        def mark(n):
            marks[n]=v.get()
            if marks[0]>marks[1]:marks[1-n]=marks[n]
            selection.config(text=f'Выбраны кадры {marks[0]}–{marks[1]}. В копии только PNG и времена.')
        def write_slice():
            target=filedialog.asksaveasfilename(parent=w,defaultextension='.zip',initialfile='L1-Frames.zip',
                        filetypes=[('ZIP','*.zip')],title='Новая локальная копия кадров')
            if not target:return
            try:
                export_slice(state['images'],marks[0]-1,marks[1]-1,Path(target))
                selection.config(text='Копия проверена. '+Path(target).name)
            except FileExistsError:messagebox.showerror('Файл уже есть','Укажите новое имя. Перезапись отключена.',parent=w)
            except Exception as e:messagebox.showerror('Отбор',describe(e),parent=w)
        def move(k):v.set(max(1,min(126,v.get()+k)))
        for title,cmd in [('←',lambda:move(-1)),('→',lambda:move(1)),('Начало',lambda:mark(0)),
                          ('Конец',lambda:mark(1)),('Сохранить кадры',write_slice)]:
            button(controls,title,cmd).pack(side='left',padx=3)
        w.bind('<Left>',lambda e:move(-1))
        w.bind('<Right>',lambda e:move(1))
        display()
        w.grab_set()
    def worker(path):
        try:
            ff=lookup(base)
            free=memory()
            if free is not None:check(free>=1500,'Меньше 1,5 ГиБ свободной памяти. Закройте лишние приложения.')
            check(shutil.disk_usage(tempfile.gettempdir()).free>400*1024**2,'Освободите 400 МБ для временных файлов.')
            report=bench(path,ff,stop,lambda *args:events.put(args))
            report['free_mib_before']=free
            check_stop(stop)
            try:out=save(base,report)
            except OSError:out=save(path.parent,report)
            events.put(('complete',out,report))
        except Exception as e:events.put(('error',describe(e)))
    def controls(active):
        state['active']=active
        for b in (browse,start):b.config(state='disabled' if active else 'normal')
        cancel.config(state='normal' if active else 'disabled')
        folder.config(state='normal' if state['result'] and not active else 'disabled')
        inspect.config(state='normal' if state['images'] and not active else 'disabled')
    def begin():
        if state['active'] or (not state['path'] and not choose()):return
        stop.clear()
        state.update(images=None,result=None,times={'A':[],'B':[]})
        bar['value']=0
        for item in results.values():item.config(text='—')
        status.config(text='Подготовка…',fg=ink)
        summary.config(text='Сравниваю режимы на одних и тех же кадрах.',fg=muted)
        detail.config(text='Можно остановить после текущей группы. Отправки данных нет.')
        controls(True)
        threading.Thread(target=worker,args=(state['path'],),daemon=False).start()
    def halt():
        stop.set()
        cancel.config(state='disabled')
        status.config(text='Завершаю текущую группу и удаляю временные файлы…')
    def close():
        if state['active']:state['closing']=True;halt()
        else:root.destroy()
    def poll():
        while not events.empty():
            kind,*data=events.get_nowait()
            if kind=='images':state['images']=data[0]
            if kind=='progress' and not stop.is_set():
                bar['value']=data[0]
                status.config(text=data[1])
            if kind=='sample':
                k,sec=data
                state['times'][k].append(sec)
                results[k].config(text='   ·   '.join('%.2f с'%s for s in state['times'][k]))
                bar['value']=sum(map(len,state['times'].values()))
            if kind in ('error','complete'):
                if state['closing']:root.destroy();return
                if kind=='error':
                    status.config(text=data[0],fg='#9f392b')
                    summary.config(text='Результат не засчитан.')
                    detail.config(text='Старый редактор и кэш не изменены.')
                else:
                    path,report=data
                    state['result']=path
                    r=report['result']
                    status.config(text='Готово   •   Все 33 листа совпали до байта',fg=accent)
                    summary.config(text=f"Медиана    {r['baseline_s']:.2f} с → {r['candidate_s']:.2f} с     •     Время {r['change_percent']:+.1f}%     •     Побед {r['wins']} из 4",fg=ink)
                    detail.config(text='Пришлите в чат только этот отчёт\n'+path.name)
                controls(False)
        root.after(120,poll)
    foot=tk.Frame(root,bg='#eff3f8',padx=16,pady=10)
    foot.pack(fill='x')
    start=button(foot,'Начать тест',begin,True)
    cancel=button(foot,'Стоп',halt)
    inspect=button(foot,'Кадры',viewer)
    folder=button(foot,'Открыть папку',open_folder)
    for b in (start,cancel,inspect,folder):b.pack(side='left',padx=(0,6))
    controls(False)
    root.protocol('WM_DELETE_WINDOW',close)
    root.after(100,poll)
    root.mainloop()
if __name__=='__main__':
    try:
        if os.name=='nt':
            # Keep a single local pilot active. The source archive is never locked for writing.
            import ctypes
            make=ctypes.windll.kernel32.CreateMutexW
            make.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_wchar_p]
            make.restype=ctypes.c_void_p
            held=make(None,0,'Local\\EnotL1Preview0516')
            code=ctypes.windll.kernel32.GetLastError()
            if not held or code==183:
                ctypes.windll.user32.MessageBoxW(None,'Проверьте, не открыт ли уже тест Л1. Второй запуск отменён.','Енот',64)
                raise SystemExit(0)
        gui()
    except Exception as error:
        print('Ошибка запуска. Нужен Python с tkinter.',type(error).__name__)
        raise SystemExit(1)
