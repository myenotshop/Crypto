"""Score the original forecast, including when the external policy abstained."""
from collections import deque
from brain06 import PASS
from brain07 import AwareBrain, explain07
from durable07 import Durable


class MatchedScore(Durable):
    def __init__(self):
        super().__init__()
        self.losses = deque(maxlen=24)

    def resolve(self, at, y, issued):
        result = super().resolve(at, y, issued)
        # Never score a substituted neutral answer as the original model's skill.
        self.losses.append((at,(issued['corrected_p']-y)**2))
        return result

    def forecast(self, blocked=None):
        r = super().forecast(blocked)
        n = len(self.losses)
        gain = .25-sum(v for _,v in self.losses)/n if n else None
        if n < 16:
            status = 'insufficient'
        elif gain < 0:
            status = 'worse'
        elif gain < .02:
            status = 'thin'
        else:
            status = 'supported'
        r.update(skill=status, gain=gain, score_count=n,
                 first_scored=self.losses[0][0] if n else None,
                 last_scored=self.losses[-1][0] if n else None,
                 prior_answer=r['answer'], prior_reason=r['reason'],
                 evaluation_p=r['corrected_p'] if status=='supported' else .5)
        if status!='supported' and r['answer']!=PASS:
            r.update(answer=PASS,reason='skill_hold')
        return r


class ScoredBrain(AwareBrain):
    version = 'brain07/3'
    monitor_type = MatchedScore


def explain_score(card):
    r = card['monitor']
    if not r:
        return explain07(card)
    lead = 'Воздерживаюсь.' if r['reason']=='skill_hold' else explain07(card)
    if r['skill']=='insufficient':
        return lead + f" Проверено {r['score_count']} из необходимых 16 исходов."
    text = {'worse':'Моя оценка хуже постоянных 50%.',
            'thin':'Запаса относительно 50% недостаточно.',
            'supported':'На этом отрезке ошибка меньше, чем у постоянных 50%.'}
    return (lead+' '+text[r['skill']]+f" На {r['score_count']} исходах средняя квадратичная "
            f"ошибка {0.25-r['gain']:.4f} против 0.2500.")
