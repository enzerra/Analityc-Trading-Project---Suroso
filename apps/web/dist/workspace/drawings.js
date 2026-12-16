// Technical drawings share the price chart's transform. Only strategy pivots feed the scanner.
function setupDrawings(view){
 const groups=[
  ['lines','Lines & channels',['trend','ray','extended','horizontal','hRay','vertical','channel']],
  ['shapes','Shapes & paths',['rect','ellipse','triangle','arrow','path']],
  ['paint','Freehand',['brush','marker']],
  ['analysis','Analysis & notes',['fib','extension','measure','text']]
 ];
 // Number of anchors, SVG icon, optional shortcut. Freehand tools collect one stroke.
 const tools={
  trend:['Trend line',2,'M6 18 18 6 M6 18a2 2 0 1 1-4 0 2 2 0 1 1 4 0M22 5a2 2 0 1 1-4 0 2 2 0 1 1 4 0','L'],
  ray:['Ray',2,'M6 18 21 3m-6 0h6v6M6 18a2 2 0 1 1-4 0 2 2 0 1 1 4 0'],
  extended:['Extended line',2,'M2 22 22 2M9 17l-2-2m10-6-2-2'],
  horizontal:['Horizontal line',1,'M2 12h8m4 0h8M14 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0'],
  hRay:['Horizontal ray',1,'M6 12h16M6 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0'],
  vertical:['Vertical line',1,'M12 2v8m0 4v8M14 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0'],
  channel:['Parallel channel',3,'M2 12 19 3M5 21l17-9M6 15l3-1.6m3.5-1.8L16 10'],
  rect:['Rectangle',2,'M6 5h15v11M3 8v11h15M2 4h4v4H2zM18 16h4v4h-4z','R'],
  ellipse:['Ellipse',2,'M22 12a10 7 0 1 1-20 0 10 7 0 1 1 20 0Z'],
  triangle:['Triangle',3,'M3 20 11 4l10 16Z'],
  arrow:['Arrow',2,'M3 20 20 3m-11 0h11v11'],
  path:['Polyline',-1,'M2 17 8 6l7 11 7-14M6 4h4v4H6zM13 15h4v4h-4z'],
  brush:['Brush',0,'M8 15Q6 11 17 3q3-2 4 0t-10 14M8 15c-5-1-3 4-6 5 5 2 10 0 9-3z','B'],
  marker:['Highlighter',0,'M4 16 15 3l6 5-11 13ZM2 22l3-5 4 4Z'],
  fib:['Fib retracement',2,'M3 4h18M7 9h14M3 14h18M7 19h14M5 9a1.5 1.5 0 1 1-3 0 1.5 1.5 0 1 1 3 0M5 19a1.5 1.5 0 1 1-3 0 1.5 1.5 0 1 1 3 0'],
  extension:['Fib extension',3,'M2 20 9 10l4 5 8-12M10 3h11M14 8h7M17 13h4'],
  measure:['Measure',2,'M2 15 15 2l7 7L9 22ZM6 11l3 3m0-6 2 2m1-5 3 3','M'],
  text:['Text',1,'M4 7V4h16v3M12 4v16m-4 0h8','T']
 };
 const symbols={
  menu:'M3 4h8M3 9h5M3 14h3M20 4l-11 11-1 5 5-1L24 8ZM17 7l4 4',
  magnet:'M4 4h5v9a3 3 0 1 0 6 0V4h5v9a8 8 0 0 1-16 0ZM4 9h5m6 0h5',
  eye:'M2 12q10-15 20 0-10 15-20 0ZM15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
  lock:'M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3m-4 5v2',
  unlock:'M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0m-4 8v2',
  erase:'M3 14 14 3l7 7-11 11H8l-5-5zM8 9l7 7m-5 5h11',
  check:'M4 12l5 5L20 6',edit:'M3 21l5-1L21 7l-4-4L4 16ZM14 6l4 4',
  copy:'M8 8h12v13H8zM4 16V3h11'
 };
 symbols.hidden=symbols.eye+'M3 3l18 18';
 const glyph=k=>{
  const path=tools[k]?.[2]||symbols[k];
  return path?'<svg class="ico" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="'+path+'"/></svg>':icon(k==='closeMenu'?'close':k);
 };
 const palette=['#18181b','#2359dc','#008269','#ca3e55','#8249c9','#c57408','#1a2942'];
 const svg=view.svg,rail=$('drawRail'),strip=$('drawStrip'),menu=$('drawingMenu'),hint=$('toolHint');
 const station=svg.closest('.station'),title=k=>tools[k]?.[0]||'Eraser';
 const single=(k,name,attr='')=>'<button type="button" class="icon" aria-label="'+name+'" '+attr+'>'+glyph(k)+'</button>';
 const flyout=(k,label,group)=>single(k,label,'data-menu="'+group+'" aria-haspopup="dialog" aria-controls="drawingMenu" aria-expanded="false"');
 const action=(k,label)=>single(k,label,'data-action="'+k+'"');
 const shortcut=k=>single(k,title(k),'data-ink="'+k+'" aria-pressed="false"');
 $('drawingTools').insertAdjacentHTML('afterbegin',glyph('menu'));
 rail.innerHTML=flyout('trend','Line tools','lines')+shortcut('fib')+flyout('rect','Shapes and paths','shapes')+
  flyout('brush','Freehand tools','paint')+shortcut('text')+shortcut('measure')+'<hr>'+
  action('magnet','Snap to candle prices')+flyout('layers','Drawing layers','layers');
 const anchorDay=d=>Date.parse(d.date)/86400000;
 const origin=()=>anchorDay(view.data[0]);
 const sessions=new WeakMap(),limit=100;
 let sheet,mode='',pick=null,pending=[],ghost=null,drag=null,preview=null;
 // Persist the original ink. Only the rendering changes on a dark canvas.
 const darkInks=['var(--label)','#8abaff','var(--green)','var(--red)','#cfafff','#ffc572','#a0b3eb'];
 const isDark=()=>document.documentElement.dataset.theme==='dark';
 const visibleInk=color=>isDark()?darkInks[palette.indexOf(color)]:color;
 window.addEventListener('themechange', refresh);
 let repeat=false,snap=false,open='',trigger=null,muted=false,relative=false;
 let style={color:palette[0],width:2,dash:false};
 const nameOf=d=>d.kind==='text'?d.text:title(d.kind);
 const paintTool=k=>tools[k]?.[1]===0;
 const enabled=()=>!relative&&tool==='pan';
 const inkHistory=()=>!custom()||!!mode||!!pick||tool==='pan'&&sheet.lastEdit;
 function load(){
  if(sheet?.data===dataset)return;
  reset();
  muted=false;
  sheet=sessions.get(dataset);
  if(sheet)return;
  // Never persist imported market files or authenticated work in the shared browser.
  const key=userStorageKey(source==='Simulated OHLC'?'backsketch.draw.ohlc.v1':source==='Simulated data'?'backsketch.draw.close.v1':'');
  sheet={data:dataset,key,items:[],undo:[],redo:[],lastEdit:false};
  sessions.set(dataset,sheet);
  if(!key)return;
  try{
   const saved=JSON.parse(localStorage.getItem(key)||'[]');
   if(Array.isArray(saved))sheet.items=saved.filter(valid).slice(-limit);
  }catch{sheet.key=''}
 }
 function valid(d){
  if(!d||typeof d.kind!=='string'||!Object.hasOwn(tools,d.kind)||!palette.includes(d.color)||![1,2,3,4].includes(d.width))return false;
  const count=tools[d.kind][1],pts=d.points;
  return Array.isArray(pts)&&(count>0?pts.length===count:pts.length>=2&&pts.length<=640)&&
   pts.every(p=>Array.isArray(p)&&p.length===2&&Number.isFinite(p[0])&&Math.abs(p[0])<1e6&&Number.isFinite(p[1])&&p[1]>0&&p[1]<1e12)&&
   (d.kind!=='text'||typeof d.text==='string'&&d.text.length<=64)
 }
 function saveSheet(){
  if(!sheet.key)return;
  try{localStorage.setItem(sheet.key,JSON.stringify(sheet.items))}
  catch{sheet.key='';toast('Storage unavailable. Drawings will last for this session.')}
 }
 function commit(items,next=null){
  if(items.length>limit){toast('Drawing limit reached. Remove a drawing to add more.');return false}
  sheet.undo.push(sheet.items);
  if(sheet.undo.length>50)sheet.undo.shift();
  sheet.items=items;sheet.redo=[];sheet.lastEdit=true;pick=next;
  saveSheet();refresh();return true
 }
 function change(item,patch){
  const next={...item,...patch};
  commit(sheet.items.map(d=>d===item?next:d),next)
 }
 function history(redo){
  if(!sheet||!inkHistory())return false;
  if(relative)return true;
  if(pending.length||drag){cancelDraft();refresh();return true}
  const from=redo?sheet.redo:sheet.undo;
  if(from.length){
   (redo?sheet.undo:sheet.redo).push(sheet.items);
   sheet.items=from.pop();sheet.lastEdit=true;
   mode='';pick=null;muted=false;saveSheet();refresh()
  }
  return true
 }
 function cancelDraft(){pending=[];ghost=drag=preview=null}
 function reset(){
  closeMenu();cancelDraft();pick=null;mode='';hint.hidden=true;
  strip.hidden=true;station.classList.remove('annotating');
 }
 function render(normalized){
  load();relative=normalized;
  if(relative||tool!=='pan'){
   if(mode||pick||open)reset();
   if(tool!=='pan')sheet.lastEdit=false;
  }
  refresh()
 }
 function refresh(){
  if(!sheet)return;
  controls();paint();
  if(open==='layers')layerList()
 }
 function activate(k){
  closeMenu();
  if(relative||!sheet)return;
  if(mode===k){reset();refresh();return}
  if(tool!=='pan')setTool('pan');
  cancelAnimationFrame(view.motion);view.hideTip();
  cancelDraft();pick=null;muted=false;mode=k;refresh()
 }
 function controls(){
  const inUse=!!(mode||pick);
  station.classList.toggle('annotating',inUse);
  const undoInk=inkHistory(),subject=undoInk?'drawing':'sketch';
  for(const [key,stack] of [['undo',undoInk?sheet.undo:past],['redo',undoInk?sheet.redo:future]]){
   const button=$(key);
   button.disabled=!stack.length&&!(key==='undo'&&pending.length);
   button.title=(key==='undo'?'Undo ':'Redo ')+subject;
   button.setAttribute('aria-label',button.title)
  }
  $('clear').hidden=!custom()||inUse;
  $('drawingTools').disabled=relative;
  $('drawingTools').title=relative?'Return to the price chart to annotate':'Drawing tools';
  $('drawingTools').classList.toggle('on',inUse||open==='all');
  rail.querySelectorAll('button').forEach(b=>{
   b.disabled=relative;
   const group=groups.find(g=>g[0]===b.dataset.menu);
   const on=!!(mode&&(b.dataset.ink===mode||group?.[2].includes(mode)))||
    b.dataset.action==='magnet'&&snap||!!(b.dataset.menu&&b.dataset.menu===open);
   b.classList.toggle('on',on);
   if(!b.dataset.menu)b.setAttribute('aria-pressed',String(on));
  });
  const layer=rail.querySelector('[data-menu=layers]');
  layer.dataset.count=sheet.items.length||'';
  layer.setAttribute('aria-label','Drawing layers');
  const hand=document.querySelector('.rail [data-tool=pan]');
  hand.classList.toggle('on',tool==='pan'&&!mode);
  hand.setAttribute('aria-pressed',String(tool==='pan'&&!mode));
  station.classList.toggle('isDrawing',tool!=='pan'||!!mode&&mode!=='erase');
  station.classList.toggle('isErasing',mode==='erase');
  if(!relative&&tool==='pan'){
   svg.style.cursor=mode==='erase'?'cell':mode==='text'?'text':mode?'crosshair':'grab';
   svg.style.touchAction=mode||pick?'none':'pan-y'
  }
  strip.hidden=!inUse;
  if(!inUse)return;
  const selected=pick||style,k=mode||pick.kind;
  const message=mode==='erase'?'Select a drawing to remove it':paintTool(k)?'Drag on the chart':
   k==='text'?'Choose a position':k==='path'?'Add points, then finish':tools[k][1]===1?'Place on the chart':
   pending.length?'Set point '+(pending.length+1)+' of '+tools[k][1]:'Drag or set the first point';
  const dots=palette.map((c,i)=>'<button class="inkDot" data-color="'+c+'" style="--inkColor:'+visibleInk(c)+'" aria-pressed="'+(selected.color===c)+'" aria-label="'+[isDark()?'Foam':'Black','Blue','Teal','Red','Purple','Amber',isDark()?'Periwinkle':'Navy'][i]+'">'+(selected.color===c?glyph('check'):'')+'</button>').join('');
  const width='<select id="strokeSize" aria-label="Stroke width">'+[1,2,3,4].map(n=>'<option value="'+n+'" '+(n===selected.width?'selected':'')+'>'+n+' px</option>').join('')+'</select>';
  const dash='<button class="icon" data-action="dash" aria-label="Dashed line" aria-pressed="'+selected.dash+'"><i></i></button>';
  strip.innerHTML='<b>'+glyph(k)+title(k)+'</b>'+
   (mode?'<span class="inkPrompt" role="status">'+message+'</span>':pick.locked?'<span>Locked</span>':'')+
   (k==='path'&&mode&&pending.length>=2?'<button class="textAction" data-action="finish">Finish</button>':'')+
   (k==='erase'||pick?.locked?'':'<div class="inkColors">'+dots+'</div>'+(k==='text'?'':width+(paintTool(k)?'':dash)))+
   (pick?(canEditText(pick)?action('edit','Edit text'):'')+action(pick.locked?'unlock':'lock',pick.locked?'Unlock drawing':'Lock drawing')+
    (pick.locked?'':action('copy','Duplicate drawing')+action('trash','Delete drawing')):'')+
   action('close',mode?'Cancel drawing':'Deselect drawing');
 }
 const canEditText=d=>d.kind==='text'&&!d.locked;
 // The rail and the larger palette use the same actions, including on touch screens.
 function closeMenu(){
  trigger?.setAttribute('aria-expanded','false');menu.hidden=true;
  open='';trigger=null;hint.hidden=true
 }
 function placePopup(box,button){
  const r=button.getBoundingClientRect(),w=box.offsetWidth,h=box.offsetHeight;
  const railSide=button.closest('.rail')&&innerWidth>700;
  const x=railSide?r.right+10:r.left+(r.width-w)/2;
  let y=railSide?r.top-8:r.bottom+7;
  if(!railSide&&y+h>innerHeight-8&&r.top>h)y=r.top-h-7;
  box.style.left=clamp(x,8,Math.max(8,innerWidth-w-8))+'px';
  box.style.top=clamp(y,8,Math.max(8,innerHeight-h-8))+'px';
 }
 function showMenu(button,group){
  if(open===group&&trigger===button){closeMenu();controls();return}
  closeMenu();open=group;trigger=button;trigger.setAttribute('aria-expanded','true');
  const allTools=group==='all',layers=group==='layers';
  const section=groups.find(g=>g[0]===group);
  const heading=allTools?'Drawing tools':layers?'Drawing layers':section[1];
  menu.className=allTools?'toolCatalog':layers?'layerCatalog':'';
  const headingRow='<div class="inkHeading"><h3 id="drawingTitle">'+heading+'</h3>'+action('closeMenu','Close menu')+'</div>';
  const entries=(allTools?groups:section?[section]:[]).map(([,label,keys])=>
   '<section>'+(allTools?'<h4>'+label+'</h4>':'')+keys.map(k=>{
    const [name,,,key]=tools[k];
    return '<button class="inkOption" data-ink="'+k+'" aria-pressed="'+(mode===k)+'">'+glyph(k)+name+(key?'<kbd>'+key+'</kbd>':'')+'</button>'
   }).join('')+'</section>').join('');
  menu.innerHTML=headingRow+(layers?'<div id="layerBody"></div>':
   '<div class="inkOptions">'+entries+'</div>'+
   (allTools?'<div class="inkFoot"><button data-action="layers">'+glyph('layers')+'Layers ('+sheet.items.length+')</button><button data-ink="erase">'+glyph('erase')+'Eraser</button>'+
    '<button id="repeatDraw" data-action="repeat" aria-pressed="'+repeat+'"><i>'+glyph('check')+'</i>Keep drawing</button></div><p>Drawings are visual notes. Use Draw pattern for a backtest.</p>':'<div class="inkFoot"><button data-action="catalog">'+glyph('menu')+'All drawing tools</button></div>'));
  if(layers)layerList();
  menu.hidden=false;controls();placePopup(menu,button);
  (menu.querySelector('[data-ink],#layerBody button:enabled')||menu.querySelector('button')).focus({preventScroll:true});
 }
 function layerList(){
  const items=sheet.items;
  const body=$('layerBody');if(!body)return;
  const scrolled=body.querySelector('.inkList')?.scrollTop||0;
  const list=items.map((d,index)=>{
   const label=esc(nameOf(d)),date=fmt(d.points[0][0]*86400000);
   return '<div class="inkItem" data-item="'+index+'"><button data-action="select" title="'+label+'"><span style="color:'+visibleInk(d.color)+'">'+glyph(d.kind)+'</span><span>'+label+'<small>'+date+'</small></span></button>'+
    action(d.hidden?'hidden':'eye',d.hidden?'Show drawing':'Hide drawing')+
    action(d.locked?'unlock':'lock',d.locked?'Unlock drawing':'Lock drawing')+
    single('trash','Delete drawing','data-action="trash" '+(d.locked?'disabled':''))+'</div>'
  }).reverse().join('');
  body.innerHTML=(list?'<div class="inkList">'+list+'</div>':'<div class="emptyInk">'+glyph('layers')+'<b>No drawings yet</b><p>Add a line, shape or note on the price chart.</p></div>')+
   '<div class="inkFoot"><button data-action="toggleAll" '+(items.length?'':'disabled')+'>'+glyph(muted?'hidden':'eye')+(muted?'Show all':'Hide all')+'</button><button data-action="clear" '+(items.some(d=>!d.locked)?'':'disabled')+'>'+glyph('trash')+'Clear unlocked</button></div>'+
   '<p>'+(sheet.key?'Saved in this browser for this demo.':'Saved only for this dataset in this tab.')+'</p>';
  if(list)body.querySelector('.inkList').scrollTop=scrolled;
 }
 function editText(item){
  const isNew=!sheet.items.includes(item),original=sheet;
  modal(isNew?'Add chart text':'Edit chart text','<form id="inkTextForm"><label for="inkText">Label</label><input id="inkText" maxlength="64" required autocomplete="off" placeholder="Add a note to this level"><button class="btn primary">'+(isNew?'Add text':'Save changes')+'</button></form>');
  const field=$('inkText');field.value=item.text||'';field.select();
  $('inkTextForm').onsubmit=e=>{
   e.preventDefault();
   const text=field.value.trim();
   if(!text||sheet!==original)return field.focus();
   $('modal').close();
   if(isNew)finish({...item,text});else change(item,{text})
  };
  if(isNew){mode='';refresh()}
 }
 function setStyle(patch){
  style={...style,...patch};
  if(pick&&!pick.locked)change(pick,patch);else refresh()
 }
 function remove(d){
  if(d.locked)return toast('Unlock this drawing first.');
  commit(sheet.items.filter(item=>item!==d),pick===d?null:pick)
 }
 function selectLayer(d){
  closeMenu();
  if(tool!=='pan')setTool('pan');
  cancelDraft();mode='';muted=false;
  if(d.hidden){change(d,{hidden:false});d=pick}
  pick=d;
  const start=Math.round(d.points[0][0]-origin());
  if(start<0||start>=rows.length+(spot?.bars?.length||0))toast('Anchor outside this test period. Choose a wider date range.');
  else if(start<view.first||start>view.last){
   const span=view.last-view.first;
   view.set(start-Math.floor(span/2),start+Math.ceil(span/2))
  }
  refresh()
 }
 function dispatch(e){
  const button=e.target.closest('button');
  if(!button||button.disabled)return;
  hint.hidden=true;
  const {menu:group,ink,action:a,color}=button.dataset;
  if(group)return showMenu(button,group);
  if(ink)return activate(ink);
  if(color)return setStyle({color});
  if(!a)return;
  const row=button.closest('[data-item]'),d=row?sheet.items[+row.dataset.item]:pick;
  switch(a){
   case 'closeMenu':trigger?.focus({preventScroll:true});closeMenu();controls();break;
   case 'repeat':
    repeat=!repeat;button.setAttribute('aria-pressed',String(repeat));controls();break;
   case 'catalog':showMenu(trigger,'all');break;
   case 'layers':showMenu(trigger,'layers');break;
   case 'close':reset();refresh();break;
   case 'magnet':snap=!snap;controls();toast(snap?'Snap to nearest candle price on':'Snap off');break;
   case 'dash':setStyle({dash:!(pick||style).dash});break;
   case 'finish':finish(make(mode,pending));break;
   case 'edit':editText(d);break;
   case 'select':selectLayer(d);break;
   case 'lock':case 'unlock':case 'eye':case 'hidden':{
    const key=a==='eye'||a==='hidden'?'hidden':'locked';
    const updated={...d,[key]:!d[key]};
    if(key==='hidden')muted=false;
    commit(sheet.items.map(item=>item===d?updated:item),pick===d&&!updated.hidden?updated:pick===d?null:pick);
    break
   }
   case 'trash':remove(d);break;
   case 'copy':{
    const offset=view.m.map.span*.045;
    const delta=d.points[0][1]>view.m.map.min+view.m.map.span*.8?-offset:offset;
    const shift=d.kind==='vertical'?(d.points[0][0]>=origin()+view.last?-1:1):0;
    const copy={...d,points:d.points.map(([t,p])=>[t+shift,Math.max(.001,p+delta)])};
    commit([...sheet.items,copy],copy);break
   }
   case 'toggleAll':
    muted=!muted;pick=null;mode='';cancelDraft();refresh();break;
   case 'clear':{
    const original=sheet;
    closeMenu();controls();
    modal('Clear drawings?','<p>This removes the unlocked drawings on this dataset. Locked drawings and strategy pivots stay in place.</p><div class="row"><button class="outline" id="keepInk">Cancel</button><button class="outline" id="clearInk">Clear unlocked</button></div>');
    $('keepInk').onclick=()=>$('modal').close();
    $('clearInk').onclick=()=>{
     $('modal').close();
     if(original!==sheet)return;
     reset();muted=false;commit(sheet.items.filter(item=>item.locked))
    };
    break
   }
  }
 }
 for(const el of [rail,strip,menu,$('drawingTools')])el.addEventListener('click',dispatch);
 strip.onchange=e=>{if(e.target.id==='strokeSize')setStyle({width:Number(e.target.value)})};
 document.addEventListener('pointerdown',e=>{
  hint.hidden=true;
  if(open&&!menu.contains(e.target)&&!trigger.contains(e.target)){closeMenu();controls()}
 },true);
 const reposition=()=>{hint.hidden=true;if(open)placePopup(menu,trigger)};
 window.addEventListener('resize',reposition);
 window.addEventListener('scroll',reposition,{passive:true});
 function showHint(e){
  const b=e.target.closest('button[aria-label]');
  if(!b||open||e.pointerType==='touch'||b.disabled)return;
  const key=b.getAttribute('aria-keyshortcuts')||tools[b.dataset.ink]?.[3];
  hint.textContent=b.getAttribute('aria-label')+(key?'  ·  '+key.toUpperCase():'');
  hint.hidden=false;placePopup(hint,b)
 }
 for(const el of [rail,strip]){
  el.addEventListener('pointerover',showHint);
  el.addEventListener('pointerout',()=>hint.hidden=true)
 }
 document.addEventListener('keydown',e=>{
  if($('backtestChart').hidden||document.querySelector('dialog[open]')||!sheet)return;
  const key=e.key.toLowerCase();
  if(open){
   if(key==='escape'){trigger.focus({preventScroll:true});closeMenu();controls();e.preventDefault()}
   if(key==='tab'){
    const buttons=[...menu.querySelectorAll('button:enabled')],index=buttons.indexOf(document.activeElement);
    buttons[(index+(e.shiftKey?-1:1)+buttons.length)%buttons.length].focus();e.preventDefault()
   }
   if(key!=='escape'&&key!=='tab'&&key!=='enter'&&key!==' ')e.preventDefault();
   return
  }
  if(key==='escape'&&(mode||pick||drag)){e.preventDefault();reset();refresh();return}
  if(e.target.matches('input,select,textarea,[contenteditable]')||relative||e.altKey)return;
  if(e.ctrlKey||e.metaKey){
   if((key==='z'||key==='y')&&history(key==='y'||e.shiftKey))e.preventDefault();
   return
  }
  if(key==='delete'&&pick){e.preventDefault();remove(pick);return}
  if(key==='enter'&&mode==='path'&&pending.length>=2){e.preventDefault();finish(make(mode,pending));return}
  const k=Object.keys(tools).find(k=>tools[k][3]===key.toUpperCase());
  if(k&&!e.repeat){e.preventDefault();activate(k)}
 },true);
 // Store horizontal anchors in UTC days, never viewport pixels or indices into a test slice.
 function position(e,free=false){
  const {x,y,index,price,right,bottom}=view.m;
  let [a,b]=view.pos(e);a=clamp(a,0,right);b=clamp(b,0,bottom);
  const i=index(a),row=view.m.data[i];
  let p=price(b);
  if(snap&&!free){
   const candidates=[row.price,row.open,row.high,row.low].filter(Number.isFinite);
   p=candidates.reduce((best,v)=>Math.abs(y(v)-b)<Math.abs(y(best)-b)?v:best)
  }
  return [origin()+(free?clamp((a-x(0))/(x(1)-x(0)),view.first,view.m.last):i),p]
 }
 const make=(kind,points)=>({kind,points,...style,locked:false,hidden:false});
 function finish(d){
  if(!valid(d))return toast('Check the drawing points.');
  mode=repeat?d.kind:'';cancelDraft();
  if(!commit([...sheet.items,d],repeat?null:d)){mode='';refresh()}
 }
 function down(e){
  if(!enabled()||!sheet)return false;
  if(drag)return true;
  const [a,b]=view.pos(e);
  if(a<0||a>view.m.right||b<0||b>view.m.bottom)return false;
  const node=e.target.closest('[data-drawing]'),d=node?sheet.items[+node.dataset.drawing]:null;
  const handle=e.target.closest('[data-handle]');
  if(mode==='erase'){if(d)remove(d);return true}
  if(!mode&&!d){
   if(pick){pick=null;refresh()}
   return false
  }
  view.hideTip();
  const p=position(e,paintTool(mode));
  if(mode){
   drag={pointer:e.pointerId,x:a,y:b,first:p,stroke:[p]};
   ghost=p;
  }else{
   pick=d;style={color:d.color,dash:d.dash,width:d.width};
   if(d.locked){refresh();return true}
   drag={pointer:e.pointerId,x:a,y:b,first:p,base:d,index:handle?+handle.dataset.handle:-1};
  }
  svg.setPointerCapture(e.pointerId);e.preventDefault();refresh();return true
 }
 function move(e){
  if(!enabled()||!sheet||view.drag||(!mode&&!drag))return false;
  if(mode==='erase'||drag&&drag.pointer!==e.pointerId)return true;
  const [a,b]=view.pos(e),free=paintTool(mode);
  if(!drag&&(a<0||a>view.m.right||b<0||b>view.m.bottom)){leavePlot();return false}
  const p=position(e,free),g=drag;
  if(g){
   g.moved=g.moved||Math.hypot(a-g.x,b-g.y)>3;
   if(g.base){
    if(g.moved){
     const pts=g.base.points,dx=p[0]-g.first[0],dy=view.m.price(b)-view.m.price(g.y);
     const points=g.index<0?pts.map(([t,price])=>[t+dx,Math.max(.001,price+dy)]):pts.map((old,i)=>i===g.index?p:old);
     preview={...g.base,points}
    }
   }else if(free){
    const prev=g.last||[g.x,g.y];
    if(Math.hypot(a-prev[0],b-prev[1])>1.5){
     if(g.stroke.length>=640)g.stroke=g.stroke.filter((_,i)=>i%2===0);
     g.stroke.push(p);g.last=[a,b]
    }
   }
  }
  ghost=p;paint();return true
 }
 function up(e){
  if(!drag||drag.pointer!==e.pointerId)return;
  move(e);
  const g=drag;drag=null;
  if(g.base){
   const next=preview;
   preview=ghost=null;
   if(next&&valid(next))commit(sheet.items.map(d=>d===g.base?next:d),next);
   else refresh();
   return
  }
  const count=tools[mode][1];
  if(count===0){
   if(g.stroke.length>1)finish(make(mode,g.stroke));
   else{ghost=null;refresh()}
   return
  }
  const p=ghost;ghost=null;
  if(mode==='text'){editText(make(mode,[p]));return}
  if(count===1){finish(make(mode,[p]));return}
  if(!pending.length&&g.moved)pending.push(g.first);
  const last=pending.at(-1);
  if(last&&last[0]===p[0]&&Math.abs(view.m.y(last[1])-view.m.y(p[1]))<3){
   if(mode==='path'&&pending.length>=2)finish(make(mode,pending));
   else refresh();
   return
  }
  if(['rect','ellipse','channel','fib'].includes(mode)&&pending.length===1&&last[0]===p[0]){
   toast('Set the second anchor on another day.');refresh();return
  }
  pending.push(p);
  if(pending.length===count||pending.length===640)finish(make(mode,pending));else refresh()
 }
 function cancelPointer(e){
  if(drag?.pointer===e.pointerId){drag=preview=ghost=null;refresh()}
 }
 function leavePlot(){if(!drag&&ghost){ghost=null;paint()}}
 svg.addEventListener('pointerup',up);
 svg.addEventListener('pointercancel',cancelPointer);
 svg.addEventListener('dblclick',e=>{
  if(!mode&&pick&&canEditText(pick)&&e.target.closest('[data-drawing]'))editText(pick)
 });
 // Render into an isolated group. Pointer previews never rebuild the candles or rerun a test.
 function paint(){
  const layer=svg.querySelector('#drawingLayer');
  if(!layer||relative||!view.m)return;
  let html='';
  if(!muted)sheet.items.forEach((d,i)=>{
   if(!d.hidden)html+=figure(d===pick&&preview?preview:d,i,d===pick)
  });
  if(mode&&mode!=='erase'){
   const coords=paintTool(mode)&&drag?drag.stroke:[...pending];
   if(ghost&&!paintTool(mode)){
    if(drag?.moved&&!coords.length&&tools[mode][1]>1)coords.push(drag.first);
    coords.push(ghost)
   }
   if(coords.length){
    const p=coords.at(-1),a=view.m.x(p[0]-origin()),b=view.m.y(p[1]);
    if(!paintTool(mode)){
     html+=poly([[0,b],[view.m.right,b]],'#99999b',1,'stroke-dasharray="3 4" opacity=".6"')+
      poly([[a,0],[a,view.m.bottom]],'#99999b',1,'stroke-dasharray="3 4" opacity=".6"')
    }
    html+=figure(make(mode,coords),-1,true);
    if(!paintTool(mode)){
     const marker=snap?'var(--plot-up,#04745b)':'var(--plot-line,#222224)';
     html+=label(a+12,b-18,'$'+num(p[1]),marker);
     if(mode!=='vertical')html+=label(a-51,view.m.bottom-12,fmt(p[0]*86400000),marker)
    }
   }
  }
  layer.innerHTML=html
 }
 function label(x,y,text,color){
  const {right,bottom}=view.m;
  const width=Math.min(right-2,Math.ceil(text.length*7.25)+15);
  x=clamp(x,1,right-width);y=clamp(y,11,bottom-11);
  return rect(x,y-10,width,20,color,'rx="4"')+txt(x+width/2,y+4,text,'middle','var(--paper)')
 }
 function figure(d,i,active){
  const {x,y,right,bottom}=view.m,start=origin(),kind=d.kind,pts=d.points;
  const screen=pts.map(([day,p])=>[x(day-start),y(p)]);
  const [[a,b],[u,v]=[a,b],[r,s]=[u,v]]=screen;
  const dx=u-a,dy=v-b,free=paintTool(kind);
  const color=visibleInk(d.color);
  const width=kind==='marker'?d.width*6:d.width;
  const dash=d.dash&&!free?'stroke-dasharray="6 4"':'';
  const hit=i>=0?'<g data-drawing="'+i+'" data-kind-ink="'+kind+'" class="inkObject'+(d.locked?' fixedInk':'')+'">':'<g pointer-events="none">';
  let body='',handles='';
  function line(points,options=dash,w=width){
   if(i>=0)body+=poly(points,'transparent',Math.max(14,w),'class="inkHit"');
   body+=poly(points,color,w,options)
  }
  function fill(points,alpha='.09'){
   body+='<polygon points="'+points.join(' ')+'" fill="'+color+'" fill-opacity="'+alpha+'"/>'
  }
  if(kind==='horizontal'||kind==='hRay'){
   line([[kind==='horizontal'?0:a,b],[right,b]]);
   if(b>=0&&b<=bottom&&a<right)body+=label(right-68,b,'$'+num(pts[0][1]),color)
  }else if(kind==='vertical'){
   line([[a,0],[a,bottom]]);
   if(a>=0&&a<right)body+=label(a-46,bottom-13,fmt(pts[0][0]*86400000),color)
  }else if(kind==='text'&&d.text){
   const size=14,available=Math.max(5,Math.floor(right/8)-2);
   const lines=d.text.match(new RegExp('.{1,'+available+'}','gu'))||[d.text];
   const w=Math.min(right,Math.max(...lines.map(t=>Array.from(t).length))*8+14);
   const tx=clamp(a,0,right-w),ty=clamp(b-13,1,Math.max(1,bottom-lines.length*18-8));
   if(a>=0&&a<=right&&b>=0&&b<=bottom){
    body+=rect(tx,ty,w,lines.length*18+8,'var(--paper)','rx="5" opacity=".94" stroke="'+color+'" stroke-opacity=".42"');
    lines.forEach((t,j)=>{body+='<text x="'+(tx+7)+'" y="'+(ty+j*18+18)+'" style="font-size:'+size+'px;font-weight:590" fill="'+color+'">'+esc(t)+'</text>'})
   }
  }else if(screen.length>1){
   const left=Math.min(a,u),top=Math.min(b,v),span=Math.abs(dx),height=Math.abs(dy);
   if(kind==='ray'||kind==='extended'){
    const unit=Math.hypot(dx,dy)||1,reach=(Math.hypot(right,bottom)+Math.hypot(a,b))/unit;
    line([kind==='ray'?[a,b]:[a-dx*reach,b-dy*reach],[a+dx*reach,b+dy*reach]])
   }else if(kind==='rect'||kind==='measure'){
    const corners=[[a,b],[u,b],[u,v],[a,v],[a,b]];
    fill(corners);line(corners);
    if(kind==='measure'){
     const days=pts[1][0]-pts[0][0],delta=pts[1][1]-pts[0][1];
     line([[a,b],[u,v]],'stroke-dasharray="4 4"',1);
     if(left<right&&left+span>=0&&top<=bottom&&top+height>=0){
      const str=signed(delta*100/pts[0][1])+'  ·  '+(delta<0?'−':'+')+'$'+num(Math.abs(delta))+'  ·  '+days+'d';
      body+=label((a+u)/2-str.length*3.6,top>33?top-16:top+height+15,str,color)
     }
    }
   }else if(kind==='ellipse'){
    body+='<ellipse cx="'+(a+dx/2)+'" cy="'+(b+dy/2)+'" rx="'+span/2+'" ry="'+height/2+'" stroke="'+color+'" stroke-width="'+width+'" fill="'+color+'" fill-opacity=".09" '+dash+'/>'
   }else if(kind==='arrow'){
    const angle=Math.atan2(dy,dx),len=10+width;
    line(screen);
    line([[u-len*Math.cos(angle-.48),v-len*Math.sin(angle-.48)],[u,v],[u-len*Math.cos(angle+.48),v-len*Math.sin(angle+.48)]],'')
   }else if(kind==='channel'&&screen.length===3&&dx){
    const offset=s-b-dy*(r-a)/dx;
    const l=Math.min(a,u,r),h=Math.max(a,u,r),at=t=>b+(t-a)*dy/dx;
    const edge=dist=>[[l,at(l)+dist],[h,at(h)+dist]];
    fill([...edge(0),...edge(offset).reverse()]);line(edge(0));line(edge(offset));line(edge(offset/2),'stroke-dasharray="5 4"',1)
   }else if(kind==='triangle'&&screen.length===3){
    fill(screen);line([...screen,screen[0]])
   }else if(kind==='fib'||kind==='extension'&&screen.length===3){
    const fib=kind==='fib',ratios=fib?[0,.236,.382,.5,.618,.786,1]:[0,.618,1,1.272,1.618,2.618];
    const low=fib?left:Math.min(a,r),high=fib?left+span:Math.max(u,r)+48;
    const priceAt=q=>fib?pts[1][1]+(pts[0][1]-pts[1][1])*q:pts[2][1]+(pts[1][1]-pts[0][1])*q;
    line(screen,'stroke-dasharray="3 4"',1);
    let previous=-Infinity;
    ratios.forEach((q,j)=>{
     const price=priceAt(q),yy=y(price);
     if(j){
      const lastY=y(priceAt(ratios[j-1]));
      body+=rect(low,Math.min(yy,lastY),high-low,Math.abs(yy-lastY),color,'fill-opacity="'+(j%2?'.04':'.095')+'"')
     }
     line([[low,yy],[high,yy]],dash,q===.5||q===.618?width:Math.max(1,width-.8));
     if(yy>10&&yy<bottom&&high>=0&&low<=right&&Math.abs(previous-yy)>15){
      previous=yy;
      body+='<text x="'+clamp(low+4,3,Math.max(3,right-108))+'" y="'+(yy-4)+'" fill="'+color+'" class="fibLabel">'+q+' · $'+num(price)+'</text>'
     }
    })
   }else line(screen,kind==='marker'?'opacity=".28"':dash)
  }
  if(active&&!d.locked){
   screen.forEach(([xx,yy],j)=>{
    if(free||i<0&&j===screen.length-1&&ghost)return;
    handles+=circle(xx,yy,8,'transparent','data-handle="'+j+'" class="inkHandle"')+
     circle(xx,yy,4.2,'var(--paper)','stroke="'+color+'" stroke-width="1.8" pointer-events="none"')
   });
   if(i<0&&ghost&&!free)handles+=circle(...screen.at(-1),4.5,color,'stroke="var(--paper)" stroke-width="1.6"')
  }
  return hit+body+handles+'</g>'
 }
 return {down,move,cancelPointer,leavePlot,render,reset,history,closeMenu}
}
