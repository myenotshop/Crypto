"""Second practice pass. Keep the proposition around each mention, including negation.
Use old learned conjunctions only after checking speaker, action, and attribution.
Never turn a question into proof. Narrow Ukrainian classroom language only.
"""
import sys,re,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from answer import rules
from read_item import observe
MOVE=r'\b(?:рух\w*|перехід\w*|переміщ\w*|шлях\w*|зрост\w*|падін\w*|підйом\w*|спад\w*|пройш\w*|дістал\w*)\b'
ACT=r'\b(?:накопичу\w*|накопичив\w*|набира\w*|набрав\w*|набір|набор\w*|розподіля\w*|розподілив\w*|розда\w*|розподіл(?:у|ом)?)\b'
CAUSE=r'\b(?:виклик\w*|спричин\w*|пород\w*|ініці\w*|запус\w*|зумов\w*|призв\w*|призво\w*|наслід\w*|через те,? що|через (?:ці|його|дії)|внаслідок|завдяки|дає початок|стали причиною|дали початок|поштовх\w*)\b'
UNSURE=r'\b(?:невідом\w*|не (?:відом\w*|встанов\w*|з.ясован\w*|підтверд\w*|доведен\w*|знаємо|зрозуміло|ясно|визначен\w*)|під питанням|сумнів\w*|неясно|питання)\b|\?'
OTHER=r'\b(?:новин\w*|повідомлення|звіт\w*|заяв\w*|зовнішн\w* (?:чинник|поді)\w*|поді\w*|рішенн\w* банку|інші учасники)\b'
def answer(text):
    s,old,h=observe(text)
    def hits(p):return list(re.finditer(p,s,re.I))
    def has(p):return re.search(p,s,re.I) is not None
    ev={}
    def add(k,m):ev.setdefault(k,[]).append([m.start(),m.end(),m.group()])
    def keep(k,p):
        for m in hits(p):add(k,m)
        return k in ev
    def reply(k,reason,status):
        # Scope contains the full evidence. Do not clip a negative or a qualifier.
        return dict(object=s,term=k,basis=reason,status=status,support=ev)
    flags=set()
    if keep('move',MOVE):flags.add('move')
    if keep('actor',r'\b(?:велик|крупн)\w* (?:грав|учасни|інвестор)\w*\b'):flags.add('actor')
    if keep('series',r'\b(?:ланцю\w*|послідовн\w*|сукупніс\w*|чергуван\w*|низк\w* фаз\w*|усі (?:ринкові )?фази|всі (?:ринкові )?фази|зміна фаз|фази одна за одною|фази й рухи разом)\b'):flags.add('series')
    phases=set()
    for m in hits(r'\b(?:накопичення|накопиченню|накопиченням|розподіл(?:у|ом)?)\b'):
        if not re.search(r'\b(?:фаз\w*|стаді\w*)\b',s[:m.start()],re.I):continue
        if re.match(r'\s+(?:позиці\w*|актив\w*)\b',s[m.end():],re.I):continue
        add('phase',m)
        phases.add(m.group().lower()[:4])
    if len(phases)==2:flags.add('ends')
    if keep('qualifier',UNSURE):flags.add('doubt')
    if 'series' not in flags:
        if keep('inside',r'\b(?:(?:в|у) межах (?:тієї (?:ж|самої)|однієї|тої самої)|(?:в|у)середині|в одній і тій самій|в одній фазі|однієї й тієї самої фази|не (?:вийш\w*|залиши\w*) за межі)\b'):
            return reply(0,'inside','excluded')
        if keep('negative',r'\b(?:руху (?:між ними )?не було|жодного руху|рух\w* не (?:виник\w*|відбу\w*)|не було (?:жодного )?руху|без руху)\b'):
            return reply(0,'no_move','excluded')
        if 'doubt' in flags and (has(r'\bчи\s+(?:був|стався|відбув\w*|виник\w*|існу\w*|рух\w*|пройш\w*|здійсн\w*|є\b)') or not has(r'\b(?:напрям\w*|бік|поряд\w*|куди|угору чи|вгору чи)\b') and 'ends' in flags):
            return reply(0,'unknown_move','unknown')
        if 'move' not in flags:return reply(0,'missing_move','missing')
        if 'ends' not in flags:
            if keep('start',r'\b(?:поча\w*|старт\w*|вируш\w*|з фази|від фази)\b'):return reply(0,'missing_end','missing')
            if keep('end',r'\b(?:кінець|заверш\w*|зупини\w*|до фази|закінч\w*)\b'):return reply(0,'missing_start','missing')
            return reply(0,'missing_pair','unresolved')
        if rules[1]<=flags:
            return reply(1,'movement_between_phases','stated')
    else:
        for m in hits(ACT):
            if re.search(r'\b(?:фаз\w*|стаді\w*)\s*$',s[:m.start()],re.I) and m.group().lower() in ('розподілу','розподіл'):continue
            add('action',m)
        if 'action' in ev:flags.add('action')
        keep('rise',r'\b(?:вгору|угору|зрост\w*|підйом\w*|висхід\w*)\b')
        keep('fall',r'\b(?:вниз|униз|падін\w*|спад\w*|низхід\w*)\b')
        if keep('cause',CAUSE):flags.add('cause')
        if keep('actor_question',r'\b(?:чи (?:великий|великим|крупний|це великий)|хтось|розмір\w* (?:учасник|грав)\w*|хто саме)\b'):
            return reply(0,'missing_actor','unknown')
        if keep('denied_actor',r'\b(?:без великого|немає великого|лише дрібні|великого гравця (?:немає|не було))\b'):
            return reply(0,'actor_excluded','excluded')
        if 'actor' not in flags:return reply(0,'missing_actor','missing')
        if 'action' not in flags:return reply(0,'missing_action','missing')
        if 'move' not in flags:return reply(0,'missing_move','missing')
        if 'doubt' in flags:return reply(0,'unknown_cause','unknown')
        other=keep('other',OTHER)
        if keep('rejected',r'\b(?:не (?:вплин\w*|вплива\w*|спричин\w*|виклик\w*|ініці\w*|запус\w*|пов.язан\w*|були причиною|стали причиною|зумов\w*|дії|гравець)|незалежно від|без впливу|зв.язок виключен\w*|вплив\w* (?:відкинуто|виключено)|ніяк не)\b'):
            return reply(0,'cause_excluded','excluded')
        if other:return reply(0,'competing_cause','unresolved')
        if 'cause' not in flags:return reply(0,'missing_cause','missing')
        if rules[6]<=flags:return reply(6,'chain_action_causes_move','stated')
    return reply(0,'unparsed','unresolved')
if __name__=='__main__':
    for line in sys.stdin:print(json.dumps(answer(line.strip()),ensure_ascii=False))
