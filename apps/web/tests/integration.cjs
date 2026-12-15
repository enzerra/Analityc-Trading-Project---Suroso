// Invoked by tests/test_web.py against a temporary server and an isolated test schema.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const base=process.argv[2];
async function test(){
 const browser=await chromium.launch(process.env.BROWSER_CHANNEL?{channel:process.env.BROWSER_CHANNEL}:{});
 const page=await browser.newPage({viewport:{width:1440,height:900},reducedMotion:'reduce'});
 const errors=[],requests=[];
 page.setDefaultTimeout(40000);
 page.on('pageerror',error=>errors.push(error.message));
 page.on('response',r=>{
  if(r.status()>=400)errors.push(r.status()+' '+r.url());
  if(r.url().includes('/api/v1/'))requests.push(r);
 });
 try{
  await page.goto(base+'/');
  await page.locator('a.primary[href="workspace/index.html"]').first().click();
  await page.waitForSelector('#overview:visible');
  assert.ok((await page.context().cookies()).some(c=>c.name==='bs_session'&&c.httpOnly));
  await page.click('nav [href="#workspace"]');
  await page.waitForSelector('#summary .scoreValue');
  assert.equal(await page.inputValue('#type'),'candles');
  assert.equal(requests[0].url(),base+'/api/v1/coins');
  const report=()=>requests.filter(r=>r.url().endsWith('/backtests')).at(-1).json();
  const initial=await report();
  assert.equal(initial.status,'completed');
  assert.equal(initial.directions.length,2);
  assert.equal(initial.engine_version,'3.1.5');
  assert.equal(await page.locator('#pattern option[data-rule]').count(),7);
  await page.waitForSelector('#heatmap [data-market]');
  await page.click('#depthHistory summary');
  await page.waitForSelector('#depthTimeline tbody td');
  await page.selectOption('#historySide','up');
  assert.match(await page.innerText('#depthTimeline'),/210/);
  await page.click('#compareMethods');
  await page.locator('.compareChoices label').filter({hasText:'Pin bar'}).click();
  await page.click('#runComparison');
  await page.waitForSelector('#compareGraph svg');
  assert.equal(await page.locator('.methodCards>button').count(),3);
  await page.click('[data-series="2"]');
  assert.equal(await page.getAttribute('[data-series="2"]','aria-pressed'),'true');
  await page.click('#sharedDays');
  await page.click('[data-window="90"]');
  await page.setViewportSize({width:390,height:844});
  assert.equal(await page.locator('.compareTable tr:first-child th:visible').count(),6);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await page.setViewportSize({width:1440,height:900});
  await page.click('#closeCompare');
  await page.click('#period [data-val="1"]');
  await page.click('#sketch');
  async function edit(price){
   await page.click('#editPoints');
   const rows=page.locator('.pointRow');
   for(let i=0;i<3;i++){
    const date=new Date(Date.parse(initial.config.end_date)-(35-i*5)*86400000);
    await rows.nth(i).locator('input[type=date]').fill(date.toISOString().slice(0,10));
    await rows.nth(i).locator('input[type=number]').fill(String([110,price,110][i]));
   }
   await page.click('#pointForm .primary');
  }
  await edit(90);
  await page.fill('#strategyName','Cycle test');
  await page.click('#save');
  await page.waitForSelector('#draftStatus:text("Saved")');
  await edit(91);
  await page.click('#save');
  await page.waitForSelector('#draftStatus:text("v2")');
  await page.click('[data-days="7"]');
  await page.click('#run');
  await page.waitForSelector('#summary .scoreValue');
  const custom=await report();
  assert.equal(custom.pattern_versions.bullish,2);
  assert.equal(custom.config.horizon_days,7);
  assert.notEqual(initial.dataset_hash,custom.dataset_hash);
  assert.ok(custom.summary.bullish.found>0);
  const detail=page.waitForResponse(r=>r.url().includes('/matches/'));
  await page.click('[data-match] button');
  assert.equal((await (await detail).json()).backtest_id,custom.id);
  await page.waitForSelector('#detailStatus:empty',{state:'attached'});
  await page.click('#compareMethods');
  await page.click('#runComparison');
  await page.waitForSelector('#compareGraph svg');
  assert.match(await page.innerText('.methodCards'),/Cycle test/);
  assert.equal(await page.locator('#sharedDays').count(),0);
  await page.goto(base+'/workspace/?mode=draw');
  await page.waitForSelector('#workspace:visible');
  assert.equal(await page.inputValue('#pattern'),'custom');
  await page.click('nav [href="#strategies"]');
  await page.waitForSelector('#saved .versionRow:has-text("Cycle test")');
  await page.click('#saved [data-open]');
  assert.equal(await page.inputValue('#strategyName'),'Cycle test');
  await page.click('#run');
  await page.waitForSelector('#summary .scoreValue');
  await page.click('#viewHeat');
  await page.waitForSelector('[data-market]');
  assert.deepEqual(errors,[]);
  console.log('OK · browser → FastAPI → PostgreSQL, synthetic OHLC, session, custom v2, period hash, detail, reload, heatmap');
 }catch(e){
  console.error(errors,await page.locator('body').innerText().catch(()=>''));throw e;
 }finally{await browser.close()}
}
test().catch(e=>{console.error(e);process.exitCode=1});
