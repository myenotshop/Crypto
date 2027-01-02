'use strict';
// This isolated synthetic replay does not accept new tasks and never exports a permission.
const {open}=require('./learner.cjs');
if(require.main===module){
 const input=JSON.parse(require('node:fs').readFileSync(0,'utf8')),m=open(input.names,{features:input.names,sources:['reviewed']});
 for(const event of input.events)m.append(event);
 process.stdout.write(JSON.stringify({model:m.head(),execution:false}));
}
