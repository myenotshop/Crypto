"""Правило урока 1 для Freqtrade. Написано отдельно от trade.js, чтобы поймать ошибки обоих."""
from datetime import timedelta

import numpy as np
from freqtrade.strategy import IStrategy, stoploss_from_absolute

COST = 0.0007


def swings(price, w, low):
    """[(свеча подтверждения, свеча точки, цена, выше=1/ниже=-1/равно=0/первая=None)]"""
    p = np.asarray(price, float)
    found, previous, i, n = [], None, 0, len(p)
    while i < n:
        j = i
        while j + 1 < n and p[j + 1] == p[i]:
            j += 1
        left, right = p[max(0, i - w):i], p[j + 1:j + 1 + w]
        if len(left) == w and len(right) == w:
            around = np.concatenate([left, right])
            if (around > p[i]).all() if low else (around < p[i]).all():
                found.append((j + w, j, p[i], None if previous is None else int(np.sign(p[i] - previous))))
                previous = p[i]
        i = j + 1
    return found


class Lesson1(IStrategy):
    INTERFACE_VERSION = 3
    can_short = True
    timeframe = '1h'
    width = 1
    startup_candle_count = 0
    stoploss = -0.99
    use_custom_stoploss = True
    use_custom_roi = True
    use_exit_signal = False
    minimal_roi = {}
    process_only_new_candles = True

    def populate_indicators(self, df, metadata):
        previous = df['close'].shift(1)
        tr = np.maximum(df['high'], previous) - np.minimum(df['low'], previous)
        atr = tr.rolling(14).mean().to_numpy()
        lows = {c: (p, s) for c, _, p, s in swings(df['low'], self.width, True)}
        highs = {c: (p, s) for c, _, p, s in swings(df['high'], self.width, False)}
        side, stop = np.zeros(len(df)), np.full(len(df), np.nan)
        low = high = None
        for i, close in enumerate(df['close'].to_numpy()):
            low, high = lows.get(i, low), highs.get(i, high)
            if not low or not high or i < 14:
                continue
            if i in lows and low[1] == 1 and high[1] == 1:
                side[i], stop[i] = 1, low[0] - 0.1 * atr[i]
            elif i in highs and high[1] == -1 and low[1] == -1:
                side[i], stop[i] = -1, high[0] + 0.1 * atr[i]
            if side[i] and 2 * COST * close / abs(close - stop[i]) > 0.25:
                side[i] = 0
        df['side'], df['stop'] = side, stop
        self.stops = getattr(self, 'stops', {})
        self.stops[metadata['pair']] = dict(zip(df['date'], stop))
        return df

    def populate_entry_trend(self, df, metadata):
        df['enter_long'] = (df['side'] == 1).astype(int)
        df['enter_short'] = (df['side'] == -1).astype(int)
        return df

    def populate_exit_trend(self, df, metadata):
        return df

    def level(self, pair, opened):
        return self.stops[pair][opened - timedelta(hours=1)]

    def confirm_trade_entry(self, pair, order_type, amount, rate, time_in_force, current_time, entry_tag, side, **kwargs):
        risk = rate - self.level(pair, current_time)
        return risk > 0 if side == 'long' else risk < 0

    def custom_stoploss(self, pair, trade, current_time, current_rate, current_profit, after_fill, **kwargs):
        return stoploss_from_absolute(self.level(pair, trade.open_date_utc), current_rate, is_short=trade.is_short, leverage=1)

    def custom_roi(self, pair, trade, current_time, trade_duration, entry_tag, side, **kwargs):
        # Freqtrade задаёт цель прибылью после комиссии, переводим в неё цену 2R.
        e = trade.open_rate
        x = e + 2 * (e - self.level(pair, trade.open_date_utc))
        f = COST
        return 1 - x * (1 + f) / (e * (1 - f)) if trade.is_short else x * (1 - f) / (e * (1 + f)) - 1

    def leverage(self, *args, **kwargs):
        return 1.0
