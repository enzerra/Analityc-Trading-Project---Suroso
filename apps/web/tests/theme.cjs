const assert=require('node:assert/strict');

module.exports=async function theme(browser,setup,work){
 const {page:p}=await setup(browser);
 let account='alice';
 await p.route(work,async route=>{
  const html=require('node:fs').readFileSync(require('node:path').resolve(__dirname,'../dist/workspace/index.html'),'utf8');
  await route.fulfill({contentType:'text/html',body:html.replace('<head>',`<head><meta name="xemem-user" content="${account}">`).replace('name="xemem-api" content="/api/v1"','name="xemem-api" content=""')});
 });
 const surface=()=>p.evaluate(()=>getComputedStyle(document.documentElement).backgroundColor);
 const axis=()=>p.getAttribute('#workPlot > svg','aria-label');
 const ink=()=>p.locator('#workPlot > svg text').first().evaluate(e=>getComputedStyle(e).fill);
 const contrast=async(selector)=>p.locator(selector).first().evaluate(el=>{
  const luminance=color=>{
   const [r,g,b]=color.match(/\d+/g).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);
   return .2126*r+.7152*g+.0722*b;
  };
  const style=getComputedStyle(el),fg=luminance(style.color),bg=luminance(style.backgroundColor);
  return (Math.max(fg,bg)+.05)/(Math.min(fg,bg)+.05);
 });
 await p.emulateMedia({colorScheme:'dark'});
 await p.goto(work);
 await p.waitForSelector('#workPlot > svg');
 const white='rgb(255, 255, 255)',black='rgb(0, 0, 0)';
 assert.equal(await surface(),white);
 await p.click('#more');
 const dates=await axis(),lightInk=await ink();
 const grid=()=>p.locator('#workPlot .plotGrid').first().evaluate(el=>getComputedStyle(el).strokeDasharray);
 assert.equal(await grid(),'none');
 const moon=p.getByRole('button',{name:'Switch to dark theme'});
 assert.ok(await moon.isVisible(),'Desktop theme toggle missing');
 await moon.press('Enter');
 assert.equal(await surface(),black);
 assert.equal(await grid(),'1px, 3px');
 const wick=await p.locator('#workPlot .candlesticks path').first().evaluate(el=>getComputedStyle(el).strokeWidth);
 assert.ok(parseFloat(wick)>=.95,'Dark candle wicks should stay legible at full range');
 assert.notEqual(await ink(),lightInk,'Chart labels must respond to theme changes');
 assert.equal(await axis(),dates);
 assert.ok(await p.getByRole('button',{name:'Switch to light theme'}).isVisible());
 assert.equal(await p.evaluate(()=>localStorage.getItem('xemem.alice.theme')),'dark');
 await p.reload();
 assert.equal(await surface(),black);
 await p.evaluate(()=>document.fonts.ready);
 for(const selector of ['#run','#period button.on','#pattern']){
  assert.ok(await contrast(selector)>=4.5,'Low contrast text in '+selector);
 }
 assert.ok(await p.evaluate(()=>[...document.fonts].some(f=>f.family.includes('Inter Tight')&&f.status==='loaded')));
 // A single action accent should be legible on both the desktop and touch controls.
 const checkAction=async id=>{
  const paints=await p.locator(id).evaluate(button=>{
   const arrow=button.querySelector('svg');
   return [button,arrow].map(el=>getComputedStyle(el).backgroundColor);
  });
  assert.deepEqual(paints,['rgb(236, 232, 250)','rgb(253, 117, 77)'],id+' should reserve Coral for its arrow');
  assert.ok(await contrast(id)>=4.5);
 };
 await p.click('#run');
 await p.waitForSelector('#dockBody:visible');
 for(const selector of ['.badge.up','.badge.down']){
  assert.ok(await contrast('#table '+selector)>=4.5,'Low contrast text in '+selector);
 }
 await p.click('#toggleDock');
 await p.hover('#run');
 await checkAction('#run');
 await p.mouse.move(0,0);
 // Authenticated workspaces include the sign-out button.
 await p.evaluate(()=>{document.querySelector('#signOut').hidden=false});
 for(const width of [1440,1366,1220,1211,1100,1061,1024,941,851,850,768,390,375,360,320]){
  await p.setViewportSize({width,height:760});
  assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width,'Overflow at '+width);
  assert.equal(await p.getByRole('button',{name:'Switch to light theme'}).isVisible(),width>850);
  if(width<=850){
   const fits=await p.locator('.workGrid .rail').evaluate(el=>el.scrollWidth<=el.clientWidth);
   assert.ok(fits,'Drawing tools clipped at '+width);
  }else{
   const label=await p.locator('#pattern selectedcontent').evaluate(el=>el.scrollWidth<=el.clientWidth);
   assert.ok(label,'Default strategy clipped at '+width);
  }
  assert.ok(await p.evaluate(()=>[...document.querySelectorAll('.workspaceHeader button')].every(el=>el.getBoundingClientRect().right<=innerWidth+1)),'Toolbar clipped at '+width);
 }
 await checkAction('#compactRun');
 await p.click('#editSetup');
 await checkAction('#setupSheet #run');
 await p.keyboard.press('Escape');
 await p.click('#displayOptions');
 const settings=p.locator('#displayDialog');
 await settings.getByRole('radio',{name:'Light'}).check();
 assert.equal(await surface(),white);
 await settings.getByRole('radio',{name:'Dark'}).check();
 await p.keyboard.press('Escape');
 account='bob';
 await p.reload();
 assert.equal(await surface(),white,'Another account must not inherit Dark');
 await p.evaluate(()=>localStorage.setItem('xemem.bob.theme','invalid'));
 await p.reload();
 assert.equal(await surface(),white);
 await p.setViewportSize({width:1366,height:768});
 await p.addInitScript(()=>Object.defineProperty(window,'localStorage',{get(){throw new DOMException('Blocked','SecurityError')}}));
 await p.reload();
 await moon.click();
 assert.equal(await surface(),black);
 await p.close();
 console.log('Workspace desktop and mobile theme, chart, persistence and isolation passed');
};
