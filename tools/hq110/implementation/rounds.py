"""Project handoff check only. Run the previous trusted copy against the new directory."""
from pathlib import Path
import json,re,sys,runpy
HERE=Path(__file__).resolve().parent
def rows(p):
    return [json.loads(line) for line in p.read_text(encoding="utf8").splitlines() if line.strip()]
def check(old,now,topics,head=None):
    if not old or now[:len(old)]!=old: raise ValueError('Изменена история')
    previous=None
    required=set(topics)
    topics=set(old[0]['carry'])
    for r in now:
        if set(r)!=set('block stage sha owner reviewer carry fact objection next'.split()): raise ValueError('Поля')
        if not all(isinstance(r[k],str) and len(r[k].strip())>=15 for k in ('fact','objection','next')): raise ValueError('Нет обоснования')
        if not re.fullmatch('[0-9a-f]{40}',r['sha']) or r['sha']=='0'*40: raise ValueError('Версия')
        if {r['owner'],r['reviewer']}!={'Л','С'}: raise ValueError('Нужна вторая сторона')
        if not r['block'].strip() or type(r['carry']) is not list or not topics<=set(r['carry']) or len(set(r['carry']))!=len(r['carry']): raise ValueError('Потеря темы или повтор')
        new=previous is None or previous['block']!=r['block']
        if new:
            if r['stage']!='start' or (previous and previous['stage']!='before_acceptance'): raise ValueError('Пропуск встречи')
        elif r['stage']=='review':
            if previous['stage']!='result' or r['owner']!=previous['reviewer'] or r['sha']!=previous['sha']: raise ValueError('Нет встречной сверки этой версии')
        elif r['stage']=='before_acceptance':
            if previous['stage']!='review' or r['sha']!=previous['sha']: raise ValueError('Не было проверки этой версии')
        elif r['stage']!='result' or previous['stage'] not in ('start','review'): raise ValueError('Стадия')
        topics=set(r['carry'])
        previous=r
    if not required<=topics: raise ValueError('Не перенесены темы из прежнего протокола')
    if head and head!=previous['sha']: raise ValueError('Сверить изменившуюся версию')
    return previous
def protocol(folder):
    # The locked V1 self-test assumes one event per case. Preserve that original segment.
    return rows(folder/'minutes.jsonl')+rows(folder/'continuation.jsonl')
def unique(events):
    seen=set()
    for e in events:
        token=(e['case'],e['hash'])
        if token in seen:raise ValueError('Повтор свидетельства '+e['case'])
        seen.add(token)
def verify(path=HERE,head=None):
    before=protocol(HERE.parent/'audit')
    after=protocol(path.parent/'audit')
    if not before or after[:len(before)]!=before: raise ValueError('Потерян протокол')
    unique(after)
    audit=runpy.run_path(str(HERE.parent/'audit/minutes.py'))
    latest=audit['verify'](HERE.parent/'audit',path.parent/'audit',before,after)
    if len(sys.argv)>3 and __name__=='__main__':audit['current'](latest,sys.argv[3:])
    r=check(rows(HERE/'rounds.jsonl'),rows(path/'rounds.jsonl'),{v['case'] for v in before},head)
    if not {v['case'] for v in after}<=set(r['carry']): raise ValueError('Новая тема потеряна')
    return r
if __name__=='__main__':
    r=verify(Path(sys.argv[1]) if len(sys.argv)>1 else HERE,sys.argv[2] if len(sys.argv)>2 else None)
    print(r['block'],r['stage'],r['sha'],len(r['carry']),'тем. Следующий шаг —',r['next'])
    print('Состав записи проверен. Доказательства и приёмка проверяются отдельно.')
