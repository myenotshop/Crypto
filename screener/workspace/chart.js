// Local canvas renderer. All input timestamps are UTC candle openings in ms.
window.createChart = function createChart(container, onHover) {
  const canvas=document.createElement('canvas'), g=canvas.getContext('2d');
  canvas.style.cssText='display:block;width:100%;height:100%;touch-action:none;cursor:crosshair';
  canvas.setAttribute('role','img');
  canvas.setAttribute('aria-label','Свечной график с объёмом в USDT');
  container.append(canvas);
  let width=0,height=0,bars=[],digits=2,tf,amount=0,offset=0,cursor=null,drag=null;
  const clamp=(v,lo,hi)=>Math.min(hi,Math.max(lo,v));
  const format=v=>v.toFixed(digits);
  const date=t=>Workspace.stamp(t,true);
  const grid='#1d2331',muted='#98a2b8';
  function line(x,y,x2,y2,color){
    g.strokeStyle=color;g.beginPath();g.moveTo(x,y);g.lineTo(x2,y2);g.stroke();
  }
  function text(s,x,y,c=muted,align='left'){
    g.fillStyle=c;g.textAlign=align;g.fillText(s,x,y);
  }
  function tag(s,x,y,w,c){
    g.fillStyle=c;g.fillRect(x,y-11,w,22);
    text(s,x+w/2,y,'#ffffff','center');
  }
  function resize(){
    width=container.clientWidth;height=container.clientHeight;
    const ratio=window.devicePixelRatio||1;
    canvas.width=Math.round(width*ratio);canvas.height=Math.round(height*ratio);
    g.setTransform(ratio,0,0,ratio,0,0);
    draw();
  }
  function plotWidth(){return width-Math.max(68,format(bars.at(-1)?.c||0).length*7+15)}
  function visible(){return Math.min(bars.length,amount||Math.max(34,Math.floor(plotWidth()/7.4)))}
  function draw(){
    if(width<150||height<90||!bars.length)return;
    g.clearRect(0,0,width,height);
    g.font='11px "Segoe UI",Arial,sans-serif';g.textBaseline='middle';
    const w=plotWidth(),h=height-27,base=Math.floor(h*.79);
    const n=visible(),dx=w/(n+2),bw=Math.max(1,Math.floor(dx*.7));
    offset=clamp(offset,0,bars.length-n);
    const end=bars.length-offset,view=bars.slice(end-n,end);
    const high=Math.max(...view.map(b=>b.h)),low=Math.min(...view.map(b=>b.l)),maxV=Math.max(1,...view.map(b=>b.v));
    const span=Math.max(high-low,Math.pow(10,-digits)*4),top=high+span*.09,bottom=low-span*.07;
    const x=i=>Math.round((i+1)*dx)+.5,y=v=>Math.round(base*(top-v)/(top-bottom))+.5;
    const inc=(top-bottom)/Math.max(2,Math.floor(base/59)),unit=10**Math.floor(Math.log10(inc));
    const step=Math.max(10**(-digits),[1,1.5,2,2.5,3,4,5,6,8,10].find(m=>m*unit>=inc)*unit);
    for(let v=Math.ceil(bottom/step)*step;v<top;v+=step){
      const yy=y(v);
      if(yy<10)continue;
      line(0,yy,w,yy,grid);text(format(v),w+8,yy);
    }
    const stride=[1,2,3,4,6,8,12,16,24,32,48,72,96,144,192,288,360].find(i=>i*dx>74)||360;
    const interval={'1m':60000,'5m':300000,'15m':900000,'1h':3600000,'4h':14400000}[tf];
    view.forEach((b,i)=>{
      const xx=x(i),d=date(b.t);
      if((b.t/interval)%stride===0&&xx>=24&&xx<w-22){
        line(xx,0,xx,h,grid);
        const day=d.slice(8,10)+'.'+d.slice(5,7);
        text(d.slice(11,16)==='00:00'||interval*stride>=86400000?day:d.slice(11,16),xx,h+14,muted,'center');
      }
    });
    line(w+.5,0,w+.5,h,'#272e40');line(0,h+.5,width,h+.5,'#272e40');
    line(0,base+.5,w,base+.5,grid);
    view.forEach((b,i)=>{
      const xx=x(i),left=Math.round(xx-bw/2),c=b.c>=b.o?'#22c497':'#f05b76';
      line(xx,y(b.h),xx,y(b.l),c);
      g.fillStyle=c;g.fillRect(left,Math.floor(y(Math.max(b.c,b.o))),bw,Math.max(1,Math.abs(y(b.o)-y(b.c))));
      const vh=Math.max(b.v?1:0,Math.round((h-base-12)*b.v/maxV));
      g.fillStyle=c+'75';g.fillRect(left,h-vh,bw,vh);
    });
    const last=view.at(-1),ly=y(last.c);
    if(!offset){
      const c=last.c>=last.o?'#17896e':'#c54560';
      g.setLineDash([4,4]);line(0,ly,w,ly,c);g.setLineDash([]);
      tag(format(last.c),w,ly,width-w,c);
    }
    if(cursor&&cursor.x<=w&&cursor.y<h){
      const i=clamp(Math.round(cursor.x/dx)-1,0,n-1),xx=x(i),yy=cursor.y;
      g.setLineDash([4,4]);line(xx,0,xx,h,'#758099');line(0,yy,w,yy,'#758099');g.setLineDash([]);
      tag(date(view[i].t).slice(0,16).replace('T',' '),clamp(xx-55,0,w-110),h+14,110,'#37415a');
      if(yy<base)tag(format(top-yy/base*(top-bottom)),w,clamp(yy,12,base),width-w,'#37415a');
      onHover(view[i]);
    }else onHover(null);
  }
  function reset(){amount=0;offset=0;cursor=drag=null;draw()}
  function zoom(factor){
    if(!bars.length)return;
    amount=clamp(Math.round(visible()/factor),Math.min(16,bars.length),bars.length);
    cursor=null;draw();
  }
  canvas.onwheel=e=>{e.preventDefault();zoom(e.deltaY<0?1.2:1/1.2)};
  canvas.onpointerdown=e=>{
    canvas.setPointerCapture(e.pointerId);
    drag={x:e.offsetX,start:offset};cursor={x:e.offsetX,y:e.offsetY};draw();
  };
  canvas.onpointermove=e=>{
    if(drag)offset=drag.start+Math.round((e.offsetX-drag.x)*(visible()+2)/plotWidth());
    cursor={x:e.offsetX,y:e.offsetY};draw();
  };
  canvas.onpointerup=()=>{drag=null};
  canvas.onpointercancel=canvas.onpointerleave=()=>{drag=cursor=null;draw()};
  canvas.ondblclick=reset;
  const observer=new ResizeObserver(resize);observer.observe(container);
  return {setData(data,period,decimals){bars=data;tf=period;digits=decimals;reset()},
    zoom,reset,destroy(){observer.disconnect();canvas.remove()}};
};
