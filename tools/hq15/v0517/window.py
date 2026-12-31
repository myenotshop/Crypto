
def gui():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    root=tk.Tk()
    root.title('Енот   /   Л1    •    Pilot 0.5.17')
    ink,teal,paper,soft,grey,red='#132b41','#006e63','#ffffff','#eff3f8','#4d6475','#a23220'
    root.configure(bg=soft)
    base=Path(__file__).resolve().parent
    stop=threading.Event()
    events=queue.Queue()
    files={}
    output=None
    closing=busy=False
    def frame(parent,bg=paper,**opts):
        row=tk.Frame(parent,bg=bg,**opts)
        row.pack(fill='x')
        return row
    def label(parent,text='',size=10,colour=ink,bold=False,**opts):
        return tk.Label(parent,text=text,font=('Segoe UI',size,'bold' if bold else 'normal'),
                        bg=parent.cget('bg'),fg=colour,anchor='w',justify='left',**opts)
    def btn(parent,title,action,primary=False):
        b=tk.Button(parent,text=title,command=action,bg=teal if primary else '#e5edf4',
                    fg=paper if primary else ink,activebackground='#a5ddd4',relief='flat',
                    font=('Segoe UI',10,'bold'),padx=10,pady=5,cursor='hand2')
        b.pack(side='left',padx=(0,5))
        return b
    header=frame(root,ink,padx=16,pady=10)
    label(header,'ЕНОТ    /    Л1    •    Распаковка по порядку',14,paper,True).pack(side='left')
    label(header,'0.5.17',10,'#8de1d0',True).pack(side='right')
    body=tk.Frame(root,bg=paper,padx=14,pady=10)
    body.pack(padx=12,pady=10,fill='both',expand=True)
    tools=frame(body)
    label(body,'Выберите несколько ZIP с Ctrl или Shift. Остальные части в папке найдутся сами.',10,grey).pack(fill='x',pady=5)
    counts=label(body,'',11,teal,True)
    counts.pack(fill='x',pady=(0,3))
    slots=[]
    for i,name in enumerate(NAMES):
        row=frame(body,soft if i%2==0 else paper,padx=8)
        label(row,name,10,ink,True,width=19).pack(side='left')
        label(row,'Звук и кадры' if not i else f'Видео   ·   {i} из 8',10,grey,width=19).pack(side='left')
        s=label(row,'',10,grey)
        s.pack(side='left')
        slots.append(s)
    destrow=frame(body,pady=6)
    destlabel=label(destrow,'',9,grey,wraplength=460)
    bar=ttk.Progressbar(body,length=590,maximum=1)
    bar.pack(fill='x')
    status=label(body,'Выберите архивы или папку. Для распаковки видео архив 00 не нужен.',10,ink,True,wraplength=585)
    status.pack(fill='x',pady=(6,0))
    foot=frame(root,soft,padx=12,pady=1)
    label(root,'Только на этом компьютере. Архивы остаются на месте. Отправки в чат нет.',9,grey).pack(fill='x',padx=14,pady=6)
    def controls(lock):
        nonlocal busy
        busy=lock
        for b in edits:
            b.config(state='disabled' if busy else 'normal')
        start.config(state='normal' if files and not busy else 'disabled')
        cancel.config(state='normal' if busy else 'disabled')
        preview_button.config(state='normal' if 0 in files and not busy else 'disabled')
        reveal.config(state='normal' if output and output.is_dir() else 'disabled')
    def show():
        counts.config(text=f'В очереди   {len(files)}      •      Видео   {len(files)-int(0 in files)} из 8')
        for i,s in enumerate(slots):
            s.config(text='В очереди' if i in files else ('Необязательно' if not i else 'Нет в очереди'),
                     fg=teal if i in files else grey)
        destlabel.config(text='Куда   '+str(output) if output else 'Рядом с ZIP в папку L1-Unpacked')
        bar.configure(value=0,maximum=max(1,len(files)))
        controls(False)
    def add(paths=(),folder=None):
        nonlocal files,output
        if not paths and not folder:
            return
        try:
            updated=collect(files,paths,folder)
            if folder and not any(p.parent==Path(folder) for p in updated.values()):
                raise ValueError('В папке нет ZIP Л1. Выберите папку с исходными архивами.')
            files=updated
            if not output:
                output=next(iter(files.values())).parent/'L1-Unpacked'
            show()
            status.config(text='Нажмите «Распаковать по очереди». Готовые копии будут проверены и сохранены.',fg=ink)
        except Exception as e:
            status.config(text=str(e),fg=red)
    def choose():
        add(paths=filedialog.askopenfilenames(parent=root,title='Архивы Л1 — можно выбрать несколько',
                                              filetypes=[('Архивы ZIP','*.zip')]))
    def directory():
        add(folder=filedialog.askdirectory(parent=root,mustexist=True,title='Папка с архивами Л1'))
    def destination():
        nonlocal output
        d=filedialog.askdirectory(parent=root,mustexist=True,title='Где создать папку L1-Unpacked')
        if d:
            output=Path(d)/'L1-Unpacked'
            show()
            status.config(text='Папка результата изменена.',fg=ink)
    def clear():
        nonlocal output
        files.clear()
        output=None
        show()
        status.config(text='Очередь очищена. Файлы на диске сохранены.',fg=ink)
    def open_output():
        try:
            os.startfile(str(output))
        except (OSError,AttributeError):
            messagebox.showinfo('Папка результата',str(output),parent=root)
    def run():
        if busy or not files:
            return
        stop.clear()
        show()
        controls(True)
        def worker():
            try:
                result=process(files.copy(),output,stop,lambda *args:events.put(args))
                events.put(('finish',result,teal))
            except Exception as e:
                events.put(('finish',str(e),red))
        threading.Thread(target=worker,daemon=False).start()
    def halt():
        stop.set()
        cancel.config(state='disabled')
        status.config(text='Останавливаю распаковку…')
    def close():
        nonlocal closing
        if busy:
            closing=True
            halt()
        else:
            root.destroy()
    def poll():
        while not events.empty():
            action,i,v=events.get_nowait()
            if action=='finish':
                if closing:
                    root.destroy()
                    return
                for s in slots:
                    if s.cget('text')=='Обработка…':
                        s.config(text='Остановлено' if stop.is_set() else 'Ошибка',fg=red)
                controls(False)
                status.config(text=i,fg=v)
                continue
            bar['value']=v
            if action=='step':
                slots[i].config(text='Обработка…',fg=ink)
                status.config(text=f'{v+1} из {len(files)}   •   {NAMES[i]}',fg=ink)
            if action in ('done','reused'):
                slots[i].config(text='Распакован' if action=='done' else 'Уже готов, проверен',fg=teal)
        root.after(75,poll)
    def test():
        root.withdraw()
        try:
            preview(root,files[0])
        finally:
            root.deiconify()
    edits=[btn(tools,'Добавить ZIP',choose,True),btn(tools,'Выбрать папку',directory),
           btn(tools,'Очистить очередь',clear),btn(destrow,'Куда распаковать',destination)]
    destlabel.pack(side='left',padx=5)
    start=btn(foot,'Распаковать по очереди',run,True)
    cancel=btn(foot,'Стоп',halt)
    reveal=btn(foot,'Открыть папку',open_output)
    preview_button=btn(foot,'Тест кадров 00',test)
    show()
    root.protocol('WM_DELETE_WINDOW',close)
    root.after(75,poll)
    root.mainloop()
