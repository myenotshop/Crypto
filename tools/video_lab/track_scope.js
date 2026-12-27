// Only for our synthetic page. No browser or real playback.
const fs=require("node:fs"), vm=require("node:vm"), assert=require("node:assert/strict");
const html=fs.readFileSync(process.argv[2],"utf8");
const data=html.split('application/json">')[1].split('</script>')[0];
const code=html.split("<script>")[1].split("</script>")[0];
function context(side,search){
 const nodes={};
 function node(){
  return {textContent:"",value:"",style:{},dataset:{},paused:true,children:[],
   append(...xs){this.children.push(...xs)},addEventListener(){},querySelector(){return null},querySelectorAll(){return []},
   replaceChildren(){},getContext(){return {}},setAttribute(){},removeAttribute(){},load(){},pause(){}};
 }
 const get=id=>nodes[id]??=node();
 get("data").textContent=data;
 const window={addEventListener(){}};
 return vm.createContext({document:{getElementById:get,createElement:node,querySelector:node,
   querySelectorAll:()=>[],addEventListener(){}},window,location:{pathname:"/ready/"+side+"/index.html",search},
   Blob,URLSearchParams,TextEncoder,TextDecoder,crypto:require("node:crypto").webcrypto,
   setTimeout(){},setInterval(){},requestAnimationFrame(){},console});
}
const auto=context("A","");
vm.runInContext(code,auto);
assert.equal(vm.runInContext("audioScope.selected",auto),2);
assert.match(JSON.stringify(auto.document.getElementById("audioMenu").children),/ukr.*Voice <b>.*целость не подтверждена/);
const pair={};
for(const side of "AB"){
 const ctx=context(side,"?audio=1");
 vm.runInContext(code,ctx);
 // Isolate the export path with a simulated complete WAV and confirmed note.
 pair[side]=JSON.parse(vm.runInContext(`
  notes.push({id:crypto.randomUUID(),from:0,to:1,ref:null,text:"test"});
  verifiedRevision=revision;
  book[1]=blank();book[1].heard=domain;
  declaration()`,ctx));
 assert.deepEqual(pair[side].gaps.sound,[]);
 assert.deepEqual(pair[side].audioScope,{selected:1,pending:[2]});
}
const cmp=context("A","");
cmp.pair=pair;
vm.runInContext(fs.readFileSync(__dirname+"/compare.html","utf8").split("<script>")[1].split("</script>")[0],cmp);
vm.runInContext("inspectPair(pair);display({pair,links:[],first:[1,1]})",cmp);
assert.match(cmp.document.getElementById("summary").textContent,/Без разбора в этой паре · №2/);
pair.B.audioScope.pending=[3];
assert.throws(()=>vm.runInContext("inspectPair(pair)",cmp));
