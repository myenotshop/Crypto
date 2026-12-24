'use strict';
// Race driver. The parent opens the same file from multiple Node processes.
const {open}=require('./auto-a');
const db=open(process.argv[2]);
process.on('message',request=>{
  const result=db.claim(request);
  db.close();
  process.send(result,()=>process.exit(0));
});
process.send('ready');
