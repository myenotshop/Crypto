def env():
    return {k:v for k,v in os.environ.items() if not k.upper().startswith((
        'GH_','GITHUB_','GIT_','OPENAI_','ANTHROPIC_','CLAUDE_','CODEX_','AZURE_OPENAI_','AWS_','GOOGLE_','MISTRAL_'))}
def invoke(side,exe,prompt,images,tmp):
    need(side=='I','Полный разбор Л1 отключён.')
    if side=='I':
        cmd=[exe]+(['--search'] if side=='I' else [])+['exec','--skip-git-repo-check','--ephemeral','--sandbox','read-only','--ignore-user-config','--color','never']
        for p in images:cmd+=['-i',p.name]
        cmd+=['-o','answer.txt','-']
        data=prompt.encode()
    p=subprocess.run(cmd,cwd=tmp,env=env(),input=data,capture_output=True,creationflags=HIDE,timeout=1200)
    if p.returncode:
        if any(x in (p.stdout+p.stderr).lower() for x in (b'rate_limit',b'usage limit',b'rate limit',b'quota',b'429 too many')):
            raise IntakeError('Лимит '+NAMES[side]+'. Автоповтор отключён.')
        raise IntakeError(NAMES[side]+' остановился. Проверьте вход и лимит клиента.')
    out=tmp/'answer.txt'
    need(regular(out),'Codex не вернул итог.')
    model=re.search(r'(?mi)^model:\s*([a-zA-Z0-9_.-]+)',p.stderr.decode('utf8','replace'))
    return out.read_text('utf-8-sig'),model[1] if model else 'Codex · версия не подтверждена'

def nonempty(obj,fields):
    need(isinstance(obj,dict) and all(isinstance(obj.get(k),str) and 0<len(obj[k].strip())<=15000 for k in fields),'Неполный ответ.')
    return {k:obj[k] for k in fields}
def validated(obj,task):
    result=nonempty(obj,['facts','rules','exceptions','gaps'])
    rows=obj.get('links')
    ids={x[0] for x in task['chosen']}
    need(isinstance(rows,list) and all(isinstance(r,list) and len(r)==2 and type(r[0])==int
         and (r[1] is None or (type(r[1])==int and r[1] in ids)) for r in rows)
         and [r[0] for r in rows]==task['core'],'Нарушены границы реплик или ссылка на кадр.')
    return dict(result,links=rows)
class Review(Exception):pass
def unique(keys):
    out={}
    for k,v in keys:
        if k in out:raise Review('повтор ключа JSON')
        out[k]=v
    return out
def decode_answer(raw):
    if not isinstance(raw,str):raise Review('нужна строка JSON')
    raw=raw.strip().lstrip('\ufeff').strip()
    s=re.sub(r'^\x60{3}(?:json)?\s*|\s*\x60{3}$','',raw,flags=re.I)
    try:return json.loads(s,object_pairs_hook=unique)
    except ValueError:pass
    # A single complete object surrounded by prose. Never pick a nested object from a broken list.
    if any(x in s[:s.find('{')] for x in '[]') or '{' not in s:raise Review('ответ без объекта JSON')
    try:
        obj,end=json.JSONDecoder(object_pairs_hook=unique).raw_decode(s,s.index('{'))
        if any(c in s[end:] for c in '{}[]'):raise Review('несколько объектов или повреждённый ответ')
        return obj
    except ValueError:raise Review('JSON не читается или ответ оборван') from None

def number(x):
    if type(x)==int:return x
    if isinstance(x,str) and re.fullmatch('[0-9]{1,9}',x.strip()):return int(x.strip())
    raise Review('некорректный номер реплики или кадра')

def normalize(obj,side):
    if not isinstance(obj,dict):raise Review('не объект JSON')
    if side=='C':return obj
    out=dict(obj)
    for field in ['facts','rules','exceptions','gaps']:
        v=obj.get(field)
        if isinstance(v,list) and v and all(isinstance(x,str) and x.strip() for x in v):
            out[field]='\n'.join(v)
        if not isinstance(out.get(field),str) or not out[field].strip():raise Review('не заполнено поле '+field)
    rows=obj.get('links')
    if isinstance(rows,dict):rows=list(rows.items())
    if not isinstance(rows,list):raise Review('нет списка links')
    fixed=[]
    for row in rows:
        if isinstance(row,dict):
            if set(row)=={'cue','frame'}:row=(row['cue'],row['frame'])
            elif set(row)=={'line','frame'}:row=(row['line'],row['frame'])
        if not isinstance(row,(tuple,list)) or len(row)!=2:raise Review('неверная форма пары в links')
        k,v=row
        fixed.append([number(k),None if v is None else number(v)])
    if len({k for k,v in fixed})!=len(fixed):raise Review('повтор одной реплики')
    out['links']=sorted(fixed)
    return out

def inspect_value(value,task):
    core=task['core']
    ids={x[0] for x in task['chosen']}
    actual=[x[0] for x in value['links']]
    if actual!=core:
        miss=set(core)-set(actual)
        if miss:raise Review('нет реплики №'+str(min(miss)))
        raise Review('лишняя реплика за границами эпизода')
    bad=[k for k,v in value['links'] if v is not None and v not in ids]
    if bad:raise Review('кадр вне подборки у №'+str(bad[0]))
    return validated(value,task)

