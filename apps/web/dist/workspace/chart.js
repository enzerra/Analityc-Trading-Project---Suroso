const $=id=>document.getElementById(id),all=selector=>[...document.querySelectorAll(selector)];
const chartInk='var(--plot-line,#171719)',green='var(--plot-up,#008774)',red='var(--plot-down,#d14a52)',muted='var(--plot-axis,#626265)';
const formatNumbers=new Map();
const num=(v,n=2)=>{
 if(!formatNumbers.has(n))formatNumbers.set(n,new Intl.NumberFormat('en-US',{minimumFractionDigits:n,maximumFractionDigits:n}));
 return formatNumbers.get(n).format(v)
};
const pct=(v,n=2)=>v===null?'N/A':num(v,n)+'%';
const shapeScore=v=>num(v,1)+'/100';
const signed=v=>v===null?'N/A':(v>0?'+':'')+pct(v);
const cls=v=>v>0?'up':v<0?'down':'';
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const esc=v=>String(v).replace(/[<>&"']/g,c=>'&#'+c.charCodeAt(0)+';');
const formatDates=Object.fromEntries(Object.entries({
 full:{day:'numeric',month:'short',year:'numeric'},short:{month:'short',day:'numeric'},
 month:{month:'short'},year:{month:'short',year:'numeric'}
}).map(([type,options])=>[type,new Intl.DateTimeFormat('en-US',{timeZone:'UTC',...options})]));
const fmt=(date,type='full')=>formatDates[type].format(new Date(date));
function poly(pts,c,width=2,extra=''){
 return '<polyline fill="none" stroke="'+c+'" stroke-width="'+width+'" stroke-linejoin="round" stroke-linecap="round" points="'+pts.join(' ')+'" '+extra+'/>';
}
function gridLine(a,b){
 return poly([a,b],'var(--plot-grid)',1,'class="plotGrid"');
}
function txt(x,y,text,anchor='start',color=muted){
 return '<text x="'+x+'" y="'+y+'" font-size="12" fill="'+color+'" text-anchor="'+anchor+'">'+esc(text)+'</text>'
}
function circle(x,y,r,c,extra=''){
 return '<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+c+'" '+extra+'/>'
}
function rect(x,y,w,h,c,attr=''){
 return '<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="'+c+'" '+attr+'/>'
}
function spark(values){
 const ys=normalize(values)||values.map(()=>.5),col=values.at(-1)>=values[0]?green:red;
 const pts=ys.map((v,i)=>[i*96/(ys.length-1),25-v*22]);
 return '<svg viewBox="0 0 96 28" aria-hidden="true">'+poly(pts,col,1.65)+'</svg>'
}
function picture(kind,dir,small=false,custom=null){
 const points=custom||templatePoints(kind,dir);
 const values=normalize(points.map(p=>p[1]));
 if(!values)return '';
 const w=300,h=small?88:132,n=values.length,low=small?73:104,span=small?52:75;
 const end=dir==='up'&&values.at(-1)>.78?10:dir==='down'&&values.at(-1)<.22?-10:0;
 const pts=values.map((v,i)=>[29+201*points[i][0]/points.at(-1)[0],low-span*v+end]);
 const c=dir==='up'?green:red;
 const target=[271,clamp(pts.at(-1)[1]+(dir==='up'?-41:41),8,h-8)];
 const id='pattern'+Math.random().toString(36).slice(2);
 let s='<svg class="preview" viewBox="0 0 300 '+h+'" aria-label="'+(dir==='up'?'Bullish':'Bearish')+' pattern"><defs><pattern width="13" height="13" patternUnits="userSpaceOnUse" id="'+id+'">'+circle(3,3,.8,'var(--plot-dot,#d5d5d7)')+'</pattern></defs>';
 s+=rect(0,0,w,h,'var(--plot-highlight,#fafafa)')+rect(0,0,w,h,'url(#'+id+')');
 if(kind==='double'||kind==='head')s+=poly([[10,pts[kind==='double'?Math.floor(n/2):2][1]],[288,pts[kind==='double'?Math.floor(n/2):2][1]]],'var(--plot-dash,#a8a8ab)',1.2,'stroke-dasharray="4 4"');
 s+=poly(pts,chartInk,small?3:2.5)+poly([pts.at(-1),target],c,2.5,'stroke-dasharray="5 5"');
 const [x,y]=target,d=dir==='up'?1:-1;
 s+=poly([[x-10,y+d],[x,y],[x-2,y+d*10]],c,2.3);
 if(n<18)pts.forEach(([x,y])=>s+=circle(x,y,small?4.7:4.1,'var(--paper)','stroke="'+chartInk+'" stroke-width="2.4"'));
 return s+'</svg>';
}
function average(data,len,ema){
 let total=0,prev;
 return data.map((r,i)=>{
  total+=r.price-(i>=len?data[i-len].price:0);
  if(i<len-1)return null;
  prev=prev!=null&&ema?prev+(r.price-prev)*2/(len+1):total/len;return prev
 });
}
const studies=[['SMA 20',20,false,'var(--plot-sma,#d88a16)'],['SMA 50',50,false,'var(--plot-sma-long,#8b53df)'],['EMA 12',12,true,'var(--plot-ema,#14a78f)']];
// The same wick/body geometry is used on the USD chart, normalized comparison and replay.
const candleUp='var(--plot-up,#008774)',candleDown='var(--plot-down,#d14a52)';
const candleColor=row=>row.price>=row.open?candleUp:candleDown;
function candleSeries(series,x,y,step){
 const width=clamp(step*.66,.6,25),stroke=step<2?Math.max(.65,step*.7):clamp(step*.096,.65,1.9);
 let plot=`<g class="candlesticks" stroke-width="max(var(--wick-floor, 0px), ${stroke}px)">`;
 if(step<2){
  // Batch dense daily bars by color without changing the underlying day indices.
  const paths={};
  series.forEach((r,i)=>{
   const color=candleColor(r),a=x(i).toFixed(2);
   paths[color]=(paths[color]||'')+'M'+a+' '+y(r.high).toFixed(2)+'V'+y(r.low).toFixed(2);
  });
  for(const [c,d] of Object.entries(paths))plot+=`<path d="${d}" stroke="${c}" fill="none"/>`;
 }else{
  series.forEach((r,i)=>{
   const c=candleColor(r),xx=x(i),top=y(Math.max(r.price,r.open)),height=Math.abs(y(r.price)-y(r.open));
   plot+=`<path d="M${xx} ${y(r.high)}V${y(r.low)}" stroke="${c}"/>`+
    rect(xx-width/2,top-Math.max(0,1.5-height)/2,width,Math.max(1.5,height),c,'class="candle"');
  });
 }
 return plot+'</g>';
}
function confirmationBand(x,step,top,bottom){
 const width=clamp(step,7,34);
 return rect(x-width/2,top,width,bottom-top,'var(--plot-band,#e3e3e4)','class="confirmBand"');
}
function candleHeading(row,previous){
 const color=row.price>=row.open?'var(--green)':'var(--red)';
 const prev=row.previousClose??previous?.price;
 const change=prev?(row.price-prev)*100/prev:null;
 const delta=change===null?'':`<span class="priceDelta ${cls(change)}" title="Change since previous close">${signed(change)}</span>`;
 return `<span class="sub">${fmt(row.date)}</span><span class="ohlc" style="color:${color}">${[['O',row.open],['H',row.high],['L',row.low],['C',row.price]].map(([l,p])=>`<span><i>${l}</i>${num(p)}</span>`).join('')}</span>${delta}`
}
function shapeOverlay(target,values,start,end,x,y){
 const levels=normalize(target.map(p=>p[1]));
 if(!levels)return '';
 const lo=Math.min(...values),span=Math.max(...values)-lo;
 const t0=target[0][0],duration=target.at(-1)[0]-t0;
 const reference=target.map(([t],i)=>[x(start+(t-t0)*(end-start)/duration),y(lo+levels[i]*span)]);
 let s=poly(reference,'var(--paper)',4.6,'opacity=".9"')+poly(reference,chartInk,2.25,'stroke-dasharray="5 4"');
 if(reference.length<=40)for(const [a,b] of reference)s+=circle(a,b,3.3,'var(--paper)','stroke="'+chartInk+'" stroke-width="2"');
 return '<g class="templateTrace">'+s+'</g>';
}
function chartNavigator(data,first,last,visible){
 const nav=$('navigator'),input=$('chartWindow');
 nav.hidden=!visible;
 if(!visible)return;
 const svg=nav.querySelector('svg'),n=data.length;
 const filter=value('filter')+matchYear;
 if(nav.series!==data||nav.run!==current||nav.filter!==filter){
  nav.series=data;nav.run=current;nav.filter=filter;
  const values=normalize(data.map(r=>r.price))||data.map(()=>.5);
  const pts=values.map((p,i)=>[(i*1000/(n-1)).toFixed(2),(31-p*27).toFixed(2)]);
  svg.setAttribute('viewBox','0 0 1000 35');
  const marks=filtered().map(m=>{
   const x=m.end*1000/(n-1),color=m.dir==='up'?green:red;
   return rect(x-1.5,m.dir==='up'?28:0,3,7,color,'opacity=".8"')
  }).join('');
  svg.innerHTML='<polygon points="0,35 '+pts.join(' ')+' 1000,35" fill="var(--plot-band,#eeeeef)"/>'+poly(pts,'var(--plot-dash,#909094)',1,'vector-effect="non-scaling-stroke"')+marks;
 }
 const size=last-first+1;
 input.max=n-size;
 input.value=first;
 input.setAttribute('aria-valuetext',fmt(data[first].date)+' to '+fmt(data[last].date));
 input.style.setProperty('--window',100*size/n+'%');
}
class Chart {
 constructor(id,work){
  this.box=$(id);this.work=work;this.svg=this.box.querySelector('svg');this.tip=this.box.querySelector('.tip');
  this.motion=0;this.overlay=true;
  this.first=0;this.last=0;this.style='area';this.studies=new Set();this.drag=null;
  this.svg.onpointermove=e=>this.hover(e);
  this.svg.onpointerleave=()=>{this.hideTip();this.drawings?.leavePlot()};
  this.svg.onpointerdown=e=>this.down(e);
  this.svg.onlostpointercapture=e=>{
   this.drawings?.cancelPointer(e);
   if(this.drag){this.drag=null;this.draw()}
  };
  this.svg.addEventListener('wheel',e=>{
   if(!this.work||compareShape||!this.m||!(e.ctrlKey||e.shiftKey||this.box.closest('.expanded')))return;
   e.preventDefault();this.zoom(e.deltaY>0?1.23:.81,this.m.index(this.pos(e)[0]));
  },{passive:false});
  new ResizeObserver(()=>this.draw()).observe(this.box)
 }
 pos(e){const b=this.svg.getBoundingClientRect();return [e.clientX-b.left,e.clientY-b.top]}
 get data(){return this.work?rows:dataset}
 refreshSpot(){
  if(selected||this.last!==rows.length-1||this.drag||this.svg.matches(':active'))return;
  if(this.m?.preview===spot.bars&&this.m?.delayed===spot.delayed)return;
  const cursor=this.pointer;
  this.draw();
  if(cursor&&this.svg.matches(':hover'))this.hover(cursor);
 }
 windowSize(){
  const w=this.svg.clientWidth||Math.max(320,innerWidth-600);
  return w<480?40:w<800?64:84;
 }
 // Cancel ongoing motion on pan, keyboard navigation, new data or manual zoom.
 focus(first,last){
  const start=this.first,end=this.last;
  if(compareShape||matchMedia('(prefers-reduced-motion: reduce)').matches||!this.svg.clientWidth||end-start>360){
   this.set(first,last);
   if(!compareShape&&!matchMedia('(prefers-reduced-motion: reduce)').matches)
    this.svg.animate([{opacity:.42,transform:'scale(.97)'},{opacity:1,transform:'scale(1)'}],{duration:240,easing:'ease-out'});
   return;
  }
  cancelAnimationFrame(this.motion);
  const t0=performance.now(),match=selected;
  const zoom=t=>{
   if(selected!==match||compareShape){this.set(first,last);return}
   const k=1-(1-clamp((t-t0)/325,0,1))**3;
   this.first=Math.round(start+(first-start)*k);
   this.last=Math.round(end+(last-end)*k);
   this.draw();
   if(k<1)this.motion=requestAnimationFrame(zoom);
  };
  this.motion=requestAnimationFrame(zoom);
 }
 set(first,last){
  cancelAnimationFrame(this.motion);
  const end=this.data.length-1,d=clamp(last-first,Math.min(5,end),end);
  this.first=clamp(first,0,end-d);this.last=this.first+d;this.draw()
 }
 zoom(factor,mid=(this.first+this.last)/2){
  const d=this.last-this.first,newSize=clamp(Math.round(d*factor),5,this.data.length-1);
  const start=Math.round(mid-(mid-this.first)*newSize/d);
  this.set(start,start+newSize);
 }
 hideTip(){
  this.pointer=null;
  if(this.work&&this.m?.bars&&!this.m.relative){
   const {data,last}=this.m;
   $('plotName').innerHTML=candleHeading(data[last],data[last-1]);
  }
  this.tip.hidden=true;const v=this.svg.querySelector('.cursor');if(v)v.replaceChildren()
 }
 down(e){
  if(!this.m||e.button!==0||!this.work||compareShape)return;
  cancelAnimationFrame(this.motion);
  if(this.drawings?.down(e))return;
  const {index,price,x,y,map}=this.m,[a,b]=this.pos(e);
  const idx=index(a);
  if(custom()&&!selected&&tool!=='pan'){
   if(a<0||a>this.m.right||b<0||b>this.m.bottom)return;
   if(idx>=rows.length)return toast('Place pattern points on closed backtest candles.');
   const draft=activeDraft();
   if(tool==='predict'){prediction(idx,price(b));return}
   const k=draft.points.findIndex(([i,p])=>Math.hypot(x(i)-a,y(p)-b)<11);
   if(k<0){addPoint(idx,price(b));return}
   remember();this.drag={type:'point',k,map};
  }else{
   if(this.markers){
    const found=this.markers.filter(m=>Math.abs(a-m.x)<10&&Math.abs(b-m.y)<14).sort((m,n)=>Math.hypot(a-m.x,b-m.y)-Math.hypot(a-n.x,b-n.y))[0];
    if(found){selectMatch(found.m);return}
   }
   this.drag={type:'pan',a,first:this.first,last:this.last,dx:x(1)-x(0)};
  }
  this.hideTip();this.svg.setPointerCapture(e.pointerId)
 }
 hover(e){
  if(!this.m)return;
  if(this.drawings?.move(e))return;
  const [a,b]=this.pos(e),{x,y,index,price,bottom,right}=this.m;
  const i=index(a),r=this.m.data[i];if(!r)return;
  if(this.drag){
   const g=this.drag;
   if(g.type==='pan'){
    const offset=Math.round((a-g.a)/g.dx);this.set(g.first-offset,g.last-offset);
   }else movePoint(g.k,i,price(b));
   return
  }
  if(b<0||b>bottom||a>right){this.hideTip();return}
  this.pointer=e;
  const xx=x(i),yy=y(r.price),cursorY=this.work?b:yy;
  const pointer=this.svg.querySelector('.cursor');
  const dash='stroke-dasharray="4 4"';
  pointer.innerHTML=poly([[xx,4],[xx,bottom]],'var(--crosshair)',1,dash)+poly([[1,cursorY],[right,cursorY]],'var(--crosshair)',1,dash)+circle(xx,yy,4.5,chartInk,'stroke="var(--paper)" stroke-width="2"');
  const sketching=this.work&&custom()&&!selected&&tool!=='pan';
  if(sketching){
   const {points}=activeDraft(),last=points.at(-1),aim=tool==='predict';
   const valid=i<rows.length&&(!last||i>last[0])&&(!aim||points.length>=3&&(side==='up'?price(b)>last[1]:price(b)<last[1]));
   const color=aim?(side==='up'?green:red):'var(--plot-line,#18181b)';
   const line=last&&valid?poly([[x(last[0]),y(last[1])],[xx,b]],color,1.8,dash):'';
   const mark=valid?circle(xx,b,5,'var(--paper)','stroke="'+color+'" stroke-width="2"'):'';
   pointer.insertAdjacentHTML('beforeend','<g clip-path="url(#maskworkPlot)">'+line+mark+'</g>');
  }
  const dateX=clamp(xx,53,right-52);
  const {relative,bars,map}=this.m;
  if(bars&&!relative)$('plotName').innerHTML=candleHeading(r,this.m.data[i-1]);
  const axisText=relative?num(clamp((price(b)-map.min)/map.span,0,1),3):num(this.work?price(b):r.price);
  const labelY=clamp(cursorY,11,bottom-10);
  pointer.insertAdjacentHTML('beforeend',
   rect(dateX-51,bottom+5,102,23,'var(--plot-line,#1b1b1c)','rx="4"')+txt(dateX,bottom+21,fmt(r.date),'middle','var(--paper)')+
   rect(right+4,labelY-11,61,22,'var(--plot-line,#1b1b1c)','rx="4"')+txt(right+34,labelY+4,axisText,'middle','var(--paper)'));
  const info=this.style==='candles'?'<br>Open '+num(r.open)+' · High '+num(r.high)+'<br>Low '+num(r.low)+' · Close '+num(r.price):'<br><b>$'+num(r.price)+'</b>';
  if(sketching||bars&&!relative&&right>=495){this.tip.hidden=true;return}
  this.tip.innerHTML=fmt(r.date)+info;
  this.tip.hidden=false;
  this.tip.style.left=clamp(xx<right*.6?xx+12:xx-this.tip.offsetWidth-12,0,right-this.tip.offsetWidth)+'px'
 }
 draw(){
  const w=this.svg.clientWidth,h=this.svg.clientHeight;
  if(w<100||h<65||this.last<=this.first||!this.data[this.last])return;
  this.tip.hidden=true;
  const {work}=this,relative=!!(work&&selected&&compareShape);
  // Keep navigation, match indices and the heatmap on closed bars only.
  const preview=work&&!selected&&!matchYear&&this.last===rows.length-1&&spot?.bars;
  const data=preview?rows.concat(preview):this.data;
  const first=relative?selected.start:this.first,last=relative?selected.end:preview?data.length-1:this.last;
  const segment=data.slice(first,last+1);
  const prices=segment.map(v=>v.price),candles=this.style==='candles'&&segment[0].open!==undefined;
  const extras=work&&!relative?studies.filter(([name])=>this.studies.has(name)).map(([name,len,ema,c])=>[average(data,len,ema).slice(first,last+1),c]):[];
  const drawing=work&&custom()&&!selected?activeDraft():null;
  const sizes=candles?segment.flatMap(p=>[p.high,p.low]):prices.slice();
  for(const [values] of extras)sizes.push(...values.filter(v=>v!=null));
  if(drawing){
   sizes.push(...drawing.points.filter(([i])=>i>=first&&i<=last).map(p=>p[1]));
   if(drawing.arrow&&drawing.arrow[0]>=first&&drawing.arrow[0]<=last)sizes.push(drawing.arrow[1]);
  }
  const min=Math.min(...sizes),max=Math.max(...sizes),range=(max-min)||max*.1;
  const map=relative?{min:min===max?min-range*.5:min,span:range}:this.drag?.map||{min:min-range*.08,span:range*1.16};
  const left=work?4:6,right=w-(relative?58:66),top=relative?19:14,bottom=h-31;
  const stepX=(right-left)/(last-first+(candles||relative?1:0));
  const center=left+(candles||relative?stepX/2:0);
  const x=i=>center+(i-first)*stepX;
  const y=p=>bottom-(p-map.min)/map.span*(bottom-top);
  const index=x=>clamp(Math.round(first+(x-center)/stepX),first,last);
  const price=b=>Math.max(.001,map.min+map.span*(bottom-b)/(bottom-top));
  this.m={x,y,index,price,map,right,bottom,relative,bars:candles,data,last,preview,delayed:spot?.delayed};this.markers=[];
  const id=this.box.id;
  let s='<defs><linearGradient id="fade'+id+'" x2="0" y2="1"><stop stop-color="var(--plot-line,#171719)" stop-opacity=".21"/><stop offset="1" stop-color="var(--plot-line,#232325)" stop-opacity=".012"/></linearGradient><clipPath id="mask'+id+'">'+rect(0,0,right+4,bottom+5,'var(--paper)')+'</clipPath></defs>';
  const step=map.span/(h>320?5:4),magnitude=10**Math.floor(Math.log10(step)),tick=magnitude*[1,1.5,2,2.5,3,4,5,6,8,10].find(v=>v*magnitude>=step*.84);
  const lastY=y(prices.at(-1));
  if(relative){
   for(let k=0;k<=4;k++){
    const yy=y(map.min+map.span*k/4);
    s+=gridLine([left,yy],[right,yy])+txt(right+9,yy+4,num(k/4,3),'start','var(--plot-axis,#525254)');
   }
   s+=txt(left,h-7,'D−'+(last-first),'start','var(--plot-axis,#525254)')+txt(Math.min(right-3,x(last)),h-7,'D','middle','var(--plot-axis,#525254)');
  }else{
  for(let j=0;j<10;j++){
   const n=(Math.ceil(map.min/tick)+j)*tick,yy=y(n);
   if(yy<3)break;
   s+=gridLine([left,yy],[right,yy]);
   if(Math.abs(lastY-yy)>22)s+=txt(right+12,yy+4,num(n,tick<.1?3:2))
  }
  const count=Math.max(2,Math.min(last-first+1,Math.floor(right/85)));
  const unit=last-first>=340?'year':last-first>115?'month':'short';
  const dates=[];
  if(last-first>=115){
   let months=[];segment.forEach((r,i)=>{if(r.date.endsWith('-01'))months.push(i+first)});
   let interval=Math.ceil(months.length/count);
   if(interval===5||interval===7)interval=6;
   if(interval>8)interval=12;
   months.forEach((i,k)=>{if(k%interval===0)dates.push(i)})
  }else for(let i=0;i<count;i++)dates.push(Math.round(first+(last-first)*i/(count-1)));
  let labelEnd=-Infinity;
  for(const i of dates){
   const xx=x(i),text=fmt(data[i].date,unit);
   const width=text.length*7.5,center=clamp(xx,width/2,right-width/2);
   if(center-width/2<labelEnd+10)continue;
   labelEnd=center+width/2;
   if(work)s+=gridLine([xx,top],[xx,bottom]);
   s+=txt(center,h-6,text,'middle')
  }
  }
  s+='<g clip-path="url(#mask'+id+')">';
  if(work&&selected){
   const {start,end}=selected;
   if(!relative)s+=rect(x(start)-stepX/2,top,(end-start+1)*stepX,bottom-top,'var(--plot-highlight,#f6f6f7)','opacity=".78"');
   s+=confirmationBand(x(end),stepX,relative?5:top,relative?bottom+5:bottom);
   if(!relative)s+=poly([[x(end),top],[x(end),bottom]],'var(--plot-axis,#565658)',1.1,'stroke-dasharray="4 4"')
  }
  const pts=prices.map((p,i)=>[x(i+first),y(p)]);
  if(candles){
   s+=candleSeries(segment,i=>x(first+i),y,stepX);
  }else{
   if(!relative&&this.style==='area')s+='<polygon fill="url(#fade'+id+')" points="'+left+','+bottom+' '+pts.join(' ')+' '+right+','+bottom+'"/>';
   s+=poly(pts,relative?'var(--plot-axis,#535356)':chartInk,segment.length>600?1.5:2.15)
  }
  for(const [avg,c] of extras)s+=poly(avg.map((p,i)=>p===null?null:[x(i+first),y(p)]).filter(Boolean),c,1.6);
  if(work&&current){
   if(selected){
    const {start,end,dir,change}=selected,c=dir==='up'?green:red,future=end+current.horizon;
    if(relative){
     if(this.overlay)s+=shapeOverlay(current.patterns.find(p=>p.dir===dir).points,prices,start,end,x,y);
    }else{
    if(!candles)s+=poly(data.slice(start,end+1).map((r,i)=>[x(start+i),y(r.price)]),chartInk,3);
    const sign=dir==='up'?1:-1,anchor=data[end];
    const ax=x(end),ay=y(sign===1?anchor.low??anchor.price:anchor.high??anchor.price)+sign*12;
    s+='<path class="callArrow" d="M '+ax+' '+(ay-6*sign)+' l6 '+9*sign+' h-3 v'+5*sign+' h-6 v'+(-5*sign)+' h-3Z" stroke="var(--paper)" fill="'+c+'"/>';
    if(change!==null){
     s+=poly([[x(end),y(data[end].price)],[x(future),y(data[future].price)]],'var(--plot-line,#161821)',1.8,'stroke-dasharray="4 4"');
     s+=circle(x(future),y(data[future].price),5,'var(--plot-line,#171821)','stroke="var(--paper)" stroke-width="2"')
    }
    s+=circle(x(end),y(data[end].price),3.9,chartInk,'stroke="var(--paper)" stroke-width="1.6"')
    }
   }else for(const match of filtered()){
    if(match.end<first||match.end>last)continue;
    const d=match.dir==='up'?1:-1,a=x(match.end),r=data[match.end];
    const b=y(candles?(d===1?r.low:r.high):r.price)+d*11;
    this.markers.push({x:a,y:b,m:match});
    s+='<path class="matchMarker" d="M '+a+' '+(b-5*d)+' l6 '+10*d+' h-12Z" stroke="var(--paper)" fill="'+(d===1?green:red)+'"/>'
   }
  }
  if(drawing){
   const path=drawing.points.map(([i,p])=>[x(i),y(p)]);
   if(path.length){
    const c=side==='up'?green:red;
    s+=poly(path,'var(--paper)',5.5)+poly(path,'var(--plot-line,#1a1a1d)',2.7)+path.map(([a,b])=>circle(a,b,4.8,'var(--paper)','stroke="var(--plot-line,#18181b)" stroke-width="2.4"')).join('');
    const [a,b]=path.at(-1),d=side==='up'?-1:1;
    if(path.length>=3&&tool!=='predict'){
     const target=drawing.arrow;
     const u=target?x(target[0]):a+34,v=target?y(target[1]):b+d*31;
     const angle=Math.atan2(v-b,u-a);
     s+=poly([[a,b],[u,v]],c,2.5,'stroke-dasharray="5 4"')+poly([[u-10*Math.cos(angle-.55),v-10*Math.sin(angle-.55)],[u,v],[u-10*Math.cos(angle+.55),v-10*Math.sin(angle+.55)]],c,2.4)
    }
   }
  }
  s+='</g>';
  const lineColor=candles?candleColor(segment.at(-1)):chartInk;
  if(!relative){
  s+=poly([[left,lastY],[right,lastY]],lineColor,.9,'stroke-dasharray="2 4" opacity=".6"');
  if(preview)s+=circle(x(last),lastY,4,lineColor,'class="spotMarker" stroke="var(--paper)" stroke-width="1.5"');
  else if(!candles)s+=circle(right,lastY,4,lineColor,'stroke="var(--paper)" stroke-width="1.5"');
  s+=rect(right+5,lastY-11,60,22,lineColor,'rx="5"')+txt(right+35,lastY+4,num(prices.at(-1)),'middle','var(--paper)');
  }
  if(work&&!relative)s+='<g id="drawingLayer" clip-path="url(#maskworkPlot)"></g>';
  this.svg.innerHTML=s+'<g class="cursor" pointer-events="none"></g>';
  if(work){
   this.svg.setAttribute('aria-label',relative?'Normalized SOL/USD from D minus '+(last-first)+' to confirmation day D':'Daily SOL/USD in USD, '+fmt(data[first].date)+' through '+fmt(data[last].date)+(preview?' · provisional '+spot.source+' candle':''));
   this.box.closest('.station').classList.toggle('normalized',relative);
   $('showTemplate').hidden=!relative;
   $('showTemplate').setAttribute('aria-pressed',String(this.overlay));
   $('indicators').disabled=relative;
   $('indicators').title=relative?'Return to the price chart to use indicators':'Moving averages';
   $('clockLabel').hidden=!relative;
   const recent=candles&&segment.length===data.length&&segment.length>this.windowSize()&&!selected;
   $('fit').textContent=recent?'Recent':'Fit';
   $('fit').title=recent?'Focus on the latest daily candles':'Fit the entire test period (F)';
   chartNavigator(this.data,first,this.last,!relative&&segment.length<data.length&&!selected);
   $('plotName').innerHTML=relative?'<b>Normalized</b> <span class="sub">0–1 · '+segment.length+' days</span>':candles?candleHeading(segment.at(-1),data[last-1]):'<b>$'+num(prices.at(-1))+'</b> &nbsp; <span class="sub">'+fmt(segment.at(-1).date)+'</span>';
   const entries=current?.matches.length&&!selected?current.patterns.filter(p=>!['up','down'].includes(value('filter'))||p.dir===value('filter')).map(p=>p.dir==='up'?['Bullish',green]:['Bearish',red]):[];
   if(relative){
    entries.length=0;
    entries.push([candles?'OHLC':'Price','var(--plot-axis,#525255)']);
    if(this.overlay)entries.push(['Scaled template',chartInk]);
   }else{
    if(selected)entries.splice(0,entries.length,['Pattern','var(--plot-dash,#969699)'],[directionName(selected.dir)+' call',selected.dir==='up'?green:red],...(selected.correct===null?[]:[['Day '+current.horizon,'var(--plot-line,#161821)']]));
    if(data[0].open===undefined)entries.push(['Price only · no OHLC','var(--plot-dash,#98989c)']);
    if(preview&&spot.delayed)entries.push([spot.source+' · delayed',muted]);
    for(const [name,,,c] of studies)if(this.studies.has(name))entries.push([name,c]);
   }
   $('legend').innerHTML=entries.map(([name,c])=>'<span><i style="background:'+c+'"></i>'+name+'</span>').join('');
   this.svg.style.cursor=!relative&&(tool==='pan'||selected)?'grab':'crosshair';
   this.svg.style.touchAction=tool==='pan'||selected?'pan-y':'none';
   this.heatmap?.paint({first,last:this.last,x,y,left,right,top,bottom,stepX,relative});
   this.drawings?.render(relative)
  }
 }
}
