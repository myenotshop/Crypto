'use strict';
const db=require('./auto-a').open(process.argv[2],{simulatedRetry:'A1'});
process.on('message',r=>{
  const result=db.retry(r,'A1');
  db.close();process.send(result,()=>process.exit(0));
});
process.send('ready');
