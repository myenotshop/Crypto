"""Вымышленные монеты и числа. Рынка здесь нет."""
from journal import LIMITS, RULES, app_version

T = 1798200000000


def obs(value, event, delay=120, verified=300):
    if value is None:
        return dict(source="synthetic", value=None, event_ms=None, available_ms=None, verified_ms=None)
    return dict(source="synthetic", value=value, event_ms=event, available_ms=event + delay,
                verified_ms=None if verified is None else event + verified)


def base(session, kind, key, at, mode="fixture", **kw):
    return dict(id=f"{session}:{key}", session=session, mode=mode, kind=kind, at_ms=at, **kw)


def market(session, t, mode="fixture"):
    """Состав рынка пишется отдельно от среза, чтобы пропажа кандидата была видна."""
    names = ["TEST-A", "TEST-B", "TEST-C", "TEST-D"]
    cand = [dict(symbol="TEST-A", reason="вернулась к зоне", inputs=dict(price=obs(100.0, t - 700), oi=obs(5000.0, t - 900))),
            dict(symbol="TEST-B", reason="рост OI", inputs=dict(price=obs(None, 0), oi=obs(7000.0, t - 600))),
            dict(symbol="TEST-C", reason="рост OI", inputs=dict(price=obs(50.0, t - 90000), oi=obs(8000.0, t - 600)))]
    return [base(session, "roster", "roster", t - 500, mode, source="synthetic-list", symbols=names),
            base(session, "snapshot", "snap", t, mode, roster=f"{session}:roster", source="synthetic-radar", candidates=cand,
                 rejected={"TEST-D": "объём ниже порога"})]


def card(session, symbol, at, key=None, mode="fixture", **kw):
    row = base(session, "card", key or "card-" + symbol, at, mode, snapshot=f"{session}:snap", symbol=symbol, actor="Стас",
               action="idea", style="scalp", side="long", trigger=dict(text="закрепление выше зоны", level=100.5),
               cancel=dict(text="новый минимум", level=99.0), target=dict(text="встречная зона", level=104.0),
               expires_ms=at + 900000, reason="возврат в зону после снятия минимума", needs=[], limits=None,
               versions=dict(app=app_version(), rules=RULES))
    row.update(kw)
    row["limits"] = row["limits"] or dict(LIMITS[row["style"]])
    return row


EMPTY = dict(side=None, trigger=dict(text="", level=None), cancel=dict(text="", level=None),
             target=dict(text="", level=None), expires_ms=None)


def story(s="demo", t=T):
    """Полный путь: срез → решения → попытка, ручной выход, повтор → модель отдельно."""
    a, one, two = f"{s}:card-TEST-A", f"{s}:try1", f"{s}:try2"

    def fact(key, at, attempt, event, qty, price, fee=0.05, manual=False, reason=None):
        return base(s, "fact", key, at, attempt=attempt, event=event, qty=qty, price=price, fee=fee, manual=manual,
                    reason=reason, evidence_ref="synthetic:" + key)

    def guard(key, at, attempt, stop, qty):
        return base(s, "protection", key, at, attempt=attempt, stop=stop, qty=qty, evidence_ref="synthetic:" + key)

    return market(s, t) + [
        card(s, "TEST-A", t + 800),
        card(s, "TEST-B", t + 900, action="unknown", reason="цены нет, есть только OI", **EMPTY),
        card(s, "TEST-C", t + 1000, action="pass", reason="цена старая, решать не по чему", **EMPTY),
        base(s, "attempt", "try1", t + 5000, card=a, n=1, entry=100.5, stop=99.0, qty=2, reason="условие выполнено"),
        fact("in1", t + 5100, one, "fill_in", 2, 100.6),
        guard("sl1", t + 5110, one, 99.0, 2),
        base(s, "change", "chg1", t + 20000, card=a, attempt=None, field="target", value=103.0, reason="ближе встречная зона"),
        fact("out1", t + 30000, one, "fill_out", 2, 101.0, manual=True, reason="испугался отката"),
        base(s, "attempt", "try2", t + 60000, card=a, n=2, entry=100.8, stop=99.4, qty=1, reason="повторный возврат"),
        fact("in2", t + 60100, two, "fill_in", 1, 100.8),
        guard("sl2", t + 60110, two, 99.4, 1),
        fact("out2", t + 90000, two, "fill_out", 1, 99.4),
        base(s, "reveal", "reveal", t + 900800, snapshot=f"{s}:snap"),
        base(s, "model", "model1", t + 901000, card=a, model_ref="ручной пример", through_ms=t + 900800,
             result="по исходному плану цель 104 достигнута, вход предположен по 100.5"),
    ]
