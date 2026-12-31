# Fixed evidence windows. No cloud client, file picker, full-pass scheduler or training writes.
WINDOWS=(
 (36,738,737,742,'Вопрос о новом HH продолжается за границами одной реплики. Условия нового максимума здесь ещё не показаны.'),
 (38,758,758,762,'Вопрос о трёх телах. В начале примера видна схема HH и HL. Готовое подтверждение из вопроса не следует.'),
 (41,799,799,803,'В показанном примере после проторговки автор прибавляет третью подходящую свечу к двум. Максимальная длина паузы не установлена.'),
 (86,1494,1491,1496,'В показанном примере тело пересекает CONF и возвращается. Автор засчитывает третью свечу. Не обобщать на любое касание.'),
 (129,2166,2165,2168,'Фразы о закрытии над BOS и под ним расходятся. Общий критерий пока не установлен.'))
def diagnostic(work,t,cue):
    key='B%03d'%t['id']
    path=work/(key+'.reply')
    if not regular(path):return 'Нет локального ответа' if t['id']<42 else 'Сопоставление с прошлым примером'
    try:
        data=normalize(decode_answer(read(path)['answer']),'B')
        bad=[(n,v) for n,v in data['links'] if v is not None and v not in {item[0] for item in t['chosen']}]
        if bad:return 'Вне подборки · '+', '.join('№%d → кадр %d'%(n,v) for n,v in bad)
        inspect_value(data,t)
        return 'По форме допустимо · смысл требует сверки'
    except Exception:return 'Неверная структура ответа · сохранён без изменений'
class LocalReview:
    def __init__(self,home,folder,plan,work):
        self.base=home/'EnotL1-015'/'EnotQuick'
        self.dest=folder/'disputes.html'
        self.plan=plan;self.work=work
        self.stop=threading.Event()
        self.lock=threading.RLock()
        self.busy=False;self.done=0;self.token=uuid.uuid4().hex
        self.note='Полный разбор отключён · новых запросов нет'
        self.issues=[]
        for eid,n,lo,hi,tip in WINDOWS:
            t=next(z for z in self.plan['tasks'] if z['id']==eid)
            need(t['id']==eid and n in t['core'],'Проверьте план.')
            self.issues.append('B%03d · №%d · '%(eid,n)+diagnostic(self.work,t,n))
    def state(self):
        with self.lock:return dict(token=self.token,saved=True,report=regular(self.dest),busy=self.busy,done=self.done,total=len(WINDOWS),
                                   issues=list(self.issues),info=self.note)
    def action(self,cmd,obj):
        with self.lock:
            if cmd=='audit-open':
                need(regular(self.dest),'Нет готового отчёта.');os.startfile(str(self.dest))
            elif cmd=='audit-stop':
                need(obj.get('token')==self.token,'Проверка уже сменилась.')
                if self.busy:self.stop.set();self.note='Останавливаю проверку'
            else:
                need(cmd=='audit' and not self.busy,'Сверка уже идёт.')
                self.token=uuid.uuid4().hex;self.busy=True;self.stop.clear();self.done=0;self.note='Сверяю локальные источники'
                threading.Thread(target=self.run,daemon=True).start()
        return {}
    def run(self):
        try:
            doc=['<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width">',
                 '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; style-src \'unsafe-inline\'">',
                 '<title>Л1 · Спорные места</title><style>body{max-width:980px;margin:36px auto;padding:0 18px;color:#133d37;font:17px/1.5 Segoe UI,sans-serif}img{width:100%}article{padding:18px 0;border-top:1px solid #bad6ce}pre{white-space:pre-wrap}</style>',
                 '<h1>Л1 · Спорные места</h1><p>Проверены доступные ссылки, время и контрольные суммы. Правильность выводов по номеру кадра автоматически не определяется. Ответы сохранены без изменений. В память Енота ничего не перенесено.</p>']
            missing_count=0
            for ix,(eid,cue,lo,hi,tip) in enumerate(WINDOWS):
                guard(self.stop)
                t=next(z for z in self.plan['tasks'] if z['id']==eid)
                self.note='Эпизод %d · реплика №%d'%(eid,cue)
                reason=diagnostic(self.work,t,cue)
                self.issues[ix]='B%03d · №%d · '%(eid,cue)+reason
                doc.append('<article><h2>'+html.escape(self.issues[ix])+'</h2><p>'+html.escape(tip)+'</p>')
                srt=[r for r in t['before']+t['srt']+t['after'] if isinstance(r,str) and r.splitlines()[0].isdigit() and lo<=int(r.splitlines()[0])<=hi]
                doc.append('<pre>'+html.escape('\n\n'.join(srt))+'</pre>')
                # Show only images in the window. No guessing what index an out-of-range answer meant.
                def ms(ts):
                    h,m,s,d=map(int,re.split('[:,]',ts))
                    return ((h*60+m)*60+s)*1000+d
                stamps=[r.splitlines()[1].split(' --> ') for r in srt]
                refs=[r for r in t['chosen'] if any(ms(a)<=r[1]<ms(b) for a,b in stamps)]
                task=dict(t,chosen=refs,zoom=[],_cancel=self.stop)
                found,missing=cache(self.base,dict(self.plan,tasks=[task]),self.work/'images',self.stop,lambda _:None)
                task['chosen']=[row for row in refs if row[0] in found]
                if missing or not refs:
                    missing_count+=1
                    doc.append('<p>Не все опорные кадры доступны. Отсутствуют или не совпали · '+html.escape(str(sorted(missing)))+'</p>')
                if found:
                    with tempfile.TemporaryDirectory() as tmp:
                        ff=binary('ffmpeg')
                        sheets=cached_boards(ff,task,found,Path(tmp),self.dest.parent/'review-sheets',fast_boards)
                        for k,p in enumerate(sheets):
                            guard(self.stop)
                            legend=' · '.join('№%d (%0.3f с)'%(i,tm/1000) for i,tm,_ in task['chosen'][4*k:4*k+4])
                            doc.append('<img alt="Лист кадров" src="data:image/png;base64,'+base64.b64encode(p.read_bytes()).decode()+'"><p>'+legend+'</p>')
                for side in 'AB':
                    path=self.work/('%s%03d.reply'%(side,eid))
                    if not regular(path):continue
                    try:text=read(path)['answer']
                    except Exception:continue
                    doc.append('<details><summary>'+NAMES[side]+' · исходный ответ, без зачёта</summary><pre>'+html.escape(str(text))+'</pre></details>')
                doc.append('</article>')
                self.done=ix+1
            with self.lock:
                guard(self.stop)
                save(self.dest,(''.join(doc)+'</html>').encode())
                self.note='Отчёт готов · окна с неполным набором кадров · '+str(missing_count)
        except InterruptedError:self.note='Остановлено · исходные ответы и прежний отчёт сохранены'
        except Exception as e:self.note=describe(e)
        finally:
            with self.lock:self.busy=False
def fast_boards(ff,task,found,tmp):
    return split_boards(ff,task,found,tmp,boards,4 if (os.cpu_count() or 1)>=8 else 1)
