'use strict';
const {separate}=require('./anchors'),fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const {Whole,deep}=require(path.resolve(process.argv[2],'tools/hq19/l1_4/source/variants.js'));
let bad=0,fixed=0,total=0;
for(const [rows,t] of JSON.parse(fs.readFileSync(0))){
 const base=t?deep(t/10):Whole,updated=separate(base),old=new base(),now=new updated();
 for(const r of rows){old.add(r);now.add(r);}
 assert.equal(old.log.length,now.log.length);
 for(let j=0;j<old.log.length;j++){
  const o=old.log[j],e=now.log[j];
  if(o.kind!=='продолжение'){assert.deepEqual(e,o);continue;}
  total++;
  const s=e.side,col=s>0?2:3,opp=5-col;
  const {from,intervalStart,legEnd,anchorConflict,lineStatus,...rest}=e;
  assert.deepEqual({...rest,from:legEnd},o);
  assert.equal(e.line,rows[from][col]);assert.equal(e.hit.length,3);
  assert(legEnd<e.k&&intervalStart<=legEnd);
  assert.equal(s*e.price,Math.min(...rows.slice(intervalStart+1,e.at+1).map(b=>s*b[opp])));
  assert(e.hit.every(k=>{const b=rows[k];return k>from&&k<=e.at&&b[1]!==b[4]&&Math.max(s*(b[1]-e.line),s*(b[4]-e.line))>0}));
  if(rows[o.from][col]!==o.line){bad++;assert(anchorConflict&&lineStatus==='спорно');fixed+=rows[from][col]===e.line;}
 }
}
console.log(JSON.stringify({total,oldWrong:bad,fixed}));assert(bad>0&&fixed===bad);
