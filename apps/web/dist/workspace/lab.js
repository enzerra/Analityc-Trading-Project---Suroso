const glyphs={
 pulse:'M2 12h5l3-9 4 18 3-9h5',
 sidebar:'M5 4h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V6q0-2 2-2M15 4v16',
 chevron:'M6 15l6-6 6 6',
 heat:'M2 5h12m4 0h4M6 9h16M2 13h6m4 0h7M3 17h11m3 0h5M8 21h12',
 arrow:'M4 12h16m-7-7 7 7-7 7',
 search:'M19 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0m-2.5 6 5 5',
 sliders:'M3 6h4m4 0h10M3 18h10m4 0h4M11 6a2 2 0 1 1-4 0 2 2 0 0 1 4 0M17 18a2 2 0 1 1-4 0 2 2 0 0 1 4 0',
 bars:'M4 20V10m6 10V4m6 16v-7m5 7H2',
 more:'M4 12h.01M12 12h.01M20 12h.01',
 grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
 layers:'M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
 help:'M9 9a3 3 0 1 1 4.7 2.47Q12 12.5 12 14m0 3h.01M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0',
 upload:'M12 16V3m-5 5 5-5 5 5M4 15v4q0 2 2 2h12q2 0 2-2v-4',
 download:'M12 3v13m-5-5 5 5 5-5M4 15v4q0 2 2 2h12q2 0 2-2v-4',
 chart:'M3 3v18h18M6 15l4-5 4 3 7-8',
 area:'M3 19V13l5-6 5 6 8-9v15z',
 expand:'M3 9V4h5m8 0h5v5M3 15v5h5m8 0h5v-5',
 database:'M3 6a9 3.5 0 0 0 18 0A9 3.5 0 0 0 3 6m0 0v12a9 3.5 0 0 0 18 0V6M3 12a9 3.5 0 0 0 18 0',
 indicator:'M2 16Q5 4 9 12T17 12T22 9M2 10Q6 0 11 6T21 4',
 reset:'M3 10a9 9 0 1 1 1.2 7M3 4v6h6',save:'M4 3h12l5 5v13H3V3zM8 3v6h8V3M7 21v-7h10v7',
 calendar:'M4 5h16v16H4zM8 3v4m8-4v4M4 10h16',play:'M6 3v18l15-9z',
 hand:'M7 11V5a1.6 1.6 0 1 1 3.2 0v5-6.5a1.6 1.6 0 1 1 3.2 0V10 5a1.6 1.6 0 1 1 3.2 0v6-3a1.6 1.6 0 0 1 3.2 0v6a7 7 0 0 1-7 8c-4 0-6-3-10-10q1-3 4 .5V10',
 draw:'M3 18 9 6l6 8 6-11M1 18h4v4H1zm6-14h4v4H7zm6 8h4v4h-4zm6-11h4v4h-4z',
 predict:'M4 20 20 4M9 4h11v11',undo:'M4 10h10q6 0 6 7v2M9 4l-6 6 6 6',
 redo:'M20 10H10q-6 0-6 7v2M15 4l6 6-6 6',trash:'M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7',
 plus:'M12 4v16M4 12h16',minus:'M4 12h16',close:'M5 5l14 14M5 19 19 5',
 info:'M12 16v-5m0-4h.01M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0'
};
const icon=name=>'<svg class="ico" viewBox="0 0 24 24" fill="'+(name==='play'?'currentColor':'none')+'" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="'+glyphs[name]+'"/></svg>';
all('[data-i]').forEach(el=>el.insertAdjacentHTML('afterbegin',icon(el.dataset.i)));
all('.sol').forEach(el=>el.innerHTML='<svg viewBox="0 0 30 24" aria-hidden="true"><path fill="white" d="M0 5 5 0H30L25 5ZM0 9H25L30 14H5ZM0 23 5 18H30L25 23Z"/></svg>');
// Rule illustrations are for the library only. The API evaluates real OHLC bars.
const ruleMethods={
 support_bounce:['Support / resistance','Support bounce','Resistance rejection','A support test closes above the zone.','A resistance test closes below the zone.',[1,.18,.66,.13,.48,.17,.74]],
 resistance_breakout:['Breakout / breakdown','Resistance breakout','Support breakdown','Price closes above resistance.','Price closes below support.',[0,.65,.28,.68,.47,.64,1]],
 bullish_retest:['Breakout retest','Bullish retest','Bearish retest','Former resistance holds as support on the first retest.','Former support holds as resistance on the first retest.',[0,.54,.29,.59,.91,.58,1]],
 ascending_triangle:['Triangle','Ascending triangle','Descending triangle','Rising lows lead to a close above resistance.','Falling highs lead to a close below support.',[0,.74,.24,.74,.47,.74,.63,1]],
 triple_bottom:['Triple bottom / top','Triple bottom','Triple top','Three similar lows precede a break above both peaks.','Three similar highs precede a break below both troughs.',[.83,.06,.67,.02,.73,.05,1]],
 bullish_engulfing:['Engulfing','Bullish engulfing','Bearish engulfing','A rising body covers the previous falling body.','A falling body covers the previous rising body.',[1,.65,.72,.24,.15,.84]],
 bullish_pin_bar:['Pin bar','Bullish pin bar','Bearish pin bar','A long lower wick leaves the body near the high.','A long upper wick leaves the body near the low.',[.76,.02,.9,.81]]
};
const methods={
 double:['Double bottom','Double top','Two similar lows separated by a rebound. The second rebound rises above the middle peak.','Two similar highs with a pullback between them. The second decline breaks below the middle low.'],
 head:['Inverse head & shoulders','Head & shoulders','Three lows form a deeper center trough. Look for a recovery above the neckline.','Three highs form a taller middle peak. Look for a drop below the neckline.'],
 wave:['Elliott Wave · visual','Elliott Wave · visual','Five waves up followed by an A–B–C correction. Shape matching only, without formal Elliott Wave validation.','Five waves down followed by an A–B–C correction. Shape matching only, without formal Elliott Wave validation.']
};
const betaStrategies=new Set(['support_bounce','head','bullish_pin_bar','bullish_retest']);
const strategyStatus=kind=>betaStrategies.has(kind)?'Beta':'Experimental';
const betaFirst=(a,b)=>Number(betaStrategies.has(b))-Number(betaStrategies.has(a));
function installMethods(){
 $('pattern').querySelectorAll('[data-rule]').forEach(el=>el.remove());
 for(const [kind,[label,...details]] of Object.entries(ruleMethods)){
  delete methods[kind];
  if(!builtins[kind]?.rule)continue;
  methods[kind]=details.slice(0,4);
  const option=new Option(label,kind);
  option.dataset.rule='';$('pattern').add(option,$('pattern').querySelector('[value=custom]'));
 }
 // Native pickers use label. Keep option.text clean for report names and comparisons.
 const picker=$('pattern'),selected=picker.value;
 for(const option of [...picker.options].sort((a,b)=>betaFirst(a.value,b.value))){
  picker.append(option);
  option.dataset.status=strategyStatus(option.value);
  const label=option.text+' · '+option.dataset.status;
  option.setAttribute('aria-label',label);
  if(!CSS.supports('appearance','base-select'))option.label=label;
 }
 picker.value=selected;
}
const directionName=d=>d==='up'?'Bullish':d==='down'?'Bearish':'Both directions';
const empty=()=>({points:[],arrow:null}),newPair=()=>({up:empty(),down:empty()});
const blank=(h,t,action='')=>'<div class="blank"><h3>'+h+'</h3>'+t+action+'</div>';
const pair=(title,val,c='')=>'<div class="between"><span>'+title+'</span><span class="'+c+'">'+val+'</span></div>';
const value=id=>$(id).value,clone=obj=>JSON.parse(JSON.stringify(obj));
const todayOf=(d,n)=>dateStr(Date.parse(d)-n*day);
const apiBase=document.querySelector('meta[name="xemem-api"]').content.trim();
const api=apiBase?XememAPI.connect(apiBase):null;
let dataset=[],rows=[],source='',period='4',meta=null,builtins={};
let ready=false,rangeValid=false,unsaved=false,saving=false,loading=false;
let scanController,detailController,marketController,editingVersion=null;
const remote=()=>!!meta;
const minSpan=()=>remote()?2:5;
const canRun=()=>ready&&rangeValid&&!busy&&!saving&&!loading;
function updateRun(){
 for(const button of [$('run'),$('compactRun')]){
  button.disabled=!canRun();
  button.setAttribute('aria-busy',String(busy));
  button.innerHTML=busy?'Scanning…':'Run backtest'+icon('arrow');
 }
 $('save').disabled=saving||loading;
 $('save').innerHTML=saving?'Saving…':icon('save')+'Save';
}
function protectDraft(action){
 if(saving||loading)return toast('Please wait for the current request.');
 if(!unsaved)return action();
 modal('Unsaved sketch','<p>Opening this replaces your unsaved changes. Save the sketch first to keep a copy.</p><div class="row"><button id="keep" class="outline">Keep editing</button><button id="replace" class="outline">Discard changes</button></div>');
 $('keep').onclick=()=>{$('modal').close();initMethod('custom');selectSide('setup');go('workspace')};
 $('replace').onclick=()=>{$('modal').close();unsaved=false;action()};
}
window.addEventListener('beforeunload',e=>{
 if(unsaved||saving){e.preventDefault();e.returnValue=true}
});
let dir='both',side='up',librarySide='up',tool='pan',panel='matches',draft=newPair(),versions=[],past=[],future=[],runs=[];
let openComparison=false,compareShape=false,selected=null,current=null,editing=null,dirty=false,busy=false,toastTimer,revision=0;
const custom=()=>value('pattern')==='custom';
const activeDraft=()=>draft[side];
const chart=new Chart('workPlot',true);
const mobileLayout=matchMedia('(max-width: 850px)');
let workspaceMode='backtest',sideOpen=true;
let dockPane='results',dockOpen=false,liveDockOpen=false;
function toast(message){
 clearTimeout(toastTimer);$('toast').textContent=message;$('toast').hidden=false;
 toastTimer=setTimeout(()=>$('toast').hidden=true,3000)
}
function modal(title,content){$('modalTitle').textContent=title;$('contents').innerHTML=content;$('modal').showModal()}
$('close').onclick=()=>$('modal').close();
$('modal').onclick=e=>{if(e.target===$('modal')&&e.offsetX<0)$('modal').close()};
function toggle(id,val){
 all('#'+id+' [data-val]').forEach(b=>{
  const on=b.dataset.val===val;b.classList.toggle('on',on);b.setAttribute('aria-pressed',on)
 })
}
function segmented(id,change){
 $(id).onclick=e=>{const b=e.target.closest('[data-val]');if(b)change(b.dataset.val)}
}
let spot=null,stopSpot=null;
function syncSpot(){
 const enabled=ready&&rangeValid&&workspaceMode==='backtest'&&meta?.source==='coingecko'&&period!=='custom';
 if(!enabled){
  stopSpot?.();stopSpot=spot=null;
 }else if(!stopSpot){
  stopSpot=liveWorkspace.watchBacktest(rows.at(-1).date,next=>{
   spot=next;
   refreshQuote();
   chart.refreshSpot();
  });
 }
 if(ready&&rows.length)refreshQuote();
}
function refreshQuote(){
 const last=spot?.bars?.at(-1)||rows.at(-1),prev=last.previousClose??rows.at(-2).price,change=last.price-prev;
 const other=$('localSource');
 other.hidden=meta?.source==='coingecko';
 other.textContent=source;
 other.title='Manage daily prices';
 other.classList.toggle('csv',!!meta);
 $('lastPrice').textContent='$'+num(last.price);
 $('delta').textContent=(change>0?'+':'')+num(change)+' ('+signed(change/prev*100)+')';
 $('delta').className=cls(change);
 const stamp=$('stamp');
 stamp.hidden=!!spot?.bars&&!spot.delayed;
 stamp.dataset.state=spot?.delayed?'delayed':'closed';
 if(!stamp.hidden){
  stamp.textContent=spot?.bars?'Delayed · '+spot.time:(spot?'Live unavailable · ':'')+fmt(last.date)+' · UTC';
 }
 $('lastPrice').title=spot?.bars?spot.source+' · '+spot.time+' · Change since previous close':'';
}
function setBounds(){
 for(const id of ['from','to']){
  $(id).min=dataset[0].date;$(id).max=dataset.at(-1).date;
  $(id).value=id==='from'?$(id).min:$(id).max
 }
 const candles=dataset[0].open!==undefined;
 const option=$('type').querySelector('[value=candles]');
 option.disabled=!candles;
 option.textContent=candles?'Candles':'Candles · OHLC required';
 chart.style=$('type').value=candles?'candles':'line';
 for(const b of all('#period [data-val]'))b.disabled=b.dataset.val!=='all'&&startFor(b.dataset.val)<dataset[0].date;
}
function startFor(years){
 const end=new Date(dataset.at(-1).date);end.setUTCDate(end.getUTCDate()+1);end.setUTCFullYear(end.getUTCFullYear()-Number(years));return dateStr(end)
}
function preferredPeriod(){return startFor(4)>=dataset[0].date?'4':'all'}
function setPeriod(p){
 chart.drawings?.reset();
 const origin=rows[0]?.date;period=p;
 $('dateInputs').hidden=p!=='custom';$('period').hidden=p==='custom';
 $('customDates').innerHTML=icon('calendar')+(p==='custom'?'Presets':'Dates');
 toggle('period',p);
 const a=p==='all'?dataset[0].date:p==='custom'?value('from'):startFor(p);
 const z=p==='custom'?value('to'):dataset.at(-1).date;
 const slice=dataset.filter(d=>d.date>=a&&d.date<=z);
 const valid=slice.length>=6&&a>=dataset[0].date&&z<=dataset.at(-1).date;
 rangeValid=valid;updateRun();$('rangeLabel').classList.toggle('invalid',!valid);
 if(!valid){
  syncSpot();invalidate();$('rangeLabel').textContent='Select at least six consecutive days within '+fmt(dataset[0].date)+' – '+fmt(dataset.at(-1).date)+'. Chart unchanged.';return
 }
 if(origin!==slice[0].date){
  // Preserve absolute dates when the selected window changes.
  const offset=(Date.parse(origin)-Date.parse(slice[0].date))/day;
  for(const obj of Object.values(draft)){
   obj.points.forEach(p=>p[0]+=offset);
   if(obj.arrow)obj.arrow[0]+=offset;
  }
  past=[];future=[]
 }
 rows=slice;
 {
  for(const obj of Object.values(draft)){
   if(!obj.points.length)continue;
   const original=rows.findIndex(r=>r.date===obj.startDate);
   const duration=obj.points.at(-1)[0]-obj.points[0][0];
   if(original>=0&&original+duration<rows.length&&obj.points[0][0]!==original){
    const delta=original-obj.points[0][0];obj.points.forEach(p=>p[0]+=delta);
    if(obj.arrow)obj.arrow[0]+=delta;
    past=[];future=[];
   }else if(obj.points[0][0]<0||obj.points.at(-1)[0]>=rows.length){
    const shift=Math.max(0,rows.length-obj.points.at(-1)[0]+obj.points[0][0]-10)-obj.points[0][0];
    obj.points.forEach(p=>p[0]+=shift);if(obj.arrow)obj.arrow[0]+=shift;
    past=[];future=[]
   }
  }
 }
 syncSpot();
 $('rangeLabel').textContent=fmt(a)+' – '+fmt(z)+(meta?.source==='coingecko'?' · Closed only':'');
 invalidate();fit()
}
function fit(full=true){
 compareShape=false;selected=null;
 // Only the explicit Recent control narrows the selected test period.
 const last=rows.length-1;
 const windowSize=chart.style==='candles'&&!full?chart.windowSize():rows.length;
 chart.set(Math.max(0,last-windowSize+1),last);guide();
 all('[data-match]').forEach(tr=>tr.classList.remove('selected'))
}
function initMethod(kind='double',d='both',entry=null){
 if(kind==='custom'&&entry){
  unsaved=false;draft=clone(entry.draft);editing=entry.id;editingVersion=entry.version;$('strategyName').value=entry.name;
  for(const obj of Object.values(draft)){
   if(!obj.points.length)continue;
   const original=rows.findIndex(r=>r.date===obj.startDate);
   const offset=original>=0&&original+obj.points.at(-1)[0]<rows.length?original:Math.max(0,rows.length-1-obj.points.at(-1)[0]-8);
   obj.points.forEach(p=>p[0]+=offset);if(obj.arrow)obj.arrow[0]+=offset
  }
  side=draft.up.points.length?'up':'down';past=[];future=[]
 }
 $('pattern').value=kind;dir=d;$('editor').hidden=!custom();$('preset').hidden=custom();
 toggle('direction',d);toggle('draftSide',side);
 invalidate();setTool(custom()?'draw':'pan');
 if(custom())focusDraft();else fit()
}
function defaults(){
 $('threshold').value='85';$('horizon').value='14';$('move').value='0';$('advanced').open=false;
 setBounds();setPeriod(preferredPeriod());initMethod()
}
function focusDraft(){
 const points=activeDraft().points,start=points[0]?.[0],end=points.at(-1)?.[0];
 selected=null;
 if(start!==undefined&&end>=0&&start<rows.length){
  chart.set(Math.max(0,start-15),Math.min(rows.length-1,end+18))
 }else chart.set(Math.max(0,rows.length-(chart.style==='candles'?chart.windowSize():140)),rows.length-1)
}
function setTool(mode){
 chart.drawings?.reset();
 if(mode!=='pan'&&!custom())initMethod('custom');
 tool=mode;
 if(mode!=='pan'&&selected){selected=null;focusDraft()}
 all('[data-tool]').forEach(b=>{
  b.classList.toggle('on',b.dataset.tool===mode);
  b.setAttribute('aria-pressed',String(b.dataset.tool===mode))
 });
 guide();chart.draw()
}
function guide(){
 $('inspector').hidden=!selected;
 $('guide').hidden=!!selected||!(custom()&&!current||value('pattern')==='wave');
 if(!selected){compareShape=false;detailController?.abort()}
 let s;
 if(selected){
  const m=selected,at=m.end+current.horizon;
  s=directionName(m.dir)+' · '+fmt(rows[m.start].date)+' to '+fmt(rows[m.end].date)+' · $'+num(rows[m.end].price)+(m.change!==null?' to $'+num(rows[at].price)+' after '+current.horizon+' days ('+signed(m.change)+')':' · Unresolved');
 }else if(custom()&&!current){
  s=tool==='predict'?'Place the arrow to the right of the final point, '+(side==='up'?'above':'below')+' it. The arrow is excluded from matching.':tool==='draw'?'Click at least 3 points from left to right. Drag a point to edit. The dashed arrow sets the expected move.':'Drag to pan. Select the zigzag tool to continue drawing.'
 }else if(value('pattern')==='wave')s='Visual 1–5 and A–B–C template only. No formal Elliott Wave validation.';
 else s='';
 $('guideText').textContent=s;

}
function sync(){
 const v=+value('threshold');
 const rule=builtins[value('pattern')]?.rule;
 $('matchSetting').hidden=!!rule;
 $('threshold').hidden=!!rule;
 const min=+$('threshold').min;
 $('thresholdNumber').min=min;
 if(document.activeElement!==$('thresholdNumber'))$('thresholdNumber').value=v;
 $('threshold').setAttribute('aria-valuetext',v+' out of 100');
 $('threshold').style.setProperty('--pct',100*(v-min)/(100-min)+'%');
 updateCompactSetup();
 all('[data-days]').forEach(b=>{
  const active=b.dataset.days===value('horizon');
  b.classList.toggle('on',active);
  b.setAttribute('aria-pressed',String(active));
 });
 $('example').innerHTML=rule?'<div class="rulePreview"><b>OHLC rule</b><span>'+methods[value('pattern')].slice(dir==='down'?3:2,dir==='up'?3:4).join(' ')+'</span></div>':custom()?'':dir==='both'?['up','down'].map(d=>picture(value('pattern'),d,true)).join(''):picture(value('pattern'),dir,true);
 const obj=activeDraft(),count=obj.points.length;
 $('pivotCount').textContent=count+' point'+(count===1?'':'s')+(count>1?' · '+(obj.points.at(-1)[0]-obj.points[0][0])+'d':'');
 $('draftStatus').hidden=!custom();
 const relocated=obj.startDate&&rows[obj.points[0]?.[0]]?.date!==obj.startDate;
 $('draftStatus').textContent=(unsaved?'Unsaved changes':editingVersion?'Saved · v'+editingVersion:count?'Draft':'Add at least 3 points over '+minSpan()+' days')+
  (relocated?' · Preview moved. Original starts '+fmt(obj.startDate)+'.':'')+
  (remote()&&unsaved?' · Save before testing.':'');
 for(const b of all('#draftSide button')){
  const key=b.dataset.val;
  b.textContent=directionName(key)+(!draftCheck(draft[key].points)?' ✓':'')
 }
 $('undo').disabled=!custom()||!past.length;
 $('redo').disabled=!custom()||!future.length;
 $('clear').disabled=!custom()||!activeDraft().points.length;
 guide()
}
function invalidate(){
 matchYear=null;
 revision++;scanController?.abort();busy=false;updateRun();
 $('retry').hidden=true;$('summary').setAttribute('aria-busy','false');
 current=selected=null;dirty=true;$('error').textContent='';sync();summary();table();chart.draw()
}
function updateCompactSetup(){
 const kind=value('pattern'),status=strategyStatus(kind);
 $('compactPattern').textContent=custom()?value('strategyName').trim()||'My sketch':$('pattern').selectedOptions[0].text;
 $('compactStatus').textContent=$('compactStatus').dataset.status=status;
 const range=period==='custom'?rangeValid?fmt(rows[0].date)+' – '+fmt(rows.at(-1).date):'Invalid dates':period==='all'?'All dates':period+'Y';
 const match=builtins[kind]?.rule?'OHLC rule':$('thresholdNumber').validity.valid?'Match ≥ '+value('threshold')+'/100':'Invalid match score';
 const sketchSides=['up','down'].filter(d=>draft[d].points.length);
 const direction=custom()?sketchSides.length===2?'Both sketches':directionName(sketchSides[0]||side)+' sketch':directionName(dir);
 $('compactParams').textContent=[direction,range,match].join(' · ');
 const days=value('horizon');
 const cutoff=custom()&&unsaved&&remote()?' · Save sketch in Edit setup':meta?.source==='coingecko'&&rangeValid?' · Closed through '+fmt(rows.at(-1).date):'';
 $('compactHorizon').textContent=(days?'Check after '+days+(days==='1'?' day':' days'):'Set a horizon')+cutoff;
}
function remember(){
 past.push({side,draft:clone(draft)});if(past.length>100)past.shift();future=[]
}
function revert(stack,other){
 if(!stack.length)return;
 unsaved=true;
 other.push({side,draft:clone(draft)});const item=stack.pop();side=item.side;draft=item.draft;
 toggle('draftSide',side);invalidate()
}
function markOrigin(obj){
 const pts=obj.points;
 obj.startDate=rows[pts[0][0]]?.date;
 obj.endDate=rows[pts.at(-1)[0]]?.date;
}
function addPoint(i,p){
 const last=activeDraft().points.at(-1);
 if(last&&i<=last[0])return toast('Place the next point farther to the right.');
 remember();unsaved=true;activeDraft().points.push([i,p]);markOrigin(activeDraft());activeDraft().arrow=null;invalidate()
}
function movePoint(k,i,p){
 const obj=activeDraft(),pts=obj.points;
 if(i<=(pts[k-1]?.[0]??-1)||i>=(pts[k+1]?.[0]??rows.length))return;
 unsaved=true;pts[k]=[i,p];markOrigin(obj);if(k===pts.length-1)obj.arrow=null;invalidate()
}
function prediction(i,p){
 const obj=activeDraft();
 if(obj.points.length<3)return toast('Draw at least 3 points first.');
 const [x,y]=obj.points.at(-1);
 if(i<=x||(side==='up'?p<=y:p>=y))return toast('Place the arrow to the '+(side==='up'?'upper':'lower')+' right of the last point.');
 remember();unsaved=true;obj.arrow=[i,p];invalidate();setTool('pan')
}
// Accessible alternative to placing pivots on the chart.
function editPoints(){
 if(!rangeValid)return toast('Choose a valid period first.');
 const obj=activeDraft();
 const pointRow=([index,price]=[])=>'<div class="row pointRow"><input type="date" aria-label="Pivot date" min="'+rows[0].date+'" max="'+rows.at(-1).date+'" value="'+(rows[index]?.date||'')+'" required>'+
  '<input type="number" aria-label="Pivot price in USD" min="0.001" step="any" placeholder="Price" value="'+(price??'')+'" required>'+
  '<button type="button" class="icon" aria-label="Remove point">'+icon('trash')+'</button></div>';
 modal(directionName(side)+' pivots','<p>Enter daily dates in order and prices in USD. Use at least three points over '+minSpan()+' days. Editing resets the prediction arrow.</p>'+
  '<form id="pointForm"><div id="pointRows">'+(obj.points.length?obj.points:[[],[],[]]).map(pointRow).join('')+'</div>'+
  '<button type="button" class="textAction" id="addPivot">+ Add point</button><p id="pointError" class="warn" role="alert"></p>'+
  '<button class="btn primary">Apply points</button></form>');
 $('pointRows').onclick=e=>e.target.closest('button')?.closest('.pointRow').remove();
 $('addPivot').onclick=()=>{
  $('pointRows').insertAdjacentHTML('beforeend',pointRow());
  $('pointRows').lastElementChild.querySelector('input').focus()
 };
 $('pointForm').onsubmit=e=>{
  e.preventDefault();
  const points=all('.pointRow').map(line=>{
   const [date,price]=line.querySelectorAll('input');
   return [rows.findIndex(row=>row.date===date.value),price.valueAsNumber];
  });
  if(points.length<3||points.at(-1)[0]-points[0][0]<minSpan()||points.some(([i],k)=>i<0||k&&i<=points[k-1][0])||
    !normalize(points.map(p=>p[1]))){
   $('pointError').textContent='Use 3 or more ascending dates over at least '+minSpan()+' days and two different prices.';return;
  }
  remember();unsaved=true;obj.points=points;obj.arrow=null;markOrigin(obj);
  $('modal').close();invalidate();focusDraft();setTool('draw')
 };
}
$('editPoints').onclick=editPoints;
function templatePoints(kind,d){
 if(builtins[kind]?.rule)return [];
 return builtins[kind]?.[d]||shapes[kind].map((p,i)=>[i*6,d==='up'?p:1-p]);
}
function templates(){
 const kind=value('pattern');
 if(custom()){
  const out=[];
  for(const d of ['up','down']){
   const {points}=draft[d];if(!points.length)continue;
   if(points.length<3||points.at(-1)[0]-points[0][0]<minSpan())throw Error(directionName(d)+' needs at least 3 points over '+minSpan()+' days. Finish or clear this sketch.');
   if(remote()&&points.length>128)throw Error('Use up to 128 points per direction.');
   if(!normalize(points.map(p=>p[1])))throw Error('Draw at least two different price levels.');
   if(points.at(-1)[0]-points[0][0]>=rows.length)throw Error('Choose a longer period for this pattern.');
   out.push({dir:d,points:clone(points)})
  }
  if(!out.length)throw Error('Select the zigzag tool and mark at least 3 points on the chart.');
  return out
 }
 return ['up','down'].filter(d=>d===dir||dir==='both').map(d=>({
  dir:d,points:templatePoints(kind,d)
 }))
}
function syncStorage(){
 if(remote())return;
 try{
  versions=JSON.parse(localStorage.getItem(userStorageKey('backsketch.strategies'))||'[]');
  const old=localStorage.getItem(userStorageKey('backsketch.strategies'))===null?JSON.parse(localStorage.getItem(userStorageKey('backsketch.v1'))||'[]'):[];
  old.forEach((entry,i)=>{
   if(!versions.some(x=>x.id==='v1-'+i)){
    const draft=newPair();draft[entry.dir].points=entry.points;
    versions.push({name:entry.name,id:'v1-'+i,version:1,draft})
   }
  })
 }catch{versions=[]}
}
async function save(){
 if(saving||!rangeValid)return toast('Choose a valid period first.');
 const token=revision;
 try{
  templates();const name=value('strategyName').trim();
  if(!name){$('strategyName').focus();throw Error('Give the strategy a name.')}
  const normalized=clone(draft);
  for(const obj of Object.values(normalized)){
   if(!obj.points.length)continue;
   const start=obj.points[0][0];obj.startDate??=rows[start]?.date;obj.endDate??=rows[obj.points.at(-1)[0]]?.date;obj.points.forEach(p=>p[0]-=start);if(obj.arrow)obj.arrow[0]-=start
  }
  if(remote()){
   saving=true;updateRun();
   const previous=versions.find(v=>v.id===editing);
   // A rename or a removed side needs a new strategy: PRD has no rename/delete endpoint.
   const compatible=previous&&previous.name===name&&['up','down'].every(k=>!previous.draft[k].points.length||normalized[k].points.length);
   const saved=await api.save({name,draft:normalized,id:compatible?editing:null,slots:compatible?previous.slots:null},marketController.signal);
   if(!remote())return;
   versions=[{...saved,name,updated:Date.now(),draft:normalized,remote:true},...versions.filter(v=>v.id!==saved.id)];
   if(token===revision){
    editing=saved.id;editingVersion=saved.version;unsaved=false;sync();
    $('error').textContent='';
   }
   toast('Saved '+name+' · v'+saved.version);return;
  }
  const id=editing||Date.now().toString(36),version=1+Math.max(0,...versions.filter(t=>t.id===id).map(t=>t.version),...runs.filter(r=>r.kind==='custom'&&r.editing===id).map(r=>r.editingVersion||0));
  const next=[{id,version,name,updated:Date.now(),draft:normalized},...versions];
  try{localStorage.setItem(userStorageKey('backsketch.strategies'),JSON.stringify(next))}catch{throw Error('Allow local storage to save strategies.')}
  versions=next;editing=id;editingVersion=version;unsaved=false;sync();toast('Saved '+name+' · v'+version+' in Strategies');$('error').textContent=''
 }catch(e){$('error').textContent=e.message;toast(e.message)}
 finally{saving=false;updateRun();if(!$('strategies').hidden)library()}
}
async function localReport(saved,signal){
 const {rows,patterns,kind,threshold,horizon,move}=saved;
 const matches=location.protocol==='file:'||!window.Worker?
  scan(rows,patterns,kind,threshold,horizon,move):
  await new Promise((resolve,reject)=>{
   const worker=new Worker('scan-worker.js');
   const stop=()=>{worker.terminate();signal.removeEventListener('abort',abort)};
   const abort=()=>{stop();reject(signal.reason)};
   signal.addEventListener('abort',abort);
   worker.onerror=()=>{stop();reject(Error('Cannot load the local scanner. Check your connection and retry.'))};
   worker.onmessage=({data})=>{stop();if(data.error)reject(Error(data.error));else resolve(data.matches)};
   worker.postMessage({rows,patterns,kind,threshold,horizon,move});
  });
 return {matches,total:summarize(matches),up:summarize(matches.filter(m=>m.dir==='up')),down:summarize(matches.filter(m=>m.dir==='down'))};
}
async function run(manual=false){
 if(!canRun())return;
 const token=++revision;
 let started=false;
 try{
  if(!$('matchSetting').hidden&&!$('thresholdNumber').validity.valid){
   throw Error('Enter a whole match score from '+$('threshold').min+' to 100.');
  }
  const patterns=templates();
  for(const id of ['horizon','move'])if(!$(id).checkValidity())throw Error(id==='move'?'Enter a minimum move from 0 to 999% in 0.1 steps.':'Choose a whole number from 1 to 365 days.');
  const kind=value('pattern'),name=custom()?value('strategyName').trim()||'Custom pattern':$('pattern').selectedOptions[0].text;
  const horizon=+value('horizon'),threshold=+value('threshold'),move=+value('move');
  if(remote()&&![7,14,30].includes(horizon))throw Error('Choose 7, 14 or 30 days.');
  const required=remote()?0:1+Math.max(...patterns.map(p=>Math.min(...candidateDurations(p.points.at(-1)[0]-p.points[0][0]))));
  if(!remote()&&rows.length<required)throw Error('Insufficient data. This pattern needs at least '+required+' daily prices. Select a longer period.');
  if(remote()&&custom()&&(!editing||unsaved||editingVersion!==versions.find(v=>v.id===editing)?.version)){
   throw Error('Save this sketch as the latest version before running a server test.');
  }
  const saved={kind,rule:builtins[kind]?.rule,name,dir,horizon,threshold,move,period,side,editing,editingVersion,unsaved,draft:clone(draft),source,rows,dataset,patterns,meta};
  if(remote()&&custom())saved.slots=versions.find(v=>v.id===editing).slots;
  scanController=new AbortController();
  const signal=scanController.signal;
  matchYear=null;
  started=busy=true;current=selected=null;guide();chart.draw();updateRun();
  $('retry').hidden=true;$('error').textContent='';
  $('summary').setAttribute('aria-busy','true');
  $('summary').innerHTML=blank('Scanning…','Checking '+num(rows.length,0)+' daily prices across '+patterns.length+' direction'+(patterns.length===1?'':'s')+'.');
  table();
  const result=remote()?await api.run(saved,custom()?editing:builtins[kind].id,signal):await localReport(saved,signal);
  if(token!==revision||signal.aborted)return;
  busy=false;
  const report={...saved,...result};
  activeReport=report;reportSide='all';sortMatches={key:'end',direction:-1};
  runs.unshift(report);runs=runs.slice(0,50);current=report;dirty=false;
  panel='matches';$('filter').value='all';selected=null;
  if(custom())setTool('pan');
  fit();summary();table();
  if(openComparison&&workspaceMode==='backtest'&&report.matches.length){
   compareShape=true;chart.overlay=false;
   selectMatch(report.matches[0]);
  }
  openComparison=false;
  if($('results').open)historyView();
  if(manual&&workspaceMode==='backtest'){
   $('setupSheet').close();
   showDock('results',true,mobileLayout.matches);
  }
 }catch(e){
  if(token!==revision)return;
  $('error').textContent=e.message;
  if(mobileLayout.matches&&workspaceMode==='backtest'){
   if(manual)openSetup();
   else toast(e.message);
  }
  $('retry').hidden=!started;
  if(started){busy=false;summary();table()}
  else toast(e.message)
 }finally{
  if(token===revision){busy=false;updateRun();$('summary').setAttribute('aria-busy','false')}
 }
}
function summary(){
 if(custom()&&!current&&!busy){renderSketch();return}
 if(!current){
  $('summary').innerHTML=runs.length?'':blank('Ready to test','Run a backtest to see how often the price moved in the expected direction.');
  return
 }
 $('summary').innerHTML=scoreBlock(current)+summaryNotes(current)+performanceByYear(current);
 const annual=$('yearPerformance');
 if(annual)annual.ontoggle=()=>{
  if(annual.open&&!mobileLayout.matches)annual.scrollIntoView({block:'start'});
 };
}
// Keep previous numbers tied to their original inputs. Never use them as chart markers.
function showLastRun(){
 const last=runs[0];
 $('lastRun').hidden=!!current||!last;
 if($('lastRun').hidden)return;
 const criteria=(horizon,rule,threshold,move)=>[
  horizon+(Number(horizon)===1?' day':' days'),rule?'OHLC rule':threshold==null?'Invalid match score':'Match ≥ '+threshold+'/100',
  Number(move)?'Move ≥ '+move+'%':''
 ].filter(Boolean).join(' · ');
 $('lastRunTitle').textContent='Last run · '+runName(last)+' · '+criteria(last.horizon,last.rule,last.threshold,last.move);
 const t=last.total;
 const score=t.evaluated?pct(t.accuracy,1)+' · '+t.correct+' / '+t.evaluated+' correct':'No evaluated matches';
 $('lastRunScore').textContent=score+' · '+fmt(last.rows[0].date)+' – '+fmt(last.rows.at(-1).date);
 $('pendingRun').textContent=(busy?'Testing':'New setup')+' · '+$('compactPattern').textContent+
  ' · '+criteria(value('horizon')||'—',builtins[value('pattern')]?.rule,$('thresholdNumber').validity.valid?value('threshold'):null,value('move'))+(busy?'':' · Not tested');
}
$('reviewLast').onclick=()=>{
 activeReport=runs[0];reportSide='all';$('results').open=true;historyView();
 $('report').scrollIntoView({block:'start'});
};
// Runs are immutable. Reuse a single ordered subset while panning, drawing and stepping through results.
let displayed=null,matchYear=null;
function filtered(){
 if(!current)return [];
 const f=value('filter');
 if(displayed?.run===current&&displayed.filter===f&&displayed.year===matchYear&&displayed.sort===sortMatches)return displayed.matches;
 const matches=orderMatches(current.matches.filter(m=>
  (!matchYear||current.rows[m.end].date.startsWith(matchYear))&&
  (f==='all'||f===m.dir||f==='right'&&m.correct===true||f==='wrong'&&m.correct===false||f==='unknown'&&m.correct===null)));
 displayed={run:current,filter:f,year:matchYear,sort:sortMatches,matches};
 return matches
}
const thead=fields=>'<table><thead><tr>'+fields.map(s=>'<th>'+s+'</th>').join('')+'</tr></thead><tbody>';
const td=fields=>fields.map(s=>'<td>'+s+'</td>').join('');
const outcome=m=>m.correct===null?'Unresolved':m.correct?'Correct':'Incorrect';
function patternTrace(m){
 const trace=sampled(rows.slice(m.start,m.end+1).map(r=>r.price));
 if(!trace)return '';
 const points=trace.map((price,i)=>[1+2*i,21-Math.round(price*19)]);
 return '<svg width="64" height="24" viewBox="0 0 64 24" aria-hidden="true">'+poly(points,chartInk,1.5)+'</svg>';
}
// Price activity depends on the selected data, even when a change clears the last report.
let heatPreview;
function syncHeatmap(){
 if(heatPreview?.rows!==rows)heatPreview={rows,meta,source,matches:[]};
 $('viewHeat').hidden=workspaceMode==='live'||!ready;
 $('viewHeat').setAttribute('aria-controls',remote()?'futuresBoard':'heatmap chartHeatmap');
 liquidity.sync(ready&&rows.length ? current||heatPreview : null);
}
function table(){
 showLastRun();
 $('resultActions').hidden=!current||workspaceMode==='live';
 comparisons.sync(current);
 syncHeatmap();
 if(workspaceMode==='backtest'&&dockOpen&&dockPane==='chain')chain.show(current);
 const composing=custom()&&!current&&!busy;
 const firstMatch=current&&filtered()[0];
 $('quickReplay').hidden=!firstMatch;
 if(firstMatch){
  const date=fmt(rows[firstMatch.end].date);
  $('quickReplay').querySelector('span').textContent=date;
  $('quickReplay').setAttribute('aria-label','Replay '+directionName(firstMatch.dir).toLowerCase()+' match confirmed '+date);
 }
 all('#summary [data-outcome]').forEach(button=>{
  button.setAttribute('aria-pressed',String(panel==='matches'&&button.dataset.outcome===value('filter')))
 });
 $('runDescription').textContent=current?runName(current)+' · '+current.horizon+(current.horizon===1?' day':' days'):'';
 updateRunContext();
 $('draftSheet').hidden=!composing;document.querySelector('.matches').hidden=composing||(!current&&runs.length>0);
 if(composing)return;
 const target=$('table'),stats=panel==='metrics';
 $('yearFilter').hidden=!matchYear||stats;
 if(matchYear)$('yearFilter').querySelector('strong').textContent='Confirmed in '+matchYear;
 all('[data-market-year]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.marketYear===matchYear)));
 $('filter').hidden=stats;$('export').hidden=stats;$('export').disabled=!current||!filtered().length;
 all('[data-panel]').forEach(b=>{
  b.classList.toggle('on',b.dataset.panel===panel);
  b.setAttribute('aria-pressed',String(b.dataset.panel===panel));
 });
 $('count').textContent=current?current.matches.length:'0';
 if(busy){target.innerHTML=blank('Finding matches…','Results will appear here.');return}
 if(!current){target.innerHTML=blank('No active test','Run a backtest with your current settings to inspect its results.');return}
 const {matches,up,down,total,patterns}=current;
 const ends=new Map(),conflicts=new Set(),indices=new Map();
 matches.forEach((m,i)=>{
  if(ends.has(m.end)&&ends.get(m.end)!==m.dir)conflicts.add(m.end);
  ends.set(m.end,m.dir);indices.set(m,i);
 });
 if(stats){
  const data=[['Matches','found'],['Evaluated','evaluated'],['Correct','correct'],['Incorrect','incorrect'],['Unresolved','unresolved'],['Directional accuracy','accuracy'],['Mean price change','mean'],['Median price change','median']];
  const formatted=(group,key)=>key==='accuracy'?pct(group[key]):['mean','median'].includes(key)?signed(group[key]):group[key];
  const overlaps=matches.filter((m,i)=>m.start<=matches[i+1]?.end).length;
  target.innerHTML=thead(['Metric','Bullish','Bearish','Combined'])+data.map(([title,key])=>'<tr>'+td([title,formatted(up,key),formatted(down,key),['mean','median'].includes(key)?'—':patterns.length<2?'Incomplete':formatted(total,key)])+'</tr>').join('')+'</tbody></table>'+
   '<p class="note">'+overlaps+' matches overlap an earlier window. '+conflicts.size+' dates have conflicting directions. Each direction is evaluated separately. Price changes are measured in USD percentage terms over '+current.horizon+' days.</p>';return
 }
 const subset=filtered();
 $('count').textContent=subset.length===matches.length?matches.length:subset.length+' / '+matches.length;
 if(!subset.length){target.innerHTML=blank(matches.length?'No matches in this filter':'No matching patterns',matches.length?'Choose another filter.':current.rule?'Try a longer period or another method.':'Try a longer period, a shorter pattern or a lower similarity threshold.');return}
 target.innerHTML=sortableHead(['Confirmation','Pattern start','Direction',current.rule?'Signal':'Similarity','After '+current.horizon+' days','Outcome'])+subset.map(m=>{
  const c=m.correct===null?'':m.correct?'up':'down';
  return '<tr data-match="'+indices.get(m)+'" class="'+(m===selected?'selected':'')+'">'+td([
   '<button>'+fmt(rows[m.end].date)+'</button>',fmt(rows[m.start].date),
   '<span class="'+m.dir+'">'+directionName(m.dir)+'</span>'+(conflicts.has(m.end)?' · Conflict':''),
   '<span class="similarity">'+patternTrace(m)+(current.rule?'Rule':shapeScore(m.score))+'</span>','<span class="'+cls(m.change)+'">'+signed(m.change)+'</span>','<span class="badge '+c+'">'+outcome(m)+'</span>'
  ])+'</tr>'
 }).join('')+'</tbody></table>'
}
function inspector(m){
 const list=filtered(),i=list.indexOf(m),at=rows[m.end+current.horizon];
 const outcomeClass=m.correct===null?'':m.correct?'up':'down';
 $('inspector').innerHTML='<div class="between"><div class="row"><strong>'+directionName(m.dir)+'</strong><span class="badge '+outcomeClass+'">'+outcome(m)+'</span><span class="sub">'+(current.rule?'OHLC rule':shapeScore(m.score)+' match')+'</span></div>'+
  '<div class="row pager"><button id="replay" class="textAction">'+icon('play')+' Replay</button><button class="compare" '+(current.rule?'hidden':'')+' aria-pressed="'+compareShape+'" title="Compare the pattern and template on a 0–1 scale through confirmation.">Compare shape</button><button class="icon" aria-label="Previous match" data-step="-1" '+(i<1?'disabled':'')+'>‹</button><span>'+(i+1)+' / '+list.length+'</span><button class="icon" aria-label="Next match" data-step="1" '+(i>=list.length-1?'disabled':'')+'>›</button><button class="icon" aria-label="Close match" data-step="0">'+icon('close')+'</button></div></div>'+
  '<div class="milestones"><div>Pattern start<b>'+fmt(rows[m.start].date)+'</b></div>'+
  '<div>Confirmation<b>'+fmt(rows[m.end].date)+'</b>$'+num(rows[m.end].price)+'</div>'+
  '<div>Day '+current.horizon+'<b>'+fmt(dateStr(Date.parse(rows[m.end].date)+current.horizon*day))+'</b>'+(at?'$'+num(at.price):'Outside period')+'</div>'+
  '<div>Change<b class="'+cls(m.change)+'">'+signed(m.change)+'</b></div></div><div id="detailStatus" class="sub"></div>';
}
$('inspector').onclick=e=>{
 if(e.target.closest('#replay'))return replay(current,selected);
 if(e.target.closest('.compare')){
  compareShape=!compareShape;chart.overlay=true;e.target.closest('.compare').setAttribute('aria-pressed',String(compareShape));
  chart.draw();return;
 }
 const button=e.target.closest('[data-step]');if(!button)return;
 const step=+button.dataset.step;
 if(!step){fit();$('fit').focus({preventScroll:true});return}
 const list=filtered();selectMatch(list[list.indexOf(selected)+step]);
 const next=$('inspector').querySelector('[data-step="'+step+'"]');
 (next.disabled?$('inspector').querySelector('[data-step="0"]'):next).focus({preventScroll:true});
};
function filterMatches(filter){
 panel='matches';$('filter').value=filter;
 fit();
 if(matchYear){
  const inYear=row=>row.date.startsWith(matchYear);
  chart.set(rows.findIndex(inYear),rows.findLastIndex(inYear));
 }
 table();$('table').scrollTop=0
}
$('clearYear').onclick=()=>{
 matchYear=null;filterMatches('all');
 $('filter').focus({preventScroll:true});
};
$('quickReplay').onclick=()=>{
 const match=filtered()[0];
 if(match)replay(current,match)
};
$('summary').onclick=e=>{
 const yearButton=e.target.closest('[data-market-year]');
 if(yearButton){
  matchYear=yearButton.dataset.marketYear;
  filterMatches('all');
  $('clearYear').focus({preventScroll:true});
  $('yearFilter').scrollIntoView({block:'start'});
  return;
 }
 const outcomeFilter=e.target.closest('[data-outcome]');
 if(outcomeFilter){
  matchYear=null;
  filterMatches(outcomeFilter.getAttribute('aria-pressed')==='true'?'all':outcomeFilter.dataset.outcome);
  $('table').scrollIntoView({block:'nearest'});
  return;
 }
 if(!e.target.closest('#inspectFirst'))return;
 panel='matches';matchYear=null;if(!filtered().length)$('filter').value='all';
 table();selectMatch(filtered()[0]);
};
async function selectMatch(m){
 if(!m||!current)return;
 if(!filtered().includes(m)){matchYear=null;filterMatches('all')}
 detailController?.abort();
 selected=m;tool='pan';setTool('pan');
 chart.focus(Math.max(0,m.start-6),Math.min(rows.length-1,m.end+current.horizon+5));
 for(const tr of all('[data-match]')){
  const focused=current.matches[tr.dataset.match]===m;
  tr.classList.toggle('selected',focused);
  if(focused){
   const top=tr.getBoundingClientRect().top-$('table').getBoundingClientRect().top;
   if(top<40||top+tr.offsetHeight>$('table').clientHeight)$('table').scrollTop+=top-42;
  }
 }
 inspector(m);
 document.querySelector('.station').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'nearest'});
 if(current.id){
  detailController=new AbortController();
  const status=$('detailStatus');
  status.textContent='Checking match details…';
  try{
   await api.detail(current,m,detailController.signal);
   status.textContent='';
  }catch(e){
   if(selected!==m)return;
   status.textContent=e.message+' ';
   const retry=document.createElement('button');retry.className='textAction';retry.textContent='Retry';
   retry.onclick=()=>selectMatch(m);status.append(retry);
  }
 }
}
function exportData(){
 const data=filtered();if(!data.length)return;
 const head=['source','pair','start_date','confirmation_date','direction','similarity_pct','horizon_days','min_move_pct','threshold_pct','confirmation_price','evaluation_date','evaluation_price','change_pct','outcome'];
 const csv=[head,...data.map(m=>{
  const end=rows[m.end],at=rows[m.end+current.horizon];
  return [source,'SOL/USD',rows[m.start].date,end.date,directionName(m.dir),m.score?.toFixed(3),current.horizon,current.move,current.rule?null:current.threshold,end.price,at?.date,at?.price,m.change,outcome(m)]
 })].map(row=>row.join(',')).join('\r\n');
 const url=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));
 const a=document.createElement('a');a.href=url;a.download='Xemem-'+(source.startsWith('Simulated')?'simulation':remote()?'api':'import')+'-SOLUSD.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),8000)
}
function restore(i){
 const r=runs[i];if(!r)return;dataset=r.dataset;source=r.source;rows=r.rows;setBounds();
 $('from').value=rows[0].date;$('to').value=rows.at(-1).date;
 $('horizon').value=r.horizon;$('move').value=r.move;$('threshold').value=r.threshold;
 side=r.side;editing=r.kind==='custom'?r.editing:null;editingVersion=r.kind==='custom'?r.editingVersion:null;draft=r.kind==='custom'?clone(r.draft):newPair();unsaved=r.kind==='custom'&&r.unsaved;past=[];future=[];
 $('strategyName').value=r.kind==='custom'?r.name:'';
 setPeriod(r.period);initMethod(r.kind,r.dir);current=r;dirty=false;
 sortMatches={key:'end',direction:-1};
 panel='matches';$('filter').value='all';setTool('pan');fit();summary();table();go('workspace');showDock('results')
}
function help(){
 modal('Xemem guide','<h3>Find a shape</h3><p>Choose a built-in strategy or use the zigzag tool to mark three or more points over at least '+minSpan()+' days. Press D to draw, P to place the prediction arrow, H to pan or F to fit the chart. Use the left and right arrow keys to step through selected matches.</p><h3>Annotate the chart</h3><p>Open Drawings or use the left toolbar. Click successive anchors or drag to draw. Use the hand to move a drawing, drag a handle to reshape it, or press Escape to cancel. These notes stay separate from the strategy. Switch back to Draw pattern to edit pivots.</p><h3>Test a direction</h3><p>The arrow shows your expected move and does not affect the shape match. Draw bullish and bearish patterns separately. Shape matching uses normalized prices. Similarity is not a probability. OHLC rules check candle and price conditions without a similarity cutoff.</p><h3>Compare methods</h3><p>Finish a test, then choose Compare methods. Select two to nine methods, including saved sketches. For a one-sided sketch, select its direction first. The lines track correct calls divided by evaluated calls over time.</p><h3>Read the results</h3><p>A correct call must move beyond the minimum in your chosen direction. A flat price is incorrect. Missing future prices are unresolved and excluded from accuracy. Combined accuracy divides all correct calls by all evaluated calls. Accuracy measures price direction only. It does not estimate profit or account for trading costs. Choose an outcome in Test summary to filter matches. Replay follows the first match in the current sort order.</p><p>Backtests use daily SOL/USD. The liquidation heatmap uses separate five-minute Binance SOL/USDT perpetual data. Demo prices are simulated. Xemem does not place trades.</p>')
}
function importer(){

 if(!ready||loading||saving)return;
 if(remote()){
  modal('Market data','<p>'+sourceCredit({meta})+' · SOL/USD · 1D · UTC</p><p>'+fmt(meta.actual_start)+' – '+fmt(meta.actual_end)+'<br>'+esc(meta.price_kind.toUpperCase())+' · '+num(dataset.length,0)+' daily prices</p><p>Reloading or changing data mode clears this tab’s test history. Saved strategies stay with their original data mode.</p><div class="row"><button id="refreshAPI" class="outline">Reload data</button><button id="useDemo" class="outline">Use simulation</button></div>');
  $('refreshAPI').onclick=()=>{$('modal').close();protectDraft(loadServer)};
  $('useDemo').onclick=()=>{$('modal').close();protectDraft(()=>boot())};
  return;
 }
 modal('Daily SOL/USD data','<p>Current source · <b>'+source+'</b><br>'+fmt(dataset[0].date)+' – '+fmt(dataset.at(-1).date)+' UTC</p><p>Choose a CSV with <b>date,price</b> or <b>date,open,high,low,close</b> columns. Use YYYY-MM-DD, one completed day per row, oldest first, with no gaps.</p><p>Use only SOL/USD. Your prices stay in this tab. Changing sources resets the current test.</p><input id="file" type="file" accept=".csv,text/csv" aria-label="SOL/USD CSV"><p class="warn" role="alert" id="fileError"></p>'+
 '<h3>Local simulations</h3><p>Practice with daily candles from a simulated hourly path, or use the original price series. Both are synthetic.</p>'+
 '<div class="row demoOptions"><button id="demo" class="outline" '+(source==='Simulated OHLC'?'disabled':'')+'>OHLC demo</button><button id="priceDemo" class="outline" '+(source==='Simulated data'?'disabled':'')+'>Price-only demo</button></div>');
 if(api){
  const button=document.createElement('button');button.className='outline';button.textContent='Connect to server';
  button.onclick=()=>{$('modal').close();protectDraft(loadServer)};$('contents').append(button);
 }
 $('file').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  try{
   if(file.size>2e6)throw Error('Choose a CSV under 2 MB.');
   const data=parseData(await file.text());if($('modal').open&&$('file')===e.target){$('modal').close();protectDraft(()=>setDataset(data,'Imported CSV'))}
  }catch(err){$('fileError').textContent=err.message}
 };
 $('demo').onclick=()=>{$('modal').close();protectDraft(()=>setDataset(candleDemo(),'Simulated OHLC'))};
 $('priceDemo').onclick=()=>{$('modal').close();protectDraft(()=>setDataset(demoData(),'Simulated data'))}
}
function setDataset(data,name){
 if(remote())return;
 resetDraft();dataset=data;source=name;rows=dataset;past=[];future=[];defaults();$('modal').close();

 toast(num(data.length,0)+' daily prices loaded');
 if(workspaceMode==='backtest')run()
}
function indicators(){
 modal('Moving averages','<p>Overlay averages of daily prices on the chart. These visual references are independent of pattern matching.</p>'+
 studies.map(([name,len,ema,c],i)=>'<label><input type="checkbox" value="'+i+'" '+(chart.studies.has(name)?'checked':'')+'><b style="color:'+c+'">'+name+'</b> '+(ema?'Exponential':'Simple')+' · '+len+' days</label>').join(''));
 $('contents').onchange=e=>{
  if(e.target.type!=='checkbox')return;
  const name=studies[e.target.value][0];if(e.target.checked)chart.studies.add(name);else chart.studies.delete(name);
  $('indicators').classList.toggle('on',chart.studies.size>0);chart.draw()
 }
}
function expand(){
 chart.drawings.closeMenu();
 const active=document.querySelector('.expanded');
 if(active){active.classList.remove('expanded');$('leave')?.remove();return}
 const box=$('backtestChart');
 box.classList.add('expanded');
 const close=document.createElement('button');close.id='leave';close.className='icon';close.title='Exit expanded view';close.setAttribute('aria-label',close.title);close.innerHTML=icon('close');close.onclick=expand;document.querySelector('.zoom').append(close)
}
function newStrategy(){
 protectDraft(()=>{
  side='up';draft=newPair();editing=editingVersion=null;past=[];future=[];unsaved=false;$('strategyName').value='';
  if(!rangeValid)setPeriod(preferredPeriod());
  initMethod('custom');selectSide('setup');$('setupSheet').close();go('workspace')
 })
}
const actions={draw:newStrategy,expand,help,import:()=>{
 futures.close();
 if(workspaceMode==='live')go('workspace');
 importer()
}};
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-do],[data-kind],[data-open],[data-history],[data-match],[data-tool],[data-days],[data-panel]');
 if(!b)return;const d=b.dataset;
 if(d.do)actions[d.do]();
 if(d.kind){
  if(saving||loading)return toast('Please wait for the current request.');
  if(!$('horizon').checkValidity())$('horizon').value='14';
  if(!$('move').checkValidity())$('move').value='0';
  if(!rangeValid)setPeriod(preferredPeriod());
  initMethod(d.kind,d.dir);selectSide('setup');go('workspace');run(true)
 }
 if(d.open!==undefined)protectDraft(()=>{if(!rangeValid)setPeriod(preferredPeriod());initMethod('custom','both',versions[d.open]);selectSide('setup');go('workspace')})
 if(d.history!==undefined){const run=runs[+d.history];protectDraft(()=>restore(runs.indexOf(run)))}
 if(d.match!==undefined)selectMatch(current.matches[+d.match]);
 if(d.tool)setTool(d.tool);
 if(d.days){$('horizon').value=d.days;invalidate()}
 if(d.panel){
  if(d.panel==='metrics'&&matchYear){matchYear=null;filterMatches('all')}
  panel=d.panel;table()
 }
});
document.addEventListener('keydown',e=>{
 if(document.querySelector('dialog[open]')||e.defaultPrevented||workspaceMode==='live'||!$('futuresBoard').hidden)return;
 if(e.key==='Escape'&&document.querySelector('.expanded'))expand();
 else if(e.key==='Escape'&&dockOpen&&dockPane==='compare'&&!$('comparison').hidden)showDock('results');
 if($('workspace').hidden||!custom()||e.target.matches('input,select'))return;
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'){e.preventDefault();if(e.shiftKey)revert(future,past);else revert(past,future)}
});
segmented('direction',v=>{dir=v;toggle('direction',v);invalidate()});
segmented('draftSide',v=>{side=v;toggle('draftSide',side);selected=null;focusDraft();setTool('draw');sync();if(!busy){summary();table()}});
segmented('librarySide',v=>{librarySide=v;library()});
segmented('period',setPeriod);
$('customDates').onclick=()=>setPeriod(period==='custom'?preferredPeriod():'custom');
$('from').onchange=$('to').onchange=()=>setPeriod('custom');
$('pattern').onchange=()=>initMethod(value('pattern'));
$('threshold').oninput=$('horizon').oninput=$('move').oninput=invalidate;
$('thresholdNumber').oninput=e=>{
 const input=e.target;
 if(input.validity.valid)$('threshold').value=input.value;
 invalidate();
};
$('thresholdNumber').onkeydown=e=>{if(e.key==='Enter'&&e.target.reportValidity())e.target.blur()};
$('compactRun').onclick=()=>run(true);
$('reset').onclick=defaults;$('run').onclick=()=>run(true);$('export').onclick=exportData;$('filter').onchange=()=>filterMatches(value('filter'));
$('retry').onclick=()=>run(true);
$('strategyName').oninput=()=>{unsaved=true;invalidate()};
$('less').onclick=()=>chart.zoom(1.7);$('more').onclick=()=>chart.zoom(.58);$('fit').onclick=()=>fit($('fit').textContent!=='Recent');
$('indicators').onclick=indicators;
$('type').onchange=()=>{
 chart.style=value('type');
 chart.draw()
};
$('showTemplate').onclick=()=>{
 chart.overlay=!chart.overlay;chart.draw()
};
$('chartWindow').oninput=e=>{
 const start=+e.target.value;
 chart.set(start,start+chart.last-chart.first)
};
$('save').onclick=save;
$('undo').onclick=()=>{if(!chart.drawings.history(false))revert(past,future)};
$('redo').onclick=()=>{if(!chart.drawings.history(true))revert(future,past)};
$('clear').onclick=()=>{remember();unsaved=true;draft[side]=empty();invalidate()};
function setExpanded(button,expanded,label){
 button.setAttribute('aria-expanded',String(expanded));
 if(label){button.setAttribute('aria-label',label);button.title=label}
}
function updateSidebar(){
 const enabled=workspaceMode==='live'||ready;
 const mobileSetup=mobileLayout.matches&&workspaceMode==='backtest';
 const visible=enabled&&(mobileSetup||sideOpen);
 $('workspaceSide').hidden=!visible;
 $('workspace').classList.toggle('sidebarClosed',!visible);
 $('compactSetup').hidden=!mobileSetup||!enabled;
 $('toggleSide').hidden=mobileSetup;
 setExpanded($('toggleSide'),visible,visible?'Hide panel':'Show panel');
}
// A single settings form retains draft, zoom and selection across breakpoints.
function placeSetup(){
 const sheet=$('setupSheet');
 if(mobileLayout.matches)sheet.append($('backtestSide'));
 else{
  sheet.close();
  $('workspaceSide').prepend($('backtestSide'));
 }
 updateSidebar();
}
function openSetup(pane='setup'){
 selectSide(pane);
 if(mobileLayout.matches&&!$('setupSheet').open)$('setupSheet').showModal();
}
function selectSide(pane){
 sideOpen=true;
 $('settingsPane').hidden=$('reset').hidden=pane!=='setup';
 $('strategies').hidden=pane!=='strategies';
 $('showSettings').setAttribute('aria-pressed',String(pane==='setup'));
 $('showStrategies').setAttribute('aria-pressed',String(pane==='strategies'));
 if(pane==='strategies'&&ready)library();
 updateSidebar();
}
function updateRunContext(){
 $('runDescription').parentElement.hidden=!current||$('dockResults').hidden;
}
function renderDock(){
 const liveMode=workspaceMode==='live';
 const expanded=liveMode?liveDockOpen:dockOpen;
 $('dockBody').hidden=!expanded;
 $('dockLive').hidden=!liveMode||!expanded;
 $('dockResults').hidden=liveMode||!expanded||dockPane!=='results';
 updateRunContext();
 $('dockCompare').hidden=liveMode||!expanded||dockPane!=='compare';
 const chainActive=!liveMode&&expanded&&dockPane==='chain'&&remote()&&ready;
 $('showChain').hidden=liveMode||!remote()||!ready;
 $('dockChain').hidden=!chainActive;
 $('showChain').setAttribute('aria-pressed',String(chainActive));
 chain.sync(liveMode,chainActive,current);
 $('dockHeat').hidden=liveMode||!expanded||dockPane!=='heat';
 $('showResults').setAttribute('aria-controls',liveMode?'dockLive':'dockResults');
 $('showResults').setAttribute('aria-pressed',String(expanded&&(liveMode||dockPane==='results')));
 const compareVisible=!liveMode&&expanded&&dockPane==='compare';
 comparisons.present(compareVisible);
 $('compareMethods').setAttribute('aria-pressed',String(compareVisible));
 $('compareMethods').setAttribute('aria-expanded',String(compareVisible));
 $('viewHeat').setAttribute('aria-pressed',String(!liveMode&&expanded&&dockPane==='heat'));
 $('resultActions').hidden=liveMode||!current;
 setExpanded($('toggleDock'),expanded,expanded?'Collapse results':'Expand results');
 syncHeatmap();
}
function showDock(pane='results',open=true,reveal=false){
 if(workspaceMode==='live')liveDockOpen=open;
 else{dockPane=pane;dockOpen=open}
 renderDock();
 if(open&&workspaceMode==='backtest'){
  if(pane==='compare')comparisons.reveal();
  if(pane==='heat'){
   if(compareShape){
    compareShape=false;
    $('inspector').querySelector('.compare')?.setAttribute('aria-pressed','false');
   }
   liquidity.reveal();
   if(reveal&&innerWidth<=850)$('workPlot').scrollIntoView({block:'nearest'});
  }
  if(pane==='results'&&$('results').open)historyView();
 }
 if(reveal&&open&&pane!=='heat'&&mobileLayout.matches)$('workspaceDock').scrollIntoView({block:'start'});
}
function showMode(mode){
 if(mode==='live')$('setupSheet').close();
 futures.close();
 if(workspaceMode!==mode&&document.querySelector('.expanded'))expand();
 workspaceMode=mode;
 const liveMode=mode==='live';
 $('workspace').dataset.mode=mode;
 $('modeBacktest').setAttribute('aria-pressed',String(!liveMode));
 $('modeLive').setAttribute('aria-pressed',String(liveMode));
 $('connection').hidden=liveMode||ready;
 $('backtestChart').hidden=liveMode||!ready;
 $('backtestSide').hidden=liveMode;
 $('historicalTools').hidden=liveMode||!ready;
 $('historicalQuote').hidden=liveMode;
 $('manageData').disabled=loading;
 $('liveChart').hidden=$('liveSide').hidden=$('liveQuote').hidden=!liveMode;
 syncSpot();
 updateSidebar();renderDock();
 if(liveMode)liveWorkspace.start();
 else{
  liveWorkspace.stop();
  if(ready)chart.draw();
 }
}
function go(page){
 const hash=page==='overview'?'workspace':page;
 if(location.hash!=='#'+hash)location.hash=hash;else route();
}
function route(){
 const key=location.hash.slice(1);
 showMode(key==='live'?'live':'backtest');
 if(workspaceMode==='live'||!ready)return;
 if(key==='strategies')openSetup('strategies');
 if(key==='results'){
  $('results').open=true;
  showDock('results');
 }
 if(key==='onchain'&&remote())showDock('chain',true,true);
 if(key==='heatmap')openHeatmap();
 if(!current&&!dirty&&!busy&&!custom())run();
}
window.addEventListener('hashchange',route);
function resetDraft(){
 unsaved=false;editing=editingVersion=null;draft=newPair();side='up';past=[];future=[];
 $('strategyName').value='';
}
function boot(server=null){
 loading=false;ready=true;resetDraft();runs=[];
 if(!server&&dockPane==='chain')dockPane='results';
 meta=server?.meta||null;builtins=server?.builtins||{};
 dataset=server?.rows||candleDemo();rows=dataset;
 source=remote()?(meta.source==='coingecko'?'CoinGecko':meta.source)+' · API':'Simulated OHLC';
 $('horizon').readOnly=remote();
 $('horizon').title=remote()?'Choose 7, 14 or 30 days below':'';
 $('threshold').min=remote()?0:60;
 if(remote())versions=server.versions;else syncStorage();
 installMethods();
 $('pattern').querySelector('[value=wave]').disabled=remote()&&!builtins.wave;
 $('connection').hidden=true;
 defaults();dirty=false;
 const url=new URL(location.href),params=url.searchParams;
 const example=params.get('pattern');
 openComparison=params.get('view')==='compare'&&['head','double'].includes(example);
 if(url.hash==='#onchain'&&builtins.support_bounce){
  $('horizon').value='7';initMethod('support_bounce');dirty=false;
 }else if(['head','double'].includes(example)&&(!url.hash||['#workspace','#overview'].includes(url.hash))){
  initMethod(example,example==='double'?'up':'down');dirty=false;url.hash='workspace';
 }else if(params.get('mode')==='draw'&&!url.hash){
  initMethod('custom');url.hash='workspace';
 }
 if(params.has('pattern')||params.has('mode')){
  params.delete('pattern');params.delete('mode');params.delete('view');history.replaceState(null,'',url.href);
 }
 route();
}
async function loadServer(){
 ready=false;loading=true;comparisons.close();liquidity.sync(null);revision++;scanController?.abort();detailController?.abort();busy=false;
 marketController?.abort();marketController=new AbortController();
 const {signal}=marketController;
 showMode(workspaceMode);
 const box=$('connection');
 box.innerHTML=blank('Loading SOL/USD…','Checking daily prices and available strategies.');
 try{
  const server=await api.load(signal);
  if(signal.aborted)return;
  if(server.unconfigured){
   loading=false;
   box.innerHTML=blank('Explore Xemem','The server has no cached SOL/USD history yet. Try simulated prices or import a CSV in the workspace. Server backtests require a CoinGecko Pro key on the server.',
    '<div class="actions"><button class="btn primary" id="offline">Use simulated data</button><button class="outline" id="reconnect">Check server again</button></div>');
   $('reconnect').onclick=loadServer;$('offline').onclick=()=>boot();
   return;
  }
  boot(server);
 }catch(error){
  if(signal.aborted)return;
  loading=false;
  box.innerHTML=blank('Market data unavailable',esc(error.message),
   '<div class="actions"><button class="btn primary" id="reconnect">Retry</button><button class="outline" id="offline">Use simulated data</button></div>');
  $('reconnect').onclick=loadServer;$('offline').onclick=()=>boot();
 }
}
chart.drawings=setupDrawings(chart);
const liquidity=setupHeatmap(chart);
chart.heatmap=liquidity;
const futures=setupLiquidations();
const comparisons=setupComparison();
const chain=setupOnchain(apiBase||'/api/v1');
$('showChain').onclick=()=>showDock('chain',true,true);
const liveWorkspace=setupLiveWorkspace(apiBase||'/api/v1',()=>showDock('live',true,true));
$('showSettings').onclick=()=>selectSide('setup');
$('showStrategies').onclick=()=>selectSide('strategies');
$('editSetup').onclick=()=>openSetup();
$('closeSetup').onclick=()=>$('setupSheet').close();
$('setupSheet').onclick=e=>{if(e.target===$('setupSheet')&&e.clientY<$('setupSheet').getBoundingClientRect().top)$('setupSheet').close()};
$('backToChart').onclick=()=>{
 showDock('results',false);
 window.scrollTo({top:0,behavior:'instant'});
 (workspaceMode==='live'?$('modeLive'):$('editSetup')).focus({preventScroll:true});
};
mobileLayout.addEventListener('change',placeSetup);
placeSetup();
$('toggleSide').onclick=()=>{sideOpen=!sideOpen;updateSidebar()};
$('modeBacktest').onclick=()=>go('workspace');
$('modeLive').onclick=()=>go('live');
$('showResults').onclick=()=>showDock('results',true,true);
$('compareMethods').onclick=()=>showDock('compare',true,true);
function openHeatmap(){
 if(remote()){
  if(document.querySelector('.expanded'))expand();
  futures.open();
 }else showDock('heat',true,true);
}
$('showActivity').onclick=()=>{
 futures.close();
 showDock('heat',true,true);
};
$('viewHeat').onclick=()=>{
 if(dockOpen&&dockPane==='heat'&&$('chartHeat').getAttribute('aria-pressed')==='true'){
  liquidity.toggleOverlay(false);
  showDock('heat',false);
 }else openHeatmap();
};
$('toggleDock').onclick=()=>showDock(dockPane,!(workspaceMode==='live'?liveDockOpen:dockOpen));
$('results').addEventListener('toggle',()=>{if($('results').open)historyView()});
setupStudio();
if(api&&!new URLSearchParams(location.search).has('demo')){
 loadServer();if(location.hash==='#live')route();
}else boot();

function userStorageKey(key){
 const user=document.querySelector('meta[name="xemem-user"]')?.content;
 return user&&key?'xemem.'+user+'.'+key:key;
}
