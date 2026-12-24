"""HQ-ENTRY. Frozen synthetic cases, independent of any execution engine.

Python 3, no dependencies. A fee of 10 basis points on each fill, no rounding.
The short reflects prices about 100, so the gross is symmetric but the fee isn't.
"""
from decimal import Decimal as D
from itertools import product
import json

# M5 confirmation, target (otherwise stop), opposing volume at C,
# missing information. Event order and reason are in the original report.
REFERENCE = (
    (True,  True,  15, ''),
    (False, False,  0, ''),
    (True,  True,   0, ''),
    (True,  False,  9, ''),
    (True,  True,   5, ''),
    (True,  True,  15, 'C'),
    (True,  True,  15, 'A'),
    (False, False,  0, ''),
)
LONG = (
    ('36.5586', '27.95', '37.96'),
    ('-23.3814', '0', '0'),
    ('36.5586', '27.95', '0'),
    ('-23.3814', '-31.99', '-8.792'),
    ('36.5586', '27.95', '0'),
    ('36.5586', '27.95', None),
    (None, '27.95', '37.96'),
    ('-23.3814', '0', '0'),
)


def expected(side, confirmed, target, sold, missing='', *, ahead=5, ppm=1000):
    """Return (quantity, net in quote currency) or (None,None) per arm.

    Only the stated controlled experiments. No cancellation ahead, no
    funding, all exits complete at one price, all eligible trades at 100.
    """
    if side not in (-1, 1) or min(sold, ahead, ppm) < 0:
        raise ValueError('bad fixture')
    exit_price = D(100 + side * (4 if target else -2))
    fee = D(ppm) / 1_000_000
    filled = sum(sold >= slot for slot in range(ahead+1, ahead+11))
    orders = {
        'A': [(6, D(100) + side*D('0.1')), (4, D(100) + side*D('0.2'))],
        'B': [(10, D(100+side))] if confirmed else [],
        'C': [(filled, D(100))] if confirmed else [],
    }
    out = {}
    for arm, fills in orders.items():
        if arm in missing:
            out[arm] = (None, None)
            continue
        qty = sum(q for q, _ in fills)
        cash = sum((-side - fee)*q*p for q, p in fills)
        out[arm] = qty, cash + (side - fee)*qty*exit_price
    return out


def matrix():
    """Boundary sweep, paired long/short with and without fees."""
    for side, target, ahead, sold, ppm in product(
            (1, -1), (True, False), (1, 5, 17), range(31), (0, 1000)):
        yield side, target, ahead, sold, ppm


def verify():
    for case, want in zip(REFERENCE, LONG, strict=True):
        got = expected(1, *case)
        assert [v[1] for v in got.values()] == [None if x is None else D(x) for x in want]
    count = 0
    for side, target, ahead, sold, ppm in matrix():
        result = expected(side, True, target, sold, ahead=ahead, ppm=ppm)
        qty, net = result['C']
        assert qty == min(10, max(0, sold-ahead))
        assert (net == 0) == (qty == 0)
        mirror = expected(-side, True, target, sold, ahead=ahead, ppm=ppm)
        for arm, (q, value) in result.items():
            # Paired prices sum to 200 at both entry and exit.
            gross = value + mirror[arm][1] + D(400*q*ppm)/1_000_000
            assert gross == 2*(q*(4 if target else -2) - {'A':D('1.4'),'B':10,'C':0}[arm])
        count += 1
    return count


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    print(json.dumps(dict(reference=len(REFERENCE), matrix=verify(),
                          engine_executed=False)))
