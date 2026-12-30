"""HYP01-R. One synthetic instrument, ms UTC. No network, files or orders."""
from dataclasses import dataclass
from collections import deque

from hyp01 import classify


@dataclass(frozen=True)
class Reading:
    at: int
    verdict: str
    reason: str
    # Reconstruction at T is explanatory only. Never send to decision logic.
    reconstructed: tuple[str, str]
    missed_closes: tuple[int, ...] = ()
    witnessed_spikes: tuple[int, ...] = ()


def read_radar(core, stream, at):
    """Apply HYP01 only if its raw prior statuses were knowable at each deadline.

    Each M5 decision uses a rolling day of M1. For valid data already complete
    at T, a historical window was complete at its own close iff the latest
    delivery in that window did not exceed the close. Keep the rolling maximum
    in a monotone queue. Unknown or contradictory input cannot become FIRST.
    """
    m, step = core.MIN, core.M5
    if type(at) is not int or at % step:
        raise ValueError("expected M5 close in integer milliseconds")
    left = at - core.REPEAT + step - core.DAY
    seen = []
    for event in stream:
        if not isinstance(event, (tuple, list)) or len(event) != 3:
            return Reading(at, 'UNKNOWN', 'bad_event', ('UNKNOWN', 'bad_event'))
        t, received, bar = event
        if type(t) is not int:
            return Reading(at, 'UNKNOWN', 'bad_clock', ('UNKNOWN', 'bad_clock'))
        if not left <= t < at:
            continue
        if type(received) is not int:
            return Reading(at, 'UNKNOWN', 'bad_clock', ('UNKNOWN', 'bad_clock'))
        if received <= at:
            seen.append((t, received, bar))

    snapshot = classify(core, seen, at)
    if snapshot[0] in ('NONE', 'UNKNOWN'):
        return Reading(at, *snapshot, snapshot)

    # classify has verified uniqueness, OHLCQ and full coverage of all 72 windows.
    arrived = {t: a for t, a, _ in seen}
    bars = core.Bars({t: r for t, _, r in seen})
    latest = deque()
    missed, witnessed = [], []
    for t in range(left, at - step, m):
        close = t + m
        while latest and latest[0] < close - core.DAY:
            latest.popleft()
        while latest and arrived[latest[-1]] <= arrived[t]:
            latest.pop()
        latest.append(t)
        if close < left + core.DAY or close % step:
            continue
        if arrived[latest[0]] > close:
            missed.append(close)
        elif core.status_at(bars, close)[0] in core.SIGNALS:
            witnessed.append(close)
    result = ('UNKNOWN', 'missed_deadline') if missed else snapshot
    return Reading(at, *result, snapshot, tuple(missed), tuple(witnessed))
