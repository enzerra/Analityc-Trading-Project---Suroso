// SOLUSDT has its own axes. Spot drawings, daily dates and backtest state stay untouched.
function setupLiquidations(){
 const board=$('futuresBoard'),grid=document.querySelector('.workGrid');
 const canvas=$('futuresCanvas'),ctx=canvas.getContext('2d'),plot=$('futuresPlot');
 const tip=$('futuresTip'),state=$('futuresState'),notice=$('futuresNotice');
 const step=300000;
 const clock=ts=>new Date(ts).toISOString().slice(11,16);
 const stamp=ts=>fmt(ts,'short')+' · '+clock(ts)+' UTC';
 let feed,matrix,request,timer,frame,focus,hover,hours=24;
 const stops=['#210d38','#440f61','#453880','#365c8d','#277f8e','#1da187','#4ac16d','#a0da39','#fde725'];
 const ramp=Array.from({length:101},(_,n)=>{
  const p=n/100*(stops.length-1),i=Math.min(stops.length-2,Math.floor(p));
  const rgb=[1,3,5].map(k=>{
   const a=parseInt(stops[i].slice(k,k+2),16),b=parseInt(stops[i+1].slice(k,k+2),16);
   return Math.round(a+(b-a)*(p-i));
  });
  return 'rgb('+rgb.join(',')+')';
 });
 board.style.setProperty('--futures-ramp','linear-gradient(90deg,'+stops.join(',')+')');

 // A common price grid and scale keep intensity comparable while zooming within the day.
 function build({bars,bands}){
  const low=Math.min(...bars.map(b=>b[3]),...bands.map(b=>b.price));
  const high=Math.max(...bars.map(b=>b[2]),...bands.map(b=>b.price));
  const size=Math.max(.01,Math.ceil((high-low)/150*100)/100);
  const base=Math.floor(low/size)-3;
  const rows=Math.ceil(high/size)-base+3;
  const cells=Array.from({length:rows},()=>new Float64Array(bars.length));
  const active=new Map();
  let peak=0;
  for(const band of bands){
   const index=Math.floor(band.price/size)-base;
   const row=cells[index];
   if(band.end===null){
    const key=band.side+index;
    const group=active.get(key)||{side:band.side,weight:0,sum:0};
    group.weight+=band.weight;
    group.sum+=band.price*band.weight;
    active.set(key,group);
   }
   for(let i=band.start;i<(band.end??bars.length);i++){
    row[i]+=band.weight;
    peak=Math.max(peak,row[i]);
   }
  }
  return {cells,min:base*size,size,peak:peak||1,active};
 }
 function renderLevels(){
  const root=$('futuresLevels'),{active,peak}=matrix;
  root.replaceChildren();
  const grouped=[...active.values()].sort((a,b)=>b.weight-a.weight);
  for(const side of ['short','long']){
   const above=side==='short';
   const levels=grouped.filter(r=>r.side===side).slice(0,4);
   const heading=document.createElement('h3');
   heading.textContent=above?'Shorts above':'Longs below';
   root.append(heading);
   if(!levels.length)root.append('No active levels');
   for(const {weight,sum} of levels){
    const score=100*weight/peak,price=sum/weight;
    const line=document.createElement('div');
    line.className='futuresLevel';
    line.innerHTML='<span>'+num(price)+'</span><i><b></b></i><span>'+num(score,1)+'</span>';
    const fill=line.querySelector('b');
    fill.style.width=score+'%';
    fill.style.background=ramp[Math.round(score)];
    root.append(line);
   }
  }
 }
 function draw(){
  if(!feed||board.hidden)return;
  const w=plot.clientWidth,h=plot.clientHeight;
  if(!w||!h)return;
  const scale=Math.min(devicePixelRatio||1,2);
  canvas.width=Math.round(w*scale);canvas.height=Math.round(h*scale);
  ctx.scale(scale,scale);
  const {cells,min,size,peak}=matrix;
  const count=hours*12,first=feed.bars.length-count;
  const left=8,right=w-58,top=16,bottom=h-30,dx=(right-left)/count,dy=(bottom-top)/cells.length;
  const x=i=>left+(i-first+.5)*dx,y=p=>bottom-(p-min)/size*dy;
  frame={first,left,right,top,bottom,dx,dy};
  const cutoff=Number($('futuresCutoff').value)/100;
  ctx.fillStyle=ramp[0];ctx.fillRect(0,0,w,h);
  for(let j=0;j<cells.length;j++){
   const row=cells[j],yy=bottom-(j+1)*dy;
   for(let i=first;i<feed.bars.length;i++){
    if(!row[i])continue;
    const strength=Math.min(1,row[i]/peak/cutoff);
    ctx.fillStyle=ramp[Math.round(100*Math.sqrt(strength))];
    ctx.fillRect(x(i)-dx/2,yy,dx+.3,dy+.3);
   }
  }
  function line(a,b,c,d,color){
   ctx.strokeStyle=color;ctx.beginPath();ctx.moveTo(a,b);ctx.lineTo(c,d);ctx.stroke();
  }
  ctx.font='11px '+canvasTheme().font;ctx.textBaseline='middle';
  const close=feed.bars.at(-1)[4];
  const ticks=Math.max(3,Math.floor((bottom-top)/62));
  const interval=Math.ceil(cells.length/ticks);
  ctx.fillStyle='#e1dbea';
  for(let j=0;j<=cells.length;j+=interval){
   const level=min+size*j,yy=y(level);
   line(left,yy,right,yy,'#ffffff17');
   if(Math.abs(yy-y(close))>19)ctx.fillText(num(level),right+7,yy);
  }
  const labelStep=Math.max(1,Math.ceil(count/Math.max(2,Math.floor((right-left)/86))/12))*12;
  for(let i=first;i<feed.bars.length;i++){
   const [t,o,hi,lo,c]=feed.bars[i],xx=x(i);
   if(t%(step*labelStep)===0&&xx<right-24){
    line(xx,top,xx,bottom,'#ffffff13');
    ctx.fillStyle='#e1dbea';ctx.fillText(clock(t),Math.max(left,xx-16),h-12);
   }
   const ink=c>=o?'#37e2ae':'#ff707f';
   line(xx,y(hi),xx,y(lo),ink);
   const body=Math.max(.9,dx*.68);
   ctx.fillStyle=ink;
   ctx.fillRect(xx-body/2,y(Math.max(o,c)),body,Math.max(1.2,Math.abs(y(o)-y(c))));
  }
  ctx.setLineDash([3,4]);line(left,y(close),right,y(close),'#ffffffa6');
  ctx.fillStyle='white';ctx.fillRect(right+2,y(close)-10,54,20);
  ctx.fillStyle=ramp[0];ctx.fillText(num(close),right+8,y(close));
  tip.hidden=true;
  if(hover&&hover.i>=first&&hover.i<feed.bars.length){
   const {i,j}=hover;
   line(x(i),top,x(i),bottom,'#ffffffaa');
   const bar=feed.bars[i];
   let text=stamp(bar[0])+' · Close '+num(bar[4]);
   if(cells[j]){
    const yy=bottom-(j+.5)*dy;
    line(left,yy,right,yy,'#ffffffaa');
    text+=' · '+num(min+(j+.5)*size,3)+' USDT · '+num(cells[j][i]/peak*100,1)+'/100';
   }
   tip.textContent=text;tip.hidden=false;
  }
  canvas.setAttribute('aria-label','Binance SOL/USDT, '+count+' candles at 5 minutes through '+stamp(feed.as_of)+'. Use arrow keys to inspect.');
 }
 function status(delayed){
  const elapsed=Date.now()-feed.as_of;
  if(elapsed>15*60000){
   feed=matrix=null;
   unavailable();
   return;
  }
  state.textContent=(delayed||feed.stale||elapsed>2*step?'Delayed · ':'')+stamp(feed.as_of);
  $('futuresPrice').textContent=num(feed.bars.at(-1)[4]);
  canvas.hidden=false;notice.hidden=true;
  renderLevels();draw();
 }
 function unavailable(){
  state.textContent='Feed unavailable';
  $('futuresPrice').textContent='';
  notice.textContent='No recent, complete 5-minute futures data. Retrying in one minute.';
  notice.hidden=false;canvas.hidden=true;tip.hidden=true;
  $('futuresLevels').replaceChildren();
 }
 async function refresh(){
  clearTimeout(timer);
  if(request||board.hidden||document.hidden)return;
  const pending=request=new AbortController();
  $('refreshFutures').disabled=true;
  try{
   const response=await fetch('liquidations.json',{cache:'no-store',signal:AbortSignal.any([pending.signal,AbortSignal.timeout(16000)])});
   if(!response.ok)throw Error();
   const result=await response.json();
   if(pending.signal.aborted)return;
   if(result.symbol!=='SOLUSDT'||result.exchange!=='Binance'||result.interval!=='5m'||
    result.bars.length!==288||!Number.isFinite(result.as_of)||result.as_of>Date.now()+60000||
    result.bars.some((bar,i)=>bar[0]!==result.as_of-(288-i)*step||bar.length!==6||!bar.every(Number.isFinite)))throw Error();
   const grid=build(result);
   feed=result;matrix=grid;
   status(false);
  }catch{
   if(!pending.signal.aborted){
    if(feed)status(true);else unavailable();
   }
  }finally{
   if(request===pending){
    request=null;$('refreshFutures').disabled=false;
    timer=setTimeout(refresh,60000);
   }
  }
 }
 function open(){
  if(!board.hidden)return;
  focus=document.activeElement;
  grid.hidden=$('historicalTools').hidden=$('toggleSide').hidden=$('backtestChart').hidden=true;
  board.hidden=false;
  liquidity.leave();
  if(feed)status(true);
  $('closeFutures').focus({preventScroll:true});
  if(innerWidth<=850)window.scrollTo(0,0);
  void refresh();
 }
 function close(){
  if(board.hidden)return;
  clearTimeout(timer);request?.abort();request=null;hover=null;
  board.hidden=true;
  grid.hidden=$('historicalTools').hidden=$('toggleSide').hidden=$('backtestChart').hidden=false;
  focus?.focus({preventScroll:true});
  syncHeatmap();
 }
 $('refreshFutures').onclick=refresh;
 $('closeFutures').onclick=close;
 document.addEventListener('visibilitychange',()=>{if(!document.hidden&&!board.hidden)void refresh()});
 document.addEventListener('keydown',e=>{
  if(!board.hidden&&e.key==='Escape'&&!document.querySelector('dialog[open]'))close();
 });
 toggle('futuresRange',String(hours));
 segmented('futuresRange',v=>{hours=Number(v);toggle('futuresRange',v);hover=null;draw()});
 $('futuresCutoff').oninput=e=>{$('futuresLimit').textContent=(e.target.value/100).toFixed(2);draw()};
 canvas.onpointermove=e=>{
  if(!frame||!feed)return;
  const {left,right,top,bottom,dx,dy,first}=frame;
  hover=e.offsetX>=left&&e.offsetX<right&&e.offsetY>=top&&e.offsetY<bottom?
   {i:first+Math.floor((e.offsetX-left)/dx),j:Math.floor((bottom-e.offsetY)/dy)}:null;
  draw();
 };
 canvas.onpointerleave=canvas.onblur=()=>{hover=null;draw()};
 canvas.onkeydown=e=>{
  if(!e.key.startsWith('Arrow')||!frame||!feed)return;
  e.preventDefault();
  hover??={i:feed.bars.length-1,j:Math.floor(matrix.cells.length/2)};
  hover.i=clamp(hover.i+(e.key==='ArrowLeft'?-1:e.key==='ArrowRight'?1:0),frame.first,feed.bars.length-1);
  hover.j=clamp(hover.j+(e.key==='ArrowUp'?1:e.key==='ArrowDown'?-1:0),0,matrix.cells.length-1);
  draw();
 };
 window.addEventListener('themechange',draw);
 new ResizeObserver(draw).observe(plot);
 return {open,close};
}
