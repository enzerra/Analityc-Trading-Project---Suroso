// Local deterministic preview. The matching code takes prices only, never dates after confirmation.
const day=86400000;
const dateStr=ms=>new Date(ms).toISOString().slice(0,10);
const shapes={double:[.94,0,.72,.02,1],head:[.68,.24,.76,0,.76,.24,1],wave:[0,.36,.17,.84,.53,1,.62,.81,.39]};
function interpolate(arr,d){
 const a=arr[0][0],b=arr.at(-1)[0],out=[];
 for(let i=0,k=1;i<=d;i++){
  const x=a+(b-a)*i/d;
  while(k<arr.length-1&&arr[k][0]<x)k++;
  let [l,p]=arr[k-1],[r,q]=arr[k];
  out.push(p+(q-p)*(x-l)/(r-l));
 }
 return out;
}
function demoData(){
 let seed=71,v=86;
 const random=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
 const arr=Array.from({length:1461},(_,i)=>{
  v+=(random()-.5)*6+(96-v)*.03;
  return {date:dateStr(Date.UTC(2022,0,1)+i*day),price:v+14*Math.sin(i/69)+7*Math.sin(i/31)}
 });
 // Inject several known structures, with both positive and negative outcomes.
 for(let start=32,n=0;start<1420;start+=63,n++){
  const shape=n%4<2?shapes.double:shapes.head,dir=n%2?-1:1;
  const y=arr[start].price;
  interpolate(shape.map((p,i)=>[i,p]),(shape.length-1)*6).forEach((p,i)=>{
    arr[start+i].price=y+(p-shape[0])*dir*14+(random()-.5)*(i%6===0?.26:3.35)
  })
 }
 return arr;
}
// Standalone synthetic hourly path. Aggregate each UTC day from the path itself.
// Never infer OHLC from imported data, API closes, or the older demo price series.
function candleDemo(){
 let seed=1167,level=92,anchor=0;
 const random=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
 const data=[];
 for(let i=0;i<1461;i++){
  const cycle=Math.floor((i-23)/63),age=i-23-cycle*63;
  const shape=cycle%4<2?shapes.double:shapes.head;
  const sign=cycle%2?-1:1;
  if(!age)anchor=level;
  const open=level;
  let high=open,low=open;
  for(let hour=1;hour<=24;hour++){
   const t=i-1+hour/24;
   const phase=(age-1+hour/24)/6;
   let drift=(95+13*Math.sin(t/95)+10*Math.sin(t/39)-level)*.0019;
   let noise=1.48;
   if(cycle>=0&&phase>=0&&phase<=shape.length-1){
    const j=Math.floor(phase),a=shape[j],b=shape[j+1]??a;
    const target=anchor+sign*16*(a+(b-a)*(phase-j)-shape[0]);
    const pivot=Math.abs(phase-Math.round(phase))<.044;
    drift=(target-level)*(pivot ? .49 : .08);
    noise=pivot ? .37 : 1.57;
   }
   level=Math.max(1,level+drift+(random()-.5)*noise);
   high=Math.max(level,high);low=Math.min(level,low);
  }
  data.push({date:dateStr(Date.UTC(2022,0,1)+i*day),open,high,low,price:level});
 }
 return data;
}
function parseData(csv){
 const [header,...lines]=csv.trim().replace(/"/g,'').split(/\r?\n/);
 const keys=header.toLowerCase().split(',').map(k=>k.trim());
 const t=keys.indexOf('date'),p=keys.includes('price')?keys.indexOf('price'):keys.indexOf('close');
 if(t<0||p<0||lines.length<6||lines.length>5000)throw Error('Use date and price or close columns, with 6 to 5,000 daily rows.');
 const o=keys.indexOf('open'),hi=keys.indexOf('high'),lo=keys.indexOf('low');
 const hasOHLC=o>=0&&hi>=0&&lo>=0&&keys[p]==='close';
 if(new Set(keys).size!==keys.length||keys.includes('price')&&keys.includes('close'))throw Error('Use unique headers and only one price or close column.');
 const assets=['coin_id','symbol','pair','asset'].map(k=>keys.indexOf(k)).filter(i=>i>=0), currency=keys.indexOf('currency');
 let prev;
 return lines.map((line,i)=>{
  const cells=line.split(','),date=cells[t]?.trim(),price=Number(cells[p]),ms=Date.parse(date);
  if(cells.length!==keys.length||!Number.isFinite(ms)||dateStr(ms)!==date||ms+day>Date.now()||!Number.isFinite(price)||price<=0)throw Error('Invalid date or price on row '+(i+2)+'.');
  if(i&&ms-prev!==day)throw Error('Daily dates must be consecutive and unique. Check row '+(i+2)+'.');
  prev=ms;
  if((assets.some(i=>!['SOLANA','SOLUSD','SOL/USD','SOL','SOL-USD'].includes(cells[i]?.trim().toUpperCase())))||(currency>=0&&cells[currency]?.trim().toUpperCase()!=='USD'))throw Error('Only SOL/USD is supported.');
  if(hasOHLC){
   const open=+cells[o],high=+cells[hi],low=+cells[lo];
   if(![open,high,low].every(n=>Number.isFinite(n)&&n>0)||Math.min(open,price)<low||Math.max(open,price)>high)throw Error('Invalid OHLC on row '+(i+2)+'.');
   return {date,price,open,high,low}
  }
  return {date,price}
 })
}
function normalize(a){
 const lo=Math.min(...a),diff=Math.max(...a)-lo;
 return diff?a.map(v=>(v-lo)/diff):null
}
function sampled(prices){
 const y=[];
 for(let i=0;i<32;i++){
  let x=(prices.length-1)*i/31,a=x|0;
  y.push(prices[a]+(x-a)*((prices[a+1]??prices[a])-prices[a]))
 }
 return normalize(y);
}
const cost=new Float64Array(1089),len=new Uint8Array(1089);
cost.fill(Infinity);cost[0]=0;
function similarity(a,b){
 for(let i=1;i<=32;i++){
  for(let j=Math.max(1,i-3);j<=Math.min(32,i+3);j++){
   const z=i*33+j;
   let best=z-34;
   if(cost[z-1]<cost[best])best=z-1;
   if(cost[z-33]<cost[best])best=z-33;
   cost[z]=cost[best]+Math.abs(a[i-1]-b[j-1]);len[z]=1+len[best];
  }
 }
 return 100*(1-cost[1088]/len[1088])
}
function structuralCheck(prices,kind,dir){
 if(kind==='custom'||kind==='wave')return true;
 const a=dir==='up'?prices:prices.map(x=>1-x);
 const peak=(l,h)=>Math.max(...a.slice(l,h)),low=(l,h)=>Math.min(...a.slice(l,h));
 if(kind==='double'){
  const l=low(3,13),r=low(19,29),neck=peak(12,20);
  return Math.abs(l-r)<=.05&&neck>Math.max(l,r)+.2&&a[31]>neck&&a[0]>l+.2;
 }
 const l=low(2,9),h=low(12,20),r=low(23,30),n1=peak(8,13),n2=peak(19,24);
 return Math.abs(l-r)<.12&&Math.min(l,r)>h+.06&&Math.min(n1,n2)>Math.max(l,r)+.15&&a[31]>n2;
}
function candidateDurations(duration){
 return [...new Set([1.25,1.125,1,.875,.75].map(s=>Math.max(5,Math.round(s*duration))))];
}
function scan(rows,templates,kind,threshold,horizon,minMove=0){
 const values=rows.map(o=>o.price),matches=[];
 for(const {points,dir} of templates){
  const duration=points.at(-1)[0]-points[0][0],target=normalize(interpolate(points,31));
  if(!target)throw Error('Choose at least two different price levels.');
  const sizes=candidateDurations(duration);
  let last;
  for(let end=5;end<values.length;end++){
   let best;
   for(const size of sizes){
    const start=end-size;
    if(start<0)continue;
    const shape=sampled(values.slice(start,end+1));
    if(!shape||!structuralCheck(shape,kind,dir))continue;
    const score=similarity(shape,target);
    if(score+1e-8>=threshold&&(!best||score>best.score))best={start,end,dir,score};
   }
   if(!best)continue;
   if(last&&(end-last.end<=3||(last.end-Math.max(best.start,last.start)+1)/(end-Math.min(best.start,last.start)+1)>=.5))continue;
   last=best;
   const change=end+horizon<values.length?100*(values[end+horizon]/values[end]-1):null;
   matches.push({...best,change,correct:change===null?null:dir==='up'?change>minMove+1e-10:change< -minMove-1e-10})
  }
 }
 return matches.sort((a,b)=>b.end-a.end)
}


function summarize(matches){
 const known=matches.filter(m=>m.change!==null);
 const moves=known.map(m=>m.change).sort((a,b)=>a-b),n=moves.length;
 const right=known.filter(m=>m.correct).length;
 return {found:matches.length, evaluated:n, correct:right, incorrect:n-right,
  unresolved:matches.length-n,accuracy:n?right*100/n:null,
  mean:n?moves.reduce((a,b)=>a+b,0)/n:null,
  median:n?(moves[Math.floor((n-1)/2)]+moves[Math.floor(n/2)])/2:null};
}
