// node trades.cjs ПАПКА_ЕНОТА ПАПКА_ДАННЫХ > trades.csv — сделки основной версии прежнего бэктеста, по открытой истории.
const path=require('node:path'),core=path.resolve(process.argv[2]);
const B=require(path.join(core,'backtest.js')),M=require(path.join(core,'market.js')),T=require(path.join(core,'trade.js'));
const cfg={...T.base,width:1};console.log('symbol,opened,closed,netR');
for(const s of B.load(process.argv[3])){
 const rows=M.validate(B.group(s.rows,'1h'),'1h'),e=T.advance(T.create(),rows,'1h',cfg,{at:T.decisions(rows,1),funding:s.funding});
 for(const x of e)if(x.type==='exit')console.log([s.symbol,x.opened,x.t,x.netR].join());
}
