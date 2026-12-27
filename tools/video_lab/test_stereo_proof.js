const fs=require('node:fs'), vm=require('node:vm');
const assert=require('node:assert/strict');
const src=fs.readFileSync(__dirname+'/review.html','utf8').split('<script>')[1].split('</script>')[0];
new vm.Script(src);
const part=(a,b)=>{let i=src.indexOf(a),j=src.indexOf(b,i);assert(i>=0&&j>i);return src.slice(i,j)};
const body=part('function union(','const finite=')+part('const kinds=','function rangesText(')+part('function record(','function refresh(')+part('let sourceKey=', 'function wire(');
const test=`
const audioDir='speech/',startPTS=0,endPTS=2,side='A',finite=Number.isFinite,domain=[[0,2]],separate=[[0.4,1.6]],audioBase=domain;
const n={},el=x=>n[x]??={}, document={hidden:false}, put=()=>{},changed=()=>{};
const a={currentSrc:'mix',src:'mix',paused:false,playbackRate:1,readyState:4,volume:1,pause:()=>{}};
const s={sound:{origin_pts_s:0}},numbers=()=>[],f=[],cues=[],screenTime=()=>[];
function play(track,x,y) {
 el("channel").value=track;el("channel").onchange();
 a.currentSrc=a.src;
 for(let j=x;j<=y;j++){a.currentTime=j/10;listen(100*j)}
 sample=null;
}
play('sound',0,20);
assert.deepEqual(page().played,[[0,.4],[1.6,2]]);
play('left',0,20);
assert.deepEqual(audibleProof(page()),[[0,.4],[1.6,2]]);
pass=2;play('right',0,20);assert.deepEqual(audibleProof(page()),[]);
pass=1;play('right',5,14);assert.deepEqual(audibleProof(page()),[[0,.4],[.5,1.4],[1.6,2]]);
const log={version:3,person,pass,book};
page().heard=[[0,2]];assert.equal(validBook(log),false);
play('right',0,20);assert.equal(validBook(log),true);
page().played=[[0,2]];assert.equal(validBook(log),false);
console.log("Stereo coverage, partial overlap, round isolation and restore validation passed");
`;
new Function('assert',test.replace("function play(",body+"function play("))(assert);
