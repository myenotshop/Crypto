'use strict';
// Использовать поверх Whole или deep() проверенной версии. Старый from не служит датой линии после переноса.
const separate=Base=>class extends Base {
 confirm(i){
  const last={...this.lead},first=this.tries[0].k;
  super.confirm(i);
  const e=this.log.at(-1),prior=e.from;
  Object.assign(e,{from:last.k,line:last.price,intervalStart:first,legEnd:prior,anchorConflict:prior!==last.k});
  if(e.anchorConflict)e.lineStatus='спорно';
 }
};
module.exports={separate};
