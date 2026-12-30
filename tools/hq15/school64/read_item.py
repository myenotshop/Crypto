"""Term 1 versus 6. Scope and evidence from unlabelled text only."""
import re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'school63'))
from relations import extract

def observe(text):
    if text.count('[')!=1 or text.count(']')!=1:raise ValueError('scope')
    s=text.split('[',1)[1].split(']',1)[0].strip()
    if not s or ']' in text.split('[')[0]:raise ValueError('empty or reversed scope')
    facts,e=extract(s)
    def mark(k,p):
        m=re.search(p,s,re.I)
        if m:e[k]=[m.start(),m.end(),m.group()]
        return bool(m)
    flags=set()
    for k in ('series','actor','inside','same','absent','unknown_actor'):
        if facts.get(k):flags.add(k)
    # Only phase nouns may serve as the two endpoints, never the player's intention.
    if 'phase1' in e and 'phase2' in e and not facts.get('same') and facts.get('linked'):
        flags.add('ends')
    if any(facts.get(k) for k in ('movement','rise','fall')):flags.add('move')
    if facts.get('build') or facts.get('release'):flags.add('action')
    if mark('denied_move',r'\b(?:без (?:жодного )?руху|рух\w* (?:не було|немає|відсутн\w*|не виник\w*|не описан\w*)|не було (?:жодного )?руху|не (?:зазначено|вказано|описано) (?:жодного )?руху)\b'):
        flags.discard('move');flags.add('no_move')
    if mark('uncertain',r'\b(?:чи (?:саме )?(?:ці|це|дії|вони|його|був|були|спричин\w*|запуст\w*)|не (?:спричин\w*|запуска\w*|виклик\w*)|незалежно від|зв.яз\w* (?:між ними )?(?:невідом\w*|не \w+|нема\w*)|без зв.язку)\b'):
        flags.add('uncertain')
    if mark('cause',r'\b(?:запус\w*|спричин\w*|виклика\w*|викликав\w*|пород\w*|ініцію\w*|зумов\w*|призвод\w*|призв\w*|внаслідок|завдяки|через (?:це|ці дії)|як наслідок|дає початок)\b') and 'uncertain' not in flags:
        flags.add('cause')
    if mark('action_missing',r'\b(?:що (?:в них )?робив|не (?:накопичу\w*|набира\w*|розподіля\w*)|дії (?:великого гравця )?(?:не \w+|невідом\w*))\b'):
        flags.discard('action')
    return s,flags,e
