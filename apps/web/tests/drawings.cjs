// Exercise real pointer input on the chart, using the same offline fixtures as the main suite.
const assert=require('node:assert/strict');
module.exports=async function drawingTests(browser,setup,work){
 const {page:p}=await setup(browser);
 p.setDefaultTimeout(15000);
 const errors=[];
 p.on('console',message=>{if(message.type()==='error')errors.push(message.text())});
 await p.goto(work+'#workspace');
 await p.waitForSelector('#summary .scoreValue',{state:'attached'});
 const click=s=>p.locator(s).first().click(),key=s=>p.keyboard.press(s);
 const plot=p.locator('#workPlot > svg');
 const anchor=(x,y)=>plot.click({position:{x,y}});
 const drag=async(x,y,u,v)=>{
  const box=await plot.boundingBox();
  await p.mouse.move(box.x+x,box.y+y);await p.mouse.down();
  await p.mouse.move(box.x+u,box.y+v,{steps:8});await p.mouse.up()
 };
 const count=()=>p.locator('[data-drawing]').count();
 const stored=()=>p.evaluate(()=>JSON.parse(localStorage.getItem('backsketch.draw.ohlc.v1')||'[]'));
 const choose=async name=>{
  await click('#drawingTools');await click('#drawingMenu [data-ink="'+name+'"]')
 };
 const score=await p.textContent('#summary'),matches=await p.textContent('#table');
 await click('.rail [data-menu=lines]');await click('#drawingMenu [data-ink=trend]');
 await anchor(100,80);await anchor(420,170);
 assert.equal(await count(),1);
 const first=(await stored())[0];
 assert.equal(first.kind,'trend');
 const stroke=()=>p.locator('[data-drawing="0"] polyline').last().evaluate(el=>getComputedStyle(el).stroke);
 const lightInk=await stroke();
 await click('#themeToggle');
 assert.notEqual(await stroke(),lightInk,'A black drawing should stay visible on the black chart');
 assert.deepEqual((await stored())[0],first);
 await click('#themeToggle');
 assert.equal(await stroke(),lightInk);
 assert.equal(await p.textContent('#summary'),score);
 const handle=p.locator('[data-handle="0"]');
 const hit=await handle.boundingBox(),area=await plot.boundingBox();
 const a=hit.x+hit.width/2-area.x,b=hit.y+hit.height/2-area.y;
 await drag(a,b,a+63,b-20);
 const moved=(await stored())[0];
 assert.notDeepEqual(moved.points[0],first.points[0]);
 assert.deepEqual(moved.points[1],first.points[1]);
 await key('Control+z');assert.deepEqual((await stored())[0],first);
 await key('Control+Shift+z');assert.deepEqual((await stored())[0],moved);
 await click('#undo');await click('#redo');
 await click('.rail [data-menu=layers]');await click('#layerBody [data-action=select]');
 await click('[data-color="#008269"]');await p.selectOption('#strokeSize','3');
 await click('[data-action=dash]');
 const styled=(await stored())[0];
 assert.equal(styled.width,3);assert.equal(styled.color,'#008269');assert.ok(styled.dash);
 await click('[data-action=copy]');assert.equal(await count(),2);
 await click('#drawStrip [data-action=lock]');await key('Delete');assert.equal(await count(),2);
 await click('#drawStrip [data-action=unlock]');await key('Delete');assert.equal(await count(),1);
 await click('#more');await click('#less');
 await click('#period [data-val="1"]');
 assert.deepEqual((await stored())[0],styled);
 await click('#run');await p.waitForSelector('#summary .scoreValue',{state:'attached'});
 await p.reload({waitUntil:'domcontentloaded'});await p.waitForSelector('#summary .scoreValue',{state:'attached'});
 assert.equal(await count(),1);
 assert.equal(await p.locator('[data-drawing="0"] polyline').last().getAttribute('stroke'),'#008269');
 await click('.rail [data-menu=layers]');
 await click('#layerBody [data-action=eye]');assert.equal(await count(),0);
 await click('#layerBody [data-action=hidden]');assert.equal(await count(),1);
 await click('#layerBody [data-action=toggleAll]');assert.equal(await count(),0);
 await click('#layerBody [data-action=toggleAll]');assert.equal(await count(),1);
 await key('Escape');
 await key('l');await anchor(200,60);await key('Escape');assert.equal(await count(),1);
 await click('[data-action=magnet]');await choose('horizontal');await anchor(145,130);
 const [date,price]=(await stored()).at(-1).points[0];
 assert.ok(await p.evaluate(([date,price])=>{
  const row=rows.find(d=>Date.parse(d.date)===date*86400000);
  return [row.open,row.high,row.low,row.price].includes(price)
 },[date,price]));
 await click('[data-action=magnet]');
 for(const name of ['ray','extended','hRay','vertical','channel','rect','ellipse','triangle','arrow','path','brush','marker','fib','extension','measure','text']){
  const before=await count();await choose(name);
  if(['hRay','vertical','text'].includes(name))await anchor(161,103);
  else if(['channel','triangle','extension','path'].includes(name)){
   await anchor(30,180);await anchor(190,45);await anchor(410,120);
   if(name==='path')await click('[data-action=finish]');
  }else await drag(70,60,420,185);
  if(name==='text'){
   await p.fill('#inkText','<b>Day one</b>');await click('#inkTextForm button');
   assert.equal(await p.textContent('#drawingLayer [data-kind-ink=text] text'),'<b>Day one</b>');
   await click('[data-action=edit]');await p.fill('#inkText','Supply');await click('#inkTextForm button')
  }
  assert.equal(await count(),before+1,name);
  assert.equal((await stored()).at(-1).kind,name);
  assert.ok(await p.locator('[data-kind-ink="'+name+'"] > *').count(),name);
  await key('Escape');
 }
 assert.equal(await count(),18);
 assert.equal(await p.locator('.fibLabel').count()>0,true);
 assert.match(await p.textContent('[data-kind-ink=measure]'),/%/);
 assert.equal(await p.textContent('#summary'),score);assert.equal(await p.textContent('#table'),matches);
 await click('#showResults');await click('[data-match] button');await click('#inspector .compare');
 assert.equal(await count(),0);assert.ok(await p.isDisabled('#drawingTools'));
 await click('#inspector .compare');assert.equal(await count(),18);
 await click('#inspector [data-step="0"]');await click('#toggleDock');
 await click('.rail [data-menu=layers]');await click('#layerBody [data-action=lock]');
 await click('#layerBody [data-action=clear]');await click('#clearInk');assert.equal(await count(),1);
 await click('#undo');assert.equal(await count(),18);
 await click('#redo');assert.equal(await count(),1);
 await click('.rail [data-menu=layers]');await click('#layerBody [data-action=unlock]');await key('Escape');
 await choose('erase');await click('[data-kind-ink=text] text');assert.equal(await count(),0);
 await click('#drawingTools');await click('#repeatDraw');await click('#drawingMenu [data-ink=brush]');
 await drag(50,70,270,180);await drag(110,175,367,85);
 assert.equal(await p.locator('[data-kind-ink=brush]').count(),2);
 await key('Escape');await click('#drawingTools');await click('#repeatDraw');await key('Escape');
 await click('#undo');await click('#undo');assert.equal(await count(),0);
 await click('#sketch');await anchor(80,70);await anchor(190,160);await anchor(340,90);
 assert.match(await p.innerText('#pivotCount'),/3 points/);
 await key('r');await drag(50,65,370,155);await click('#undo');
 assert.equal(await count(),0);assert.match(await p.innerText('#pivotCount'),/3 points/);
 await key('d');await click('#undo');assert.match(await p.innerText('#pivotCount'),/2 points/);
 assert.deepEqual(errors,[]);
 await p.close();
 console.log('OK · 18 chart tools, anchor edits, history, styles, lock, layers, snap, zoom, persistence and independent strategy');
 const {page:mobile}=await setup(browser,false,true);
 await mobile.setViewportSize({width:390,height:844});
 await mobile.goto(work+'#workspace');await mobile.waitForSelector('#summary .scoreValue',{state:'attached'});
 await mobile.tap('#drawingTools');await mobile.tap('#drawingMenu [data-ink=rect]');
 const box=await mobile.locator('#workPlot > svg').boundingBox();
 await mobile.touchscreen.tap(box.x+25,box.y+60);
 await mobile.touchscreen.tap(box.x+155,box.y+120);
 assert.equal(await mobile.locator('[data-kind-ink=rect]').count(),1);
 for(const width of [320,360,390,430,521,700,701,768,876,901,1024,1101,1280,1440]){
  await mobile.setViewportSize({width,height:800});
  assert.ok(await mobile.evaluate(()=>document.documentElement.scrollWidth<=innerWidth&&document.querySelector('.rail').scrollWidth<=document.querySelector('.rail').clientWidth+1),'drawing bar overflow at '+width)
 }
 await mobile.close();console.log('OK · touch drawing and responsive drawing controls');
};
