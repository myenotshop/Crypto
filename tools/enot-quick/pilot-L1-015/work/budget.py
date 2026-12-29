"""None runs the selected work to completion. An explicit cap is always binding."""
from contextvars import ContextVar
from threading import Condition
import time
from media import IntakeError

current=ContextVar('live_allowance',default=None)
MAX=1_000_000

class Allowance:
    def __init__(self,cap,live=False):
        self.cap=cap
        self.used=0
        self.live=live
        self.cv=Condition()
        self.waiting={}
        self.stopped=False
        self.closed=False
        self.retries=0
        self.pause_start=None
        self.pause_total=0.
        self.pause_count=0
        self.parked=0
        self.processes=0
        self.sealed=False

    def pause_state(self):
        with self.cv:
            span=0. if self.pause_start is None else time.monotonic()-self.pause_start
            return (self.pause_start is not None,span,self.pause_total+span,self.pause_count,
                    self.parked,self.processes,self.sealed or self.stopped or self.closed)

    def _resume(self):
        if self.pause_start is not None:
            self.pause_total+=time.monotonic()-self.pause_start
            self.pause_start=None
        self.cv.notify_all()

    def toggle_pause(self):
        with self.cv:
            if self.stopped or self.closed or self.sealed:return None
            if self.pause_start is not None:
                self._resume()
                return False
            self.pause_start=time.monotonic()
            self.pause_count+=1
            self.cv.notify_all()
            return True

    def finish_pause(self):
        with self.cv:
            self.sealed=True
            self._resume()

    def checkpoint(self,cancel=None,final=False):
        # Only a worker may wait here. Condition.wait releases all recursion
        # levels, including when called at the final process admission point.
        with self.cv:
            def cancelled():
                return self.stopped or self.closed or (cancel is not None and cancel.is_set())
            if self.pause_start is not None:
                self.parked+=1
                try:
                    while self.pause_start is not None and not cancelled():self.cv.wait()
                finally:self.parked-=1
            if cancelled():raise IntakeError('Остановка. Готовые ответы сохранены.')
            if final:self.sealed=True


    def snapshot(self):
        with self.cv:
            return self.used,self.cap,tuple(sorted(self.waiting)),self.stopped,self.closed,self.retries

    def raise_to(self,new):
        with self.cv:
            if self.cap is None or self.closed or self.stopped or type(new)!=int or not self.cap<new<=MAX:return False
            self.cap=new
            self.cv.notify_all()
            return True

    def stop(self,closed=False):
        with self.cv:
            self._resume()
            if closed:self.closed=True
            else:self.stopped=True
            self.cv.notify_all()

    def wake(self):
        with self.cv:self.cv.notify_all()

    def take(self,name='',retry=False,cancel=None):
        with self.cv:
            joined=False
            try:
                while self.cap is not None and self.used>=self.cap and not self.stopped and not self.closed:
                    if not self.live:raise IntakeError('Достигнут предел запусков ИИ. Готовые этапы сохранены.')
                    if cancel and cancel.is_set():raise IntakeError('Остановлено.')
                    if not joined:
                        self.waiting[name]=self.waiting.get(name,0)+1
                        joined=True
                    self.cv.wait()
                if self.stopped or self.closed or (cancel and cancel.is_set()):
                    raise IntakeError('Новые запросы отменены. Готовые этапы сохранены.')
                self.checkpoint(cancel)
                self.used+=1
                self.retries+=int(retry)
                return self.used,self.cap
            finally:
                if joined:
                    self.waiting[name]-=1
                    if not self.waiting[name]:del self.waiting[name]

def rolls(n,width):
    count=0
    while n>1:
        full,rem=divmod(n,width)
        count+=full+int(rem>1)
        n=full+int(rem>0)
    return count

class Cost:
    def __init__(self):
        self.read=self.zoom=self.possible=self.summary=self.hits=0
        self.to_merge=0
    def miss(self,stage):
        if stage=='zoom':self.zoom+=1
        elif stage=='merge':self.summary+=1
        else:
            self.read+=1
            self.possible+=int(stage=='board')

def estimate(sides,ready,n,used,retries):
    counts=list(sides.values())
    read=sum(x.read for x in counts)
    zoom=sum(x.zoom for x in counts)
    optional=sum(x.possible for x in counts)
    probes=sum(int(side not in ready and bool(x.read+x.zoom+x.summary)) for side,x in sides.items())
    lo=sum(x.summary+rolls(x.to_merge,10) for x in counts)
    hi=sum(x.summary+rolls(x.to_merge,4) for x in counts)
    minimum=read+zoom+probes+lo
    upper=read+zoom+probes+hi+optional
    hits=sum(x.hits for x in counts)
    return dict(parts=n,read=read,zoom=zoom,probes=probes,hits=hits,possible=optional,
                merge_low=lo,merge_high=hi,low=minimum,high=upper,start=used,retries=retries)

def summary(plan):
    if plan['high']==0:return 'Все нужные ответы уже сохранены · новых запусков не ожидается'
    span=str(plan['low']) if plan['low']==plan['high'] else f"{plan['low']}–{plan['high']}"
    return (f"Урок · прогноз {span} новых запусков ИИ на двоих · частей {plan['parts']} на каждого"
            f" · из кэша {plan['hits']}")

def details(plan):
    return (f"Чтение {plan['read']} · проверки {plan['probes']} · увеличение {plan['zoom']}–{plan['zoom']+plan['possible']}"
            f" · сводки ≈ {plan['merge_low']}–{plan['merge_high']}. Повторы считаются отдельно.")

def target_for(state,used,retries):
    plan=state.estimate
    if not plan:return 0
    current=max(used,plan['start']+plan['high']+max(0,retries-plan['retries']))
    rest=state.queue_costs[state.index:]
    if any(cost is None for cost in rest):return 0
    return current+sum(rest)


def controls(parent,root,gate,events):
    import tkinter as tk
    from tkinter import ttk,messagebox
    import time
    line=tk.StringVar()
    alert=tk.StringVar()
    entry=tk.StringVar(value='')
    ttk.Label(parent,textvariable=line,wraplength=515,foreground='#24486a',justify='left').pack(fill='x',pady=(4,1))
    row=ttk.Frame(parent)
    row.pack(fill='x',pady=3)
    automatic=gate.snapshot()[1] is None
    ttk.Label(row,text='Без лимита редактора' if automatic else 'Лимит очереди').pack(side='left')
    edit=ttk.Entry(row,width=8,textvariable=entry)
    if not automatic:edit.pack(side='left',padx=4)
    def apply(event=None):
        v=entry.get().strip()
        if not v.isascii() or not v.isdigit() or len(v)>7:
            messagebox.showerror('Лимит','Укажите новый общий предел целым числом до 1 000 000.',parent=root)
            return
        confirm(int(v))
    def confirm(target):
        used,cap,_,stop,closed,_=gate.snapshot()
        if automatic or closed or stop:return
        if not cap<target<=MAX:
            messagebox.showerror('Лимит',f'Новый предел должен быть больше {cap} и не выше 1 000 000.',parent=root)
            return
        if messagebox.askyesno('Увеличить лимит очереди?',
                f'Было {cap}, станет {target} на всю текущую очередь. Уже запущено {used}.\n'
                'Возможны расходы и расход квоты сервисов. Ожидающие запросы продолжатся сразу.',parent=root):
            if gate.raise_to(target):
                entry.set('')
                events.put((time.monotonic(),0,'log',(f'Лимит очереди повышен до {target}',)))
    def later():
        if messagebox.askyesno('Продолжить позже?',
              'Новые запросы запускаться не будут. Дождёмся уже начатых операций. Готовые части сохранятся.',parent=root):
            gate.stop()
    manual=ttk.Button(row,text='Увеличить',command=apply)
    if not automatic:manual.pack(side='left')
    edit.bind('<Return>',apply)
    goal=[None]
    suggest=ttk.Button(row,text='По расчёту',state='disabled',command=lambda:confirm(goal[0]))
    if not automatic:suggest.pack(side='left',padx=4)
    pause=ttk.Button(row,text='Завершить позже',command=later)
    pause.pack(side='right')
    def toggle():
        active=gate.toggle_pause()
        if active is None:return
        hold.configure(text='Продолжить' if active else 'Пауза')
        msg='Пауза запрошена. Начатые операции могут завершиться.' if active else 'Продолжаю с сохранённого места.'
        events.put((time.monotonic(),0,'log',(msg,)))
    hold=ttk.Button(row,text='Пауза',command=toggle)
    hold.pack(side='right',padx=6)
    ttk.Label(parent,textvariable=alert,wraplength=515,foreground='#8b4406',justify='left').pack(fill='x')
    def refresh(state):
        used,cap,waiting,stop,closed,retries=gate.snapshot()
        state.used,state.cap=used,cap
        finished=closed or stop or bool(state.result)
        paused,_,_,_,_,_,sealed=gate.pause_state()
        hold.configure(text='Продолжить' if paused else 'Пауза',
                       state='disabled' if finished or sealed else 'normal')
        if sealed:pause.configure(state='disabled')
        plan=state.estimate
        target=target_for(state,used,retries)
        if waiting and not finished:target=max(target,cap+max(1,len(waiting)))
        goal[0]=target
        show=(not automatic and not finished and cap<target<=MAX)
        suggest.configure(text=f'До {target}' if show else 'По расчёту',state='normal' if show else 'disabled')
        if finished:
            for w in (manual,pause,edit):w.configure(state='disabled')
        if plan:text=summary(plan)
        elif state.result:text=''
        else:text='Рассчитаю запуски после подготовки урока и проверки сохранённых ответов.'
        if state.result:note=''
        elif stop:note='Завершаю начатые операции. Новых запусков не будет.'
        elif automatic:note=details(plan) if plan else 'Прогноз справочный. Действуют квоты и тарифы сервисов.'
        elif waiting:note='Пауза · '+', '.join(waiting)+'. Увеличьте лимит или выберите «Завершить позже».'
        elif cap==used:note='Лимит выбран. Жду ответы. Следующий запрос встанет на паузу.'
        elif target>cap:note=f'Прогноз на очередь вырос до {target}. Работа идёт до общего предела {cap}.'
        elif state.queue_costs and plan:note='Переход между уроками автоматический. Действует один общий предел.'
        elif plan:note=details(plan)
        else:note='Предел можно увеличить в любой момент. Возможны расходы.'
        if line.get()!=text:line.set(text)
        if alert.get()!=note:alert.set(note)
        return waiting if not finished else ()
    return refresh
