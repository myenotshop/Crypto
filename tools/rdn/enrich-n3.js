'use strict';
// Counterfactual COPY of the old A1 cases. Do not feed live data here.
// Add the same invented venue cause to every first exit cancellation,
// independently of the expected output. Keep original fixtures unchanged.
const questions=JSON.parse(require('node:fs').readFileSync(process.argv[2]));
const order='P:exit:1';
for(const q of questions){
  const sent=q.journal.find(e=>e.type==='sent'&&e.command===order);
  if(!sent)continue;
  const {account,instrument}=q.plan;
  const why={order,account,instrument,at:sent.t+1,by:'venue',code:'ENGINE_ABORT'};
  for(const e of q.journal)if(e.order===order&&e.status==='canceled')e.cancel=why;
  for(const c of q.snaps)for(const o of c.orders)if(o.id===order&&o.status==='canceled')o.cancel=why;
}
console.log(JSON.stringify(questions));
