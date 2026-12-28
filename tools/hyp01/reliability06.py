"""Shadow predictions are recorded even when publication is withheld."""
import json

from brain06 import Brain, CONTINUE, PASS, explain


def assess(candidate, recent):
    if candidate == PASS:
        return PASS, 'no_candidate'
    if len(recent) < 8:
        return PASS, 'unproven'
    if not recent[-1][1]:
        return PASS, 'last_error'
    if sum(ok for t,ok in recent) < 7:
        return PASS, 'unstable'
    return candidate, 'passed'


def describe(card):
    if card['check'] == 'no_candidate':
        return explain(card)
    verdict = {'unproven':'Пока мало проверенных прогнозов',
               'last_error':'Последний похожий прогноз был ошибочным',
               'unstable':'В этом контексте слишком много ошибок',
               'passed':'Проверка пройдена'}[card['check']]
    history = card['audit']
    result = ('Ожидаю продолжения' if card['answer'] == CONTINUE else
              'Воздерживаюсь' if card['answer'] == PASS else 'Не ожидаю продолжения')
    return (f'{result}. {verdict}. Верно {sum(ok for _,ok in history)} из {len(history)} '
            'предыдущих проверенных гипотез этой группы.')


class SelectiveBrain(Brain):
    version = 'brain06/2'

    def before_save(self, card):
        at = card['radar']['at']
        recent = []
        edge = at
        if card['group'] is not None:
            for t, raw, y in self.db.execute("""
                SELECT e.at,e.card,o.continued FROM episodes e JOIN outcomes o USING(at)
                WHERE e.bucket=? AND o.received<? ORDER BY e.at DESC""",
                (card['group'],at)):
                prediction = json.loads(raw)['shadow']
                if prediction == PASS or t + 3*self.k.M5 > edge:
                    continue
                recent.append([t,int((prediction == CONTINUE) == bool(y))])
                edge = t
                if len(recent) == 8:
                    break
        recent.reverse()
        card['audit'] = recent
        card['shadow'] = card['answer']
        card['answer'], card['check'] = assess(card['shadow'], recent)
