'use strict';
// Рисунок урока 1 поверх свечей, вид как на рисунках 02.5: кружки точек, линии CONF и BOS с подписью, ход и откат ломаной.
// Подпись ищет свободное место: не на свечах, не на линиях и не на другой подписи. Места нет — подпись скрыта и посчитана.
const Lesson1View=(()=>{
const UP='#65e2bf',DOWN='#ff9988',BOS='#facc80',FAKE='#a2b0c7',FONT='700 12px system-ui,sans-serif',SMALL='600 11px system-ui,sans-serif';
function create(chart,series,hidden=()=>{}){
 let data=null,last={labels:[],hidden:0},request=()=>{};
 const X=i=>chart.timeScale().logicalToCoordinate(i),Y=p=>series.priceToCoordinate(p);
 const hit=(a,b)=>a.x<b.x+b.w&&b.x<a.x+a.w&&a.y<b.y+b.h&&b.y<a.y+a.h;
 function paint(c,size){
  last={labels:[],hidden:0,points:0};
  if(!data)return;
  const {rows,points,lines,fakes,path,swings,chosen}=data,wide=Math.max(1,X(1)-X(0)),half=wide/2,W=size.width,H=size.height*.84;
  const from=Math.max(0,Math.floor(chart.timeScale().coordinateToLogical(0)??0)),to=Math.min(rows.length-1,Math.ceil(chart.timeScale().coordinateToLogical(W)??0));
  const bars=[];for(let i=from;i<=to;i++)bars.push({x:X(i)-half,w:wide,y:Y(rows[i][2])-1,h:Y(rows[i][3])-Y(rows[i][2])+2});
  last.bars=bars;
  const taken=[],rails=lines.map(l=>({x:X(l.from),w:X(l.to)-X(l.from),y:Y(l.price)-1,h:2}));
  const stroke=(color,width,dash,...p)=>{c.beginPath();c.strokeStyle=color;c.lineWidth=width;c.setLineDash(dash);p.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.stroke();c.setLineDash([])};
  const dot=(x,y,r,color)=>{c.beginPath();c.arc(x,y,r,0,7);c.fillStyle=color;c.fill()};
  c.globalAlpha=.45;
  path.forEach((p,n)=>{const a=path[n-1];if(a&&a.k<p.k&&p.k>=from&&a.k<=to)stroke(p.price>a.price?UP:DOWN,1.5,[],[X(a.k),Y(a.price)],[X(p.k),Y(p.price)])});
  c.globalAlpha=1;
  for(const s of swings)if(s.k>=from&&s.k<=to)dot(X(s.k),Y(rows[s.k][s.high?2:3])+(s.high?-4:4),1.7,FAKE);
  for(const l of lines)if(l.to>=from&&l.from<=to)stroke(l.color,l.name==='BOS'?2:1.4,[],[X(l.from),Y(l.price)],[X(l.to),Y(l.price)]);
  for(const f of fakes)if(f.k>=from&&f.from<=to)stroke(FAKE,1,[2,3],[X(f.from),Y(f.line)],[X(f.k),Y(f.line)]);
  for(const p of points)if(p.i>=from&&p.i<=to){last.points++;dot(X(p.i),Y(p.p),4.5,p.color);taken.push({x:X(p.i)-5,y:Y(p.p)-5,w:10,h:10})}
  const names=[],near=(a,b)=>hit({x:a.x-6,y:a.y-9,w:a.w+12,h:a.h+18},b);
  const free=b=>b.x>=2&&b.x+b.w<=W-2&&b.y>=2&&b.y+b.h<=H&&![...bars,...taken,...rails].some(o=>hit(b,o));
  // spots: места по порядку предпочтения, каждое — левый верхний угол подписи.
  const write=(text,font,color,spots,x,line=null)=>{
   if(x<0||x>W)return;                                        // сама метка за краем экрана
   c.font=font;const w=Math.ceil(c.measureText(text).width),h=13;
   for(const [sx,sy] of spots(w,h)){const b={x:sx,y:sy,w,h};if(!free(b)||line!==null&&names.some(n=>near(n,b)))continue;
    c.fillStyle=color;c.textBaseline='top';c.textAlign='left';c.fillText(text,sx,sy);taken.push(b);if(line===null)names.push(b);last.labels.push({text,line,...b});return}
   last.hidden++;
  };
  const away=(x,y,up)=>(w,h)=>{const out=[];for(let d=7;d<=61;d+=6)for(const s of [0,-.4,.4])out.push([x-w/2+s*w,up?y-d-h:y+d]);return out};
  // Сначала точки, потом события, потом ложные пробои.
  for(const p of points)if(p.i>=from&&p.i<=to)write(p.tag,FONT,p.color,away(X(p.i),Y(p.p),!p.low),X(p.i));
  for(const l of lines)if(l.to>=from&&l.from<=to){
   const y=Y(l.price),a=Math.max(X(l.from),0),b=Math.min(X(l.to),W);
   // Подпись стоит только у своей линии, не дальше 24 точек: вдали её примут за другую метку.
   write(l.name,FONT,l.color,(w,h)=>{const out=[];
    for(let d=3;d<=24;d+=7)for(let x=b-w-3;x>=a-w/2;x-=6)out.push([x,y-h-d],[x,y+d+1]);
    for(let d=0;d<=24;d+=6)out.push([b+4,y-h/2-d],[b+4,y-h/2+d]);
    return out},b,y);
  }
  for(const f of fakes)if(f.k>=from&&f.k<=to){
   // Рядом со своей линией, чтобы не приняли за подпись точки.
   const x=X(f.k),y=Y(f.line),up=f.side>0,e=Y(rows[f.k][up?2:3]);
   // Крестик на конце тени: видно, какая свеча дала ложный пробой.
   stroke(FAKE,1.5,[],[x-3,e-3],[x+3,e+3]);stroke(FAKE,1.5,[],[x-3,e+3],[x+3,e-3]);
   write('Fake '+f.name,SMALL,FAKE,(w,h)=>{const out=[];
    for(let d=2;d<=24;d+=6)for(const v of [up?y-h-d:y+d,up?y+d:y-h-d])for(const g of [5,12,20])out.push([x-half-g-w,v],[x+half+g,v]);
    return out},x,y);
  }
  if(chosen){c.beginPath();c.arc(X(chosen.i),Y(chosen.p),8,0,7);c.strokeStyle='#ffffff';c.lineWidth=2;c.stroke();
   stroke('#8db6ff',1,[2,3],[X(chosen.confirm),0],[X(chosen.confirm),H]);
   write('✓',FONT,'#8db6ff',()=>[[X(chosen.confirm)+4,4],[X(chosen.confirm)-14,4],[X(chosen.confirm)+4,20]],X(chosen.confirm));}
 }
 series.attachPrimitive({
  attached(p){request=p.requestUpdate},updateAllViews(){},
  paneViews:()=>[{zOrder:()=>'top',renderer:()=>({draw:t=>t.useMediaCoordinateSpace(s=>{paint(s.context,s.mediaSize);hidden(last.hidden,!data||last.points>0)})})}]
 });
 return {set(d){data=d;request()},last:()=>last,UP,DOWN,BOS};
}
return {create};
})();
