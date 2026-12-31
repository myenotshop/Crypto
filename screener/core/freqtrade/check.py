"""Независимая сверка движка: Freqtrade против trade.js на одних свечах, H1, ширина 1, без финансирования.

python check.py ПАПКА_С_ДАННЫМИ ВРЕМЕННАЯ_ПАПКА [МЕСЯЦЕВ]
Биржа не нужна: рынки описаны здесь, свечи берутся из файлов history.py.
"""
import json
import logging
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from freqtrade.configuration import Configuration, TimeRange
from freqtrade.data.history import get_datahandler
from freqtrade.enums import CandleType, RunMode
from freqtrade.exchange import Exchange
from freqtrade.optimize.backtesting import Backtesting

HERE = Path(__file__).resolve().parent
JS = '''const {group,load}=require(process.argv[1]+"/backtest.js"),T=require(process.argv[1]+"/trade.js");const out={};
for(const s of load(process.argv[2])){const rows=group(s.rows,"1h"),e=T.advance(T.create(),rows,"1h",{...T.base,width:1});
out[s.symbol]={rows,trades:e.filter(x=>x.type==="exit")}}process.stdout.write(JSON.stringify(out));'''


def market(symbol):
    base = symbol[:-4]
    return {'id': symbol, 'symbol': f'{base}/USDT:USDT', 'base': base, 'quote': 'USDT', 'settle': 'USDT', 'active': True,
            'type': 'swap', 'swap': True, 'spot': False, 'future': False, 'linear': True, 'inverse': False, 'contract': True,
            'contractSize': 1.0, 'taker': 0.0005, 'maker': 0.0002, 'precision': {'amount': 1e-12, 'price': 1e-10},
            'limits': {'amount': {'min': None, 'max': None}, 'cost': {'min': None, 'max': None}, 'price': {'min': None, 'max': None}, 'leverage': {'min': 1, 'max': 20}},
            'info': {'underlyingType': 'COIN'}}


def main(folder, work):
    ours = json.loads(subprocess.run(['node', '-e', JS, str(HERE.parent), folder], check=True, capture_output=True, text=True).stdout)
    pairs = {f'{s[:-4]}/USDT:USDT': s for s in ours}
    markets = {p: market(s) for p, s in pairs.items()}
    data = Path(work) / 'data'
    (data / 'futures').mkdir(parents=True, exist_ok=True)
    handler = get_datahandler(data, 'feather')
    for pair, s in pairs.items():
        df = pd.DataFrame(ours[s]['rows'], columns=['date', 'open', 'high', 'low', 'close', 'volume']).astype(dict.fromkeys(['open', 'high', 'low', 'close', 'volume'], float))
        df['date'] = pd.to_datetime(df['date'], unit='ms', utc=True).dt.as_unit('ms')
        handler.ohlcv_store(pair, '1h', df, CandleType.FUTURES)
        for kind in (CandleType.MARK, CandleType.FUNDING_RATE):
            zero = df.copy()
            if kind == CandleType.FUNDING_RATE:
                zero['funding_rate'] = 0.0
            handler.ohlcv_store(pair, '1h', zero, kind)
    config = {'trading_mode': 'futures', 'margin_mode': 'isolated', 'stake_currency': 'USDT', 'stake_amount': 100, 'dry_run': True,
              'dry_run_wallet': 1e9, 'max_open_trades': -1, 'timeframe': '1h', 'fee': 0.0007, 'strategy': 'Lesson1', 'strategy_path': str(HERE),
              'datadir': data, 'user_data_dir': Path(work), 'exchange': {'name': 'binance', 'pair_whitelist': list(pairs), 'pair_blacklist': []},
              'pairlists': [{'method': 'StaticPairList'}], 'entry_pricing': {'price_side': 'other', 'use_order_book': False}, 'exit_pricing': {'price_side': 'other', 'use_order_book': False},
              'export': 'none', 'dataformat_ohlcv': 'feather', 'runmode': RunMode.BACKTEST, 'enable_protections': False, 'backtest_cache': 'none',
              'order_types': {'entry': 'market', 'exit': 'market', 'stoploss': 'market', 'stoploss_on_exchange': False}}
    tiers = {p: [{'minNotional': 0, 'maxNotional': 1e12, 'maintenanceMarginRate': 0.0, 'maxLeverage': 20, 'maintAmt': 0.0}] for p in pairs}

    def reload(self, *a, **k):
        self._markets = markets
        self._last_markets_refresh = 2**62

    # Цены не округляем до шага биржи: в trade.js округления тоже нет.
    with patch.object(Backtesting, 'get_pair_precision', lambda *a: (1e-10, 4)), patch.object(Exchange, 'reload_markets', reload), patch.object(Exchange, 'validate_config', lambda *a, **k: None), \
            patch('freqtrade.exchange.binance.Binance.load_leverage_tiers', lambda self: {}), \
            patch('freqtrade.exchange.binance.Binance.additional_exchange_init', lambda self: None), \
            patch.object(Exchange, 'fill_leverage_tiers', lambda self: setattr(self, '_leverage_tiers', tiers)):
        bt = Backtesting(config)
        bt._set_strategy(bt.strategylist[0])
        frames, span = bt.load_bt_data()
        ready = bt.strategy.advise_all_indicators(frames)
        start, stop = min(d['date'].iloc[0] for d in frames.values()), max(d['date'].iloc[-1] for d in frames.values())
        result = bt.backtest(processed=ready, start_date=start.to_pydatetime(), end_date=stop.to_pydatetime())['results']
    result = result[result['exit_reason'] != 'force_exit']
    same = 0
    report = {'only_js': 0, 'only_freqtrade': 0, 'exit_time': 0, 'exit_price': 0}
    examples, delta, reasons, chains = [], 0.0, {}, {}
    totals = [0.0, 0.0]
    for pair, s in pairs.items():
        theirs = {int(r.open_date.timestamp() * 1000): r for r in result[result['pair'] == pair].itertuples()}
        mine = {t['opened']: t for t in ours[s]['trades']}
        report['only_js'] += len(mine.keys() - theirs.keys())
        report['only_freqtrade'] += len(theirs.keys() - mine.keys())
        # Первое расхождение цепочки: до него обе стороны были согласны.
        agreed = True
        for t in sorted(mine.keys() | theirs.keys()):
            both = t in mine and t in theirs
            if agreed and not both:
                if t in theirs:
                    held = [m for m in mine.values() if m['opened'] < t <= m['bar']]
                    kind = ('вход Freqtrade в свече, где прежняя сделка ещё не закрыта' if held and held[0]['bar'] == t
                            else 'у trade.js сделка ещё открыта' if held else 'другое')
                else:
                    kind = 'только trade.js'
                chains[kind] = chains.get(kind, 0) + 1
            agreed = both
        for t in sorted(mine.keys() & theirs.keys()):
            a, b = mine[t], theirs[t]
            assert abs(a['entry'] - b.open_rate) < 1e-9 * a['entry'] and (a['d'] < 0) == b.is_short
            # Доходность к номиналу входа: у Freqtrade знаменатель включает комиссию.
            pa = (a['gross'] - a['costs']) / (a['entry'] * a['qty'])
            pb = b.profit_abs / (b.open_rate * b.amount)
            totals[0] += pa
            totals[1] += pb
            if a['bar'] != int(b.close_date.timestamp() * 1000):
                report['exit_time'] += 1
            elif abs(a['price'] - b.close_rate) > 1e-6 * a['price']:
                report['exit_price'] += 1
            else:
                same += 1
                delta = max(delta, abs(pa - pb))
                continue
            reasons[a['why'] + '/' + b.exit_reason] = reasons.get(a['why'] + '/' + b.exit_reason, 0) + 1
            if len(examples) < 12:
                examples.append((s, a['bar'], a['d'], a['why'], a['price'], b.exit_reason, str(b.close_date), b.close_rate, a['stop'], a['target']))
    print(json.dumps({'trade.js': sum(len(x['trades']) for x in ours.values()), 'freqtrade': len(result), 'same': same, **report,
                      'chain_starts': chains, 'differences_by_reason': reasons, 'max_result_difference': delta, 'sum_js': totals[0], 'sum_freqtrade': totals[1]}, ensure_ascii=False, indent=1))
    for e in examples:
        print(*e)


if __name__ == '__main__':
    logging.disable(logging.WARNING)
    main(sys.argv[1], sys.argv[2])
