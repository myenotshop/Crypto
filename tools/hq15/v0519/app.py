# The optional report only contains derived notes on a separate, private branch.
BRANCH='hq15/l1-study-0518'
def github(public):
    exe=binary('gh')
    def api(method,path,obj=None,missing=False):
        cmd=[exe,'api','--hostname','github.com','--method',method,'repos/myenotshop/Crypto'+path]
        if obj is not None:cmd+=['--input','-']
        with tempfile.TemporaryDirectory() as d:
            p=subprocess.run(cmd,input=encoded(obj) if obj else b'',cwd=d,timeout=60,env=dict(env(),GH_PROMPT_DISABLED='1',
                             GH_NO_UPDATE_NOTIFIER='1'),creationflags=HIDE,capture_output=True)
        if missing and p.returncode and b'HTTP 404' in p.stderr:return None
        need(not p.returncode,'Нет подтверждения от GitHub CLI.')
        return json.loads(p.stdout)
    repo=api('GET','')
    need(repo['private'] is True and repo['full_name']=='myenotshop/Crypto' and int(repo['id'])==1448269839 and repo['permissions']['push'],'Нужен закрытый Crypto.')
    ref=api('GET','/git/ref/heads/'+BRANCH,missing=True)
    if ref is None:
        h=api('GET','/git/ref/heads/hq14/l1-speed-30')['object']['sha']
        api('POST','/git/refs',dict(ref='refs/heads/'+BRANCH,sha=h))
    path='/contents/reports/l1-study-0518/summary.json'
    get=path+'?ref=hq15%2Fl1-study-0518'
    old=api('GET',get,missing=True)
    data=encoded(public)
    need(len(data)<980000,'Слишком большой отчёт.')
    body=dict(branch=BRANCH,message='Л1 · сверено эпизодов '+str(len(public['episodes'])),content=base64.b64encode(data).decode())
    if old:
        prior=json.loads(base64.b64decode(old['content']))
        if prior==public:return
        current={x['id']:x for x in public['episodes']}
        need(prior['plan']==public['plan'] and prior['source']==public['source']
             and len(current)==len(public['episodes']) and len({x['id'] for x in prior['episodes']})==len(prior['episodes'])
             and all(current.get(x['id'])==x for x in prior['episodes']),'На сервере другая версия.')
        body['sha']=old['sha']
    api('PUT',path,body)
    need(base64.b64decode(api('GET',get)['content'])==data,'Проверка отправки не прошла.')
def describe(e):
    if isinstance(e,(IntakeError,InterruptedError)):return str(e)
    if isinstance(e,subprocess.TimeoutExpired):return 'Клиент не ответил вовремя. Проверьте состояние запроса.'
    if isinstance(e,zipfile.BadZipFile):return 'Повреждён ZIP. Выберите папку с оригиналами.'
    if isinstance(e,OSError):return 'Ошибка доступа к файлу. Проверьте путь и место. Код '+str(e.errno)
    return 'Проверка остановлена · '+type(e).__name__
def runlesson(folder,home,work,stop,notify,progress,publish):
    plan=unpack_plan()
    base=home/'EnotL1-015'/'EnotQuick'
    with exclusive(base):
        local(work).mkdir(parents=True,exist_ok=True)
        save(work/'folder.json',str(folder))
        if (work/'finished.json').exists():
            final=read(work/'summary.json')
            need(read(work/'finished.json')==[PLAN_SHA,sha(encoded(final))] and len(final['episodes'])==137,'Проверьте сохранённую сводку.')
            publish(final)
            return
        notify('Проверяю вход Codex и Claude через подписки')
        clients={s:check(s) for s in ('A','B')}
        ff=binary('ffmpeg')
        found=prepare(folder,base,work,plan,ff,stop,notify)
        rows=study(plan,found,ff,work,clients,stop,notify,progress,publish)
        if sorted(r['id'] for r in rows)!=list(range(1,138)):return
        save(work/'finished.json',[PLAN_SHA,sha(encoded(read(work/'summary.json')))])
