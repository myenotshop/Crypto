"""Typed worker events. Tk widgets live exclusively on the main thread."""
import budget
from contextvars import ContextVar, copy_context
from queue import SimpleQueue, Empty
from threading import Thread
import math, os, time

_sink=ContextVar('events',default=None)
_index=ContextVar('lesson',default=0)

def emit(kind,*data):
    journal=audit.get()
    if journal is not None:journal.record(kind,data)
    target=_sink.get()
    if target is not None:target.put((time.monotonic(),_index.get(),kind,data))

def checkpoint(final=False):
    gate=budget.current.get()
    if gate is not None:gate.checkpoint(final=final)

def stage(label,done=0,total=0,detail=''):
    # Do not suspend the watchdog while an already started PNG export runs.
    if label!='Сохранение иллюстраций' or not total:
        checkpoint()
    emit('stage',label,done,total,detail)

def same_job(pool,fn,*args):
    return pool.submit(copy_context().run,fn,*args)

def submit(pool,fn,index,*args):
    ctx=copy_context()
    ctx.run(_index.set,index)
    return pool.submit(ctx.run,fn,*args)

def focus(index):
    _index.set(index)
    emit('focus')

def clock(seconds):
    minutes,sec=divmod(max(0,int(seconds)),60)
    h,m=divmod(minutes,60)
    return (f'{h}:' if h else '')+f'{m:02}:{sec:02}'

class Meter:
    def __init__(self):
        self.label='Подготовка'
        self.start=None
        self.detail=''
        self.done=self.total=self.origin=0
        self.last=0
    def update(self,now,label,done=0,total=0,detail=''):
        if label!=self.label or self.start is None or total!=self.total or done<self.done:
            self.start=now
            self.origin=done
        self.label,self.done,self.total,self.detail=label,done,total,detail
        self.last=now
    def percent(self):
        return min(100,int(100*self.done/self.total)) if self.total else 0
    def estimate(self,now):
        # Only count work measured since the first sample. Never extrapolate a cache hit.
        span=self.last-self.start if self.start is not None else 0
        if not self.origin<self.done<self.total or span<2:return None
        seconds=(self.total-self.done)*span/(self.done-self.origin)-(now-self.last)
        return seconds if seconds>0 else None
    def text(self,now):
        suffix=f' · {self.percent()}%' if self.total else ''
        eta=self.estimate(now)
        if self.total and not eta and self.done<self.total:suffix+=' · оцениваю время'
        if eta:suffix+=' · до конца этапа ≈ '+clock(math.ceil(eta))
        return self.label+suffix

class State:
    def __init__(self,paths,dual,cap):
        self.names=[p.name for p in paths]
        self.dual,self.cap=dual,cap
        self.started=time.monotonic()
        self.index=self.finished=self.used=0
        self.meters={}
        self.sides={}
        self.estimate=None
        self.paused=set()
        self.manual=False
        self.queue_costs=()
        self.report=None
        self.result=None
        self.ok=False
        self.stopped=None
        self.delivered=0
        self.success=0
    def accept(self,event):
        now,i,kind,args=event
        meter=self.meters.setdefault(i,Meter())
        if kind=='focus':
            self.index=i
            self.sides.clear()
            self.paused.clear()
            self.estimate=None
            self.finished=i-1
            self.meters={k:v for k,v in self.meters.items() if k>=i}
            return f'Урок {i} · {self.names[i-1]}'
        if kind=='stage':
            label,done,total,detail=args
            changed=meter.start is None or label!=meter.label
            meter.update(now,*args)
            if changed:return (f'№{i} · ' if i else '')+label
        elif kind=='estimate':
            self.estimate=args[0]
            return budget.summary(self.estimate)
        elif kind=='log':return args[0]
        elif kind=='report':self.report=args[0]
        elif kind=='used':self.used=max(self.used,args[0])
        elif kind=='side' and i==self.index:
            name,label,done,total,final=args
            track=self.sides.setdefault(name,Meter())
            if label=='Из кэша' or name in self.paused:
                track.start=None
            track.update(now,'Чтение',done,total,label)
            if final:
                track.final=True
                return name+' · '+label
        elif kind=='row':
            ok,note=args
            if i:self.finished=i
            self.success+=int(ok and i>0)
            if self.dual:self.delivered+=int(ok)
            return (f'№{i} · ' if i else '')+note
        elif kind in ('end','fatal'):
            self.stopped=now
            if kind=='fatal':
                self.result='Обработка прервана'
                return args[0]
            self.report,good,all_rows,self.used=args
            self.finished=len(self.names)
            self.ok=good==all_rows
            verb='Подтверждено в Штабе' if self.dual else 'Собрано на компьютере'
            self.result=('Готово' if self.ok else 'Есть незавершённые задачи')
            return f'{verb} · {good} из {all_rows}' if all_rows else 'Нет сохранённых пакетов для отправки'
        elif kind=='halted':
            self.report,self.used=args
            self.stopped=now
            self.result='Прогресс сохранён'
            return 'Можно продолжить с главного экрана.'
    def waiting(self,names,now):
        # Restart the sample after a user pause instead of extrapolating idle time.
        for name in self.paused.symmetric_difference(names):
            t=self.sides.get(name)
            if t:
                t.start=t.last=now
                t.origin=t.done
        self.paused=set(names)
    def manual_state(self,paused,now):
        if self.manual and not paused:
            for meter in (*self.meters.values(),*self.sides.values()):
                meter.start=meter.last=now
                meter.origin=meter.done
        self.manual=paused

    def display(self,now):
        t=self.stopped if self.stopped is not None else now
        n=len(self.names)
        active=self.meters.get(self.index,Meter())
        ahead=self.meters.get(self.index+1) if self.index else self.meters.get(1)
        title=(f'Урок {self.index} из {n} · '+self.names[self.index-1]) if self.index else 'Проверка очереди'
        summary=(f'Готово уроков · {self.success}/{n}     Осталось · {n-self.success}' if n else 'Повторная отправка')
        summary+=f'     Прошло · {clock(t-self.started)}'
        if self.dual:
            summary+=f'     Запуски ИИ · {self.used}'+(f'/{self.cap}' if self.cap is not None else '')
            if self.queue_costs and self.cap is not None:summary+=f' · остаток на список {self.cap-self.used}'
        label=active.text(t)
        detail=active.detail
        percent=active.percent() if active.total else None
        side=[]
        for name in ('Codex','Claude Code'):
            s=self.sides.get(name)
            if s:
                info=f'{s.detail} · частей {s.done}/{s.total}'
                seconds=s.estimate(t) if not getattr(s,'final',False) and name not in self.paused else None
                if seconds:info+=' · на чтение ≈ '+clock(math.ceil(seconds))
                side.append((name+'   '+info,s.percent()))
            else:side.append((name+'   '+('—' if not self.dual or self.result else 'ожидание'),0))
        if not detail and not active.total:
            detail='Время этапа пока неизвестно · прошло '+clock(t-(active.start or self.started))
        if active.label=='Разбор урока' and self.sides:
            percent=sum(x[1] for x in side)//2
            left=sum(s.total-s.done for s in self.sides.values())
            detail=(f'Осталось частей у двух участников · {left}. ' if len(self.sides)==2 else '')+'Сводка и отправка идут отдельно.'
        parallel=''
        if ahead and self.index<n:
            parallel=f'Следующий урок · №{self.index+1} · '+ahead.text(t)
        if self.result:
            label=self.result
            parallel=''
            if self.ok:percent=100
            elif percent is None:percent=0
            detail=(f'Принято Штабом · {self.delivered} (включая повторы)' if self.dual else f'Собрано · {self.success} из {n}')
            if not self.ok:
                detail+=' · '+('Продолжение на главном экране' if self.result=='Прогресс сохранён' else 'Подробности в журнале ниже')
        return title,summary,label,detail,percent,parallel,side

def run_job(events,execute,home,choice,gate=None):
    owner=budget.current.set(gate)
    token=_sink.set(events)
    idx=_index.set(0)
    try:
        page,rows,limit=execute(home,*choice)
        key='url' if choice[3] else 'folder'
        good=sum(key in r for r in rows)
        if gate and gate.snapshot()[3] and good!=len(rows):emit('halted',page,limit.used)
        else:emit('end',page,good,len(rows),limit.used)
    except Exception as exc:
        from media import IntakeError
        emit('fatal',str(exc) if isinstance(exc,(IntakeError,OSError)) else 'Ошибка обработки · '+type(exc).__name__+'. Проверьте файлы и подключения.')
    finally:
        if gate:gate.stop(closed=True)
        budget.current.reset(owner)
        _index.reset(idx)
        _sink.reset(token)

def show(root,frame,home,execute,choice,on_back,costs=()):
    import tkinter as tk
    from tkinter import ttk,messagebox
    state=State(*choice[:3])
    state.queue_costs=costs
    events=SimpleQueue()
    def label(font=None,color='#203349',wrap=520):
        v=tk.StringVar()
        kw={'font':font} if font else {}
        ttk.Label(frame,textvariable=v,foreground=color,wraplength=wrap,justify='left',**kw).pack(fill='x',pady=3)
        return v
    title=label(('Segoe UI',13,'bold'))
    summary=label()
    status=label(('Segoe UI',11,'bold'),'#086c63')
    def bar(h):
        w=ttk.Progressbar(frame,maximum=100,length=400)
        w.pack(fill='x',pady=(0,h))
        return w
    main=bar(4)
    detail=label()
    gate=budget.Allowance(state.cap,live=True) if state.dual and choice[0] else None
    controls=budget.controls(frame,root,gate,events) if gate else None
    sides=[(label(),bar(3)) for _ in range(2)] if state.dual else []
    next_lesson=label(color='#325c82')
    ttk.Separator(frame).pack(fill='x',pady=5)
    buttons=ttk.Frame(frame)
    buttons.pack(fill='x',pady=4)
    def open_report():
        try:os.startfile(str(state.report))
        except OSError:messagebox.showerror('Отчёт','Не удалось открыть '+str(state.report),parent=root)
    report=ttk.Button(buttons,text='Открыть отчёт',command=open_report,state='disabled')
    report.pack(side='left')
    back=ttk.Button(buttons,text='К списку',command=on_back,state='disabled')
    back.pack(side='right')
    minimize=ttk.Button(buttons,text='Свернуть',command=root.iconify)
    minimize.pack(side='right',padx=8)
    ttk.Label(frame,text='Журнал обработки',font=('Segoe UI',10,'bold')).pack(anchor='w',pady=(10,4))
    box=ttk.Frame(frame)
    box.pack(fill='both',expand=True)
    log=tk.Text(box,height=8,width=54,wrap='word',state='disabled',font=('Segoe UI',10),padx=8,pady=5,
                background='#ffffff',foreground='#18334a',relief='flat',borderwidth=0)
    scroll=ttk.Scrollbar(box,command=log.yview)
    scroll.pack(side='right',fill='y')
    log.configure(yscrollcommand=scroll.set)
    log.pack(side='left',fill='both',expand=True)
    def close():
        if state.result:root.destroy()
        elif messagebox.askyesno('Обработка продолжается','Свернуть редактор и продолжить обработку?\n«Нет» оставит окно открытым.',parent=root):
            root.iconify()
    root.protocol('WM_DELETE_WINDOW',close)
    previous={}
    def poll():
        lines=[]
        for _ in range(400):
            try:event=events.get_nowait()
            except Empty:break
            line=state.accept(event)
            if line:lines.append(clock(event[0]-state.started)+'   '+line[:600]+'\n')
        if lines:
            tail=log.yview()[1]>=.98 or not log.get('1.0','end-1c')
            log.configure(state='normal')
            log.insert('end',''.join(lines))
            if int(log.index('end-1c').split('.')[0])>320:log.delete('1.0','61.0')
            log.configure(state='disabled')
            if tail:log.see('end')
        now=time.monotonic()
        waiting=controls(state) if controls else ()
        paused,span,total_pause,count,parked,running,sealed=gate.pause_state() if gate else (False,0,0,0,0,0,True)
        paused=paused and not state.result
        state.manual_state(paused,now)
        state.waiting(waiting,now)
        name,stats,text,more,pct,parallel,tracks=state.display(now)
        if waiting:
            text='Лимит достигнут · ожидаю решения'
            for i,side in enumerate(('Codex','Claude Code')):
                if side in waiting:
                    tracks[i]=(side+' · пауза по лимиту',tracks[i][1])
        if paused:
            text=('Пауза' if parked and not running else 'Пауза запрошена')+' · '+clock(span)
            more=('Жду завершения запросов · '+str(running) if running else
                  'Новые запросы приостановлены. Начатые операции могут завершиться.')
            tracks=[(caption.split(' · на чтение')[0],q) for caption,q in tracks]
            if pct is None:pct=0
        if count:parallel='Ручные паузы · '+str(count)+' · всего '+clock(total_pause)
        for var,value in ((title,name),(summary,stats),(status,text),(detail,more),(next_lesson,parallel)):
            if var.get()!=value:var.set(value)
        for (var,w),(caption,q) in zip(sides,tracks):
            if var.get()!=caption:var.set(caption)
            w.configure(value=q)
        if previous.get('indef')!=(pct is None):
            main.stop()
            main.configure(mode='indeterminate' if pct is None else 'determinate')
            if pct is None:main.start(18)
            previous['indef']=pct is None
        if pct is not None:main.configure(value=pct)
        if state.report:report.configure(state='normal')
        tag=state.result or (f'Урок {state.index}/{len(state.names)}' if state.index else 'Очередь')
        if paused:tag=text
        elif waiting:tag='Пауза · лимит ИИ'
        elif not state.result and pct is not None:tag+=f' · {pct}%'
        root.title('Енот · Видео 0.5.15 L1 R3 · '+tag)
        if state.result:
            back.configure(state='normal')
            minimize.configure(text='Закрыть',command=root.destroy)
        else:root.after(200,poll)
    Thread(target=run_job,args=(events,execute,home,choice,gate),name='EnotQueue',daemon=False).start()
    poll()

# One independent timeline for this Windows run. Persist only fixed labels and counts.
audit=ContextVar('L1',default=None)
class Run:
    def __init__(self,path):
        from threading import Lock
        self.lock=Lock()
        self.path=path
        self.t=time.monotonic()
        self.last=None
        self.raw=dict(version='0.5.15-L1-r3',status='running',stages=[],cached=False,
                      started_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),calls=0)
        self.flush()
    def flush(self):
        from engine import dump
        gate=budget.current.get()
        if gate is not None:
            paused,_,duration,count,*_=gate.pause_state()
            self.raw.update(defer_requested=gate.snapshot()[3],manual_pause_s=round(duration,3),manual_pauses=count,manual_pause_active=paused)
        self.raw['seconds']=round(time.monotonic()-self.t,3)
        dump(self.path,self.raw)
    def record(self,kind,args):
        if kind not in ('stage','log','estimate','used','side'):return
        with self.lock:
            if kind=='stage':
                if self.last==args[0]:return
                self.last=args[0]
                self.raw['stages'].append([args[0],round(time.monotonic()-self.t,3)])
            elif kind=='used':
                self.raw['calls']=max(self.raw['calls'],args[0])
            elif kind=='side':
                name,action,n,total,done=args
                if not done and action not in ('Из кэша','Прочитано'):return
                self.raw[name]=[n,total,round(time.monotonic()-self.t,3)]
                if action=='Из кэша':self.raw['cached']=True
            elif kind=='estimate':
                self.raw['cache_hits']=args[0]['hits']
                if args[0]['hits']:self.raw['cached']=True
            elif args[0].startswith(('Повторно использован','Восстанавливаю журнал')):
                self.raw['cached']=True
            else:return
            self.flush()
