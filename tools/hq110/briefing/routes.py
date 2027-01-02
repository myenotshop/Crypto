"""Статический контроль связей версии d70dfc26. python3 -IB routes.py ПАПКА_screener/core"""
import sys
from hashlib import sha256
from pathlib import Path

def inspect(src):
    def need(name,*parts):
        for part in parts:
            if part not in src[name]:
                raise ValueError(name + ' | ' + part[:60])
    for file in ['lesson1.js','market.js','trade.js']:
        need('Enot.html', '<script>\n'+src[file].strip()+'\n</script>')
    need('build.cjs',"read('trade.js')+read('market.js')","read('lesson1.js')")
    for name in ('chart.js','Enot.html'):
        need(name,'new Lesson1.Enot()', 'memo.enot.say()', "view.rule==='lesson'",'s?s.marks:Market.marks(rows,view.width)')
    for name in ('trader.js','Enot.html'):
        need(name,'Trade.advance(x.state,d.closed,tf,Trade.base,{funding:paid})','Trade.advance(s,view.rows,view.tf)')
    need('trade.js','width:1,','opt.at||decisions(rows,cfg.width)','M.marks(rows,width)',"require('./market.js')")
    need('backtest.js','at:Trade.decisions(rows,v.width)','{at:s.at,funding:s.funding,flip}')
    need('market.js','function marks(rows,w)')
    need('README.md','Э81','Пробная сделка и бэктест идут по простым точкам')
    need('lesson1.js','Э82')
    for name in ('trade.js','market.js','backtest.js'):
        if 'Lesson1.' in src[name]:raise ValueError('проверить новый путь '+name)
    return sha256(src['lesson1.js'].encode()).hexdigest()

if __name__=='__main__':
    base=Path(sys.argv[1])
    data={f:(base/f).read_text(encoding='utf8') for f in ('Enot.html','README.md','build.cjs','market.js','trade.js','trader.js','chart.js','lesson1.js','backtest.js')}
    print('lesson1.js',inspect(data))
    print('Chart: Lesson1.Enot or simple. Paper and backtest: Market.marks. README E81 vs code E82.')
    for name,needle in [('Enot.html','const Lesson1='),('chart.js','memo.enot.say()'),('trader.js','Trade.advance(s,view.rows,view.tf)'),('backtest.js','at:Trade.decisions(rows,v.width)'),('trade.js','M.marks(rows,width)')]:
        try:inspect({**data,name:data[name].replace(needle,'removed')})
        except ValueError:print('Detected altered link in', name)
        else:raise AssertionError(name)
