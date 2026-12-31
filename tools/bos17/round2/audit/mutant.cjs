'use strict'
const fs=require('node:fs'),path=require('node:path')
const source=fs.readFileSync(path.resolve(process.argv[2]||path.resolve(__dirname,'../sim.cjs')),'utf8')
const test=fs.readFileSync(path.join(__dirname,'regress.cjs'),'utf8')
const changes=[
 ['price equality counted', 'd*(x-u)>0', 'd*(x-u)>=0'],
 ['doji counted', 'size(k)>0&&(shut(k)||side(o[j+k]))','shut(k)||side(o[j+k])'],
 ['must close outside','shut(k)||side(o[j+k])','shut(k)'],
 ['entire body lost','shut(k)&&side(o[j+k])','shut(k)||side(o[j+k])'],
 ['first anchor shifted','bd[2]-bd[0]>2','bd[2]>2'],
 ['wrong min-two threshold','filter(shut).length>=2','filter(shut).length>=1'],
 ['majority too early','cl[1]<=2','cl[1]<2'],
 ['strong threshold','size(k)>=m*med','size(k)>m*med'],
 ['C1 included in historical median','size(-1-k)','size(-k)'],
 ['sixth bar dropped','{length:6}','{length:5}'],
 ['premature entry','i=j+lag+1','i=j+lag'],
 ['late signal accepted','e.when<=lag','e.when<lag'],
 ['no extra delay','lag+=delay','lag+=0'],
 ['horizon shifted','horizon=j+12','horizon=j+11'],
 ['optimistic gap through stop',"result(k,b.o[k],'stopGap')","result(k,stop,'stopGap')"],
 ['optimistic gap through goal',"result(k,goal,'goalGap')","result(k,b.o[k],'goalGap')"],
 ['ambiguous winner',"result(k,stop,'ambiguous',goal)","result(k,goal,'ambiguous',goal)"],
 ['flat rate fees','cost*(1+(best?x.best:x.price)/x.entry)','cost*2'],
 ['earliest setup first','x.orders[k].entryIndex-y.orders[k].entryIndex','0'],
 ['same exit bar permitted','q.entryIndex<=locked[k]','q.entryIndex<locked[k]'],
 ['direction reversed','x.direction-y.direction','y.direction-x.direction'],
 ['volume omitted','v[i]<0','v[i]<-2'],
]
function run(text){
 const m={exports:{}}
 new Function('module',text)(m)
 const local=id=>id==='SIM'?m.exports:require(id)
 const body=test.replace("const sim=require(process.argv[2]?path.resolve(process.argv[2]):path.resolve(__dirname,'../sim.cjs'))","const sim=require('SIM')")
 new Function('require','console',body)(local,{log(){}})
}
run(source)
const missed=[]
for(const [name,a,b] of changes){
 if(!source.includes(a))throw Error(name+' source changed')
 let rejected=false
 try{run(source.replaceAll(a,b))}catch(err){rejected=true}
 if(!rejected)missed.push(name)
 console.log(rejected?'rejected':'SILENT',name)
}
if(missed.length)throw Error('Silent cases: '+missed.join(', '))
