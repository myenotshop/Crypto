'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),vm=require('node:vm');
const read=f=>fs.readFileSync(path.join(__dirname,f),'utf8');
function bridge($,isScanning,select){
 const desk=$('radarDesk'),host=$('radarPanel');
 $('radarOpen').onclick=()=>{
   if(isScanning())return alert('Завершается проход по рынку. Дождись его окончания и открой радар.');
   desk.showModal();
 };
 const pause=()=>host.dispatchEvent(new Event('enot-pause'));
 desk.addEventListener('close',pause);
 host.addEventListener('enot-close',()=>desk.close());
 host.addEventListener('enot-chart',e=>{
   if(!desk.open)return;
   const symbol=e.detail.symbol;
   if(!Workspace.validSymbol(symbol))return alert('График этого тикера пока недоступен в Штабе.');
   pause();desk.close();select(symbol);
 });
}
function integrate(base){
 if(crypto.createHash('sha256').update(base).digest('hex')!=='7a18bfc1d8f9c632e2e49ddb8d2124094223258bfa310f562fa46384ef059ee7')
   throw Error('Expected Enot_Flow.html from SCR-004-A1. Verify version before integrating.');
 const source=read('view.html');
 const css=source.split('<style>')[1].split('</style>')[0].replace(':root',':host').replace('body{',':host{');
 const content='<style>'+css+'</style><main>'+source.split('<main>')[1].split('</main>')[0]+'</main>';
 const dialog='<dialog id="radarDesk" aria-label="Радар объёма"><div id="radarPanel"></div></dialog>';
 const fn='('+bridge.toString()+')($,()=>activity.scanning(),selected=>{leaveFrame();mode="market";symbol=selected;tf="1m";pinned=false;$("find").value="";tab(false);load(true)});';
 const app='<script>\n((enotHost)=>{\n"use strict";\nenotHost.attachShadow({mode:"open"}).innerHTML='+JSON.stringify(content)+';\n'+read('radar.js')+'\n'+read('history.js')+'\n'+read('feed.js')+'\n'+read('focus.js')+'\n'+read('view.js')+'\n'+read('journal.js')+'\n})(document.getElementById("radarPanel"));\n</script>';
 const style=`
#radarOpen{color:#d7d0ff;background:#332c55;border:1px solid #615599;font-weight:600;flex-shrink:0}
#radarOpen:hover{background:#463b71}
#radarDesk{width:min(99vw,1500px);height:96dvh;max-width:100vw;max-height:100dvh;padding:0;overflow:hidden;border:1px solid #333b55;border-radius:14px;background:#0b1018}
#radarDesk::backdrop{background:#040610dc}
#radarPanel{display:block;height:100%;overflow:auto;overscroll-behavior:contain}
@media(max-width:750px){header strong{display:none}}
@media(max-width:530px){header{gap:4px;padding:0 5px;font-size:12px}header #radarOpen,header #plOpen,header #zone,header .group button,header #wOpen{padding:0 4px}#radarDesk{width:100vw;height:100dvh;border:0;border-radius:0}}
@media(max-width:370px){header .grow{display:none}header{gap:2px;justify-content:space-between;font-size:11px}header #refreshBtn{padding:0 2px}}
`;
 function put(part,replacement){
   if(base.split(part).length!==2)throw Error('HQ anchor '+part);
   base=base.replace(part,()=>replacement);
 }
 put('<title>Smart Money · Скринер</title>','<title>Енот · Штаб и радар</title>');
 put('</style>',style+'</style>');
 put('<span class="desk">Скринер</span>','<button id="radarOpen" title="Поиск объёма по всем парам USDT">Радар</button>');
 put('<script>const historyData',dialog+'\n<script>const historyData');
 put('busy:()=>pending,',"busy:()=>pending||$('radarDesk').open,");
 const anchor="$('refreshBtn').onclick=()=>load(true);";
 put(anchor,fn+'\n  '+anchor);
 put('</body>',app+'\n</body>');
 for(const match of base.matchAll(/<script>([\s\S]*?)<\/script>/g)) new vm.Script(match[1]);
 return base;
}
if(require.main===module){
 const [input,output='Enot-HQ-Scalp.html']=process.argv.slice(2);
 fs.writeFileSync(output,integrate(fs.readFileSync(input,'utf8')),{flag:'wx'});
}
module.exports={bridge,integrate};
