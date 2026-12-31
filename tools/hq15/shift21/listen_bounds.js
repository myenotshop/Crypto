'use strict'
// Time-only view of the existing second-reading spans. No reader answers as input.
const pin='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c'
const test=(v,k)=>{if(!v)throw Error(k)}
const ms=t=>t.split(/[:,]/).map(Number).reduce((v,n,i)=>v*(i===3?1000:60)+n,0)
function timeline(srt){
 const cues=[null]
 for(const block of srt.trimEnd().split('\n\n')){
    const [id,t]=block.split('\n'),[a,b]=t.split(' --> ').map(ms)
    test(+id===cues.length&&Number.isSafeInteger(a)&&Number.isSafeInteger(b)&&a>=0&&b>a,'cue')
    cues.push({a,b})
 }
 test(cues.length===2325&&cues[2324].b*16+50923===109763243,'length')
 return cues
}
function bounds(srt,digest){
 test(digest(srt)===pin,'SRT version')
 const c=timeline(srt)
 const choices=[[1642,1649],[2017,2022],[2117,2128],[2149,2152]]
 const output=['first\tlast\tstart_s\tend_s_exclusive\tfirst_sample\tend_sample_exclusive']
 for(const [first,last]of choices){
    const a=c[first].a,b=c[last].b,prev=c[first-1].b,next=c[last+1].a
    test(prev<a&&b<next,'edge')
    const l=a-Math.min(500,Math.floor((a-prev)/2))
    const r=b+Math.min(500,Math.floor((next-b)/2))
    const covered=[]
    for(let n=1;n<c.length;n++){
       if(c[n].b<=l||c[n].a>=r)continue
       test(l<=c[n].a&&c[n].b<=r,'cropped')
       covered.push(n)
    }
    test(covered.length===last-first+1&&covered[0]===first&&covered.at(-1)===last,'neighbors')
    output.push([first,last,(l/1000).toFixed(3),(r/1000).toFixed(3),l*16,r*16].join('\t'))
 }
 return output.join('\n')+'\n'
}
module.exports={bounds,timeline}
if(require.main===module){
 const fs=require('node:fs'),crypto=require('node:crypto')
 process.stdout.write(bounds(fs.readFileSync(process.argv[2],'utf8'),
   s=>crypto.createHash('sha256').update(s).digest('hex')))
}
