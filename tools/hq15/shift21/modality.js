'use strict'
const {inspectSet}=require('./cue_review.js')
const pattern=/(?<![\p{L}\p{N}_])(?:завжди|ніколи|бажано|скоріш(?:е)?|швидше|можливо|[івй]мовір[а-яіїєґ]*|точно|точністю|зазвичай|зачасту|напевно|напевне|можливий|шанси|впевнений|впевнено|в[іи]рогід[а-яіїєґ]*)(?![\p{L}\p{N}_])/giu
const vocabulary=new Set(["точно","впевнено","можливо","швидше","напевно","скоріш","завжди","зачасту","точністю","зазвичай","вирогідність","вірогідно","впевнений","вірогідністю","вірогідність","ніколи","можливий","шанси","бажано"])
function inspect(srt,table,read,digest){
 return inspectSet(srt,table,read,digest,pattern,vocabulary,'5bb5206bb31d32a58c8ceb6e66467c8764695467132ac6470b465e6e2a349057')
}
module.exports={inspect}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode]=process.argv.slice(2)
 const read=f=>fs.readFileSync(f,'utf8')
 const x=inspect(read(srt),read(path.join(__dirname,'modality.tsv')),
    f=>read(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 if(mode!==undefined&&mode!=='table'&&!/^[1-9]\d*$/.test(mode))throw Error('use [table|N]')
 process.stdout.write(mode==='table'?x.table:JSON.stringify(mode===undefined?x.stats:x.lookup(+mode),null,2)+'\n')
}
