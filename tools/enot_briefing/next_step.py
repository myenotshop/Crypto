"""Offline next-step demo, never launches a job or makes a market call.
The host supplies a structured snapshot, not free text or live services.
"""
from dataclasses import dataclass, fields
from math import isfinite
from typing import NamedTuple

@dataclass(frozen=True)
class Context:
    limit_lifted: bool = False
    interrupted: bool = False
    status: str = "unknown"
    spread_case: bool = False
    cross_asset_check: str = "missing"
    current: bool = True
    planned_pause: bool = False
    seen: frozenset = frozenset()

class Hint(NamedTuple):
    code: str
    question: str
    evidence: str

def suggest(c):
    for f in fields(c):
        if f.type is bool and type(getattr(c, f.name)) is not bool:
            raise ValueError(f.name)
    if c.status not in ("working","done","unknown","stopped"):
        raise ValueError("status")
    if c.cross_asset_check not in ("missing","queued","done"):
        raise ValueError("cross_asset_check")
    if not c.current or c.planned_pause:
        return None
    if c.interrupted and c.limit_lifted and c.status in ("stopped","unknown"):
        h = Hint("resume", "Появился ли новый результат у прежнего задания после снятия лимита?",
                 "Сверить ID, состояние и время последней записи. Повтор не запускать.")
        return None if h.code in c.seen else h
    if c.spread_case and c.cross_asset_check == "missing":
        h = Hint("basis", "На других монетах разрыв сокращал спот, фьючерс или оба?",
                 "Сверить очередь, синхронные цены, доступность переводов, OI и фандинг.")
        return None if h.code in c.seen else h
    return None

def attribution(s0, f0, s1, f1, *, complete, tick=0.01):
    """Fixed-horizon price-gap decomposition. Same underlying and quote units.
    Return signed contributions. A negative term widened the initial gap.
    """
    values = (s0,f0,s1,f1,tick)
    if complete is not True or any(type(v) not in (int,float) or
                                    not isfinite(v) or v <= 0 for v in values):
        return ("unknown",None,None)
    if abs(s0-f0) <= tick:
        return ("no_gap",None,None)
    d = 1 if s0 > f0 else -1
    spot, perp = d*(s0-s1), d*(f1-f0)
    if d*(s1-f1) < -tick:
        tag = "crossed"
    elif spot+perp <= tick:
        tag = "no_convergence"
    elif min(spot,perp) > tick:
        tag = "both"
    else:
        tag = "spot" if spot > perp else "perp"
    return (tag,spot,perp)

class Card(NamedTuple):
    decision: str
    evidence: str
    uncertainty: str
    restriction: str
    critical: bool

class Display(NamedTuple):
    facts: Card
    aside: str
    hint: Hint | None

def present(card, hint=None, mood="steady"):
    """Decoration goes in a separate field after the immutable facts."""
    if card.critical is not False:
        return Display(card, "", None)
    aside = {"steady":"Сверим детали.", "warm":"Стас, глянем поближе?",
             "wry":"Красиво. Проверим под капотом.", "quiet":""}
    return Display(card, aside.get(mood,""), hint)
