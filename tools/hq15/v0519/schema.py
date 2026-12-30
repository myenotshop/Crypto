import functools
def response_format(side):
    text={'type':'string'}
    num={'type':'integer'}
    def obj(**p):
        return {'type':'object','properties':p,'required':list(p),'additionalProperties':False}
    def array(x):return {'type':'array','items':x}
    if side=='C':
        return obj(episodes=array(obj(id=num,status={'type':'string','enum':['open','candidate','context']},
                        skills=array(num),lesson=text,conflict=text,check=text)))
    return obj(links=array(obj(cue=num,frame={'anyOf':[num,{'type':'null'}]})),
               facts=text,rules=text,exceptions=text,gaps=text)

@functools.lru_cache(maxsize=6)
def has_schema(exe,provider):
    if provider=='B' and Path(exe).suffix.lower() in ('.cmd','.bat'):return False
    try:
        with tempfile.TemporaryDirectory() as cwd:
            args=[exe,'--help'] if provider=='B' else [exe,'exec','--help']
            p=subprocess.run(args,cwd=cwd,env=env(),stdin=subprocess.DEVNULL,timeout=15,
                             capture_output=True,creationflags=HIDE)
        return not p.returncode and (b'--json-schema' if provider=='B' else b'--output-schema') in p.stdout+p.stderr
    except (subprocess.SubprocessError,OSError):return False
def typed_prompt(prompt):
    return prompt.replace('дай одну пару [номер реплики, номер кадра из frames либо null, если привязка не доказана]',
        'дай объект с полями cue (номер реплики) и frame (номер кадра из frames либо null, если привязка не доказана)').replace(
        '"links":[[1,null]]','"links":[{"cue":1,"frame":null}]')
