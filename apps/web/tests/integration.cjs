// Invoked by tests/test_web.py against a temporary server and an isolated test schema.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const base=process.argv[2];
async function test(){
 const browser=await chromium.launch(process.env.BROWSER_CHANNEL?{channel:process.env.BROWSER_CHANNEL}:{});
 const page=await browser.newPage({viewport:{width:1440,height:900},reducedMotion:'reduce'});
 const errors=[],requests=[];
 page.setDefaultTimeout(40000);
 await page.routeWebSocket('wss://ws-feed.exchange.coinbase.com/',()=>{});
 await page.route('**/api/v1/aggregator/ticker',route=>route.fulfill({json:{
  source:'CoinGecko',currency:'USD',quotes:Object.fromEntries(['BTC','ETH','ADA'].map(
   id=>[id,{price:22,change:1.2,time:Date.now()/1000}]))
 }}));
 // Keep the isolated PostgreSQL test independent of the public Coinbase feed.
 await page.route('**/api/v1/aggregator/chart',route=>{
  const now=new Date(),today=now.toISOString().slice(0,10);
  const yesterday=new Date(now-86400000).toISOString().slice(0,10);
  return route.fulfill({json:{product:'SOL-USD',source:'CoinGecko',status:'live',
   as_of:today,utc_today:today,provisional_date:today,updated_at:now.toISOString(),candles:[
    {date:yesterday,open:97,high:101,low:95,close:100},
    {date:today,open:100,high:104,low:99,close:103}]}})
 });
 page.on('pageerror',error=>errors.push(error.message));
 page.on('response',r=>{
  if(r.status()>=400)errors.push(r.status()+' '+r.url());
  if(r.url().includes('/api/v1/')&&!r.url().includes('/auth/'))requests.push(r);
 });
 try{
  await page.goto(base+'/');
  await page.locator('a.primary[href="workspace/index.html"]').first().click();
  await page.waitForSelector('#backtestChart:visible');
  assert.ok(await page.isHidden('#dockBody'));
  await page.waitForSelector('#workPlot .spotMarker');
  await page.waitForSelector('#marketTicker[data-source="CoinGecko"]');
  assert.match(await page.getAttribute('#lastPrice','title'),/CoinGecko/);
  assert.doesNotMatch(await page.innerText('#historicalQuote'),/Live|Coinbase|UTC|CoinGecko/);
  assert.equal(await page.innerText('#lastPrice'),'$103.00');
  await page.click('#manageData');
  await page.waitForSelector('#modal a[href="https://www.coingecko.com/"]');
  await page.click('#close');
  assert.ok((await page.context().cookies()).some(c=>c.name==='bs_session'&&c.httpOnly));
  await page.click('#showResults');
  await page.waitForSelector('#summary .scoreValue');
  assert.equal(await page.inputValue('#type'),'candles');
  assert.equal(requests[0].url(),base+'/api/v1/coins');
  const report=()=>requests.filter(r=>r.url().endsWith('/backtests')).at(-1).json();
  const initial=await report();
  assert.equal(initial.status,'completed');
  assert.equal(initial.config.end_date,new Date(Date.now()-86400000).toISOString().slice(0,10));
  assert.equal(initial.directions.length,2);
  assert.equal(initial.engine_version,'3.1.5');
  const yearly=initial.summary.yearly_performance;
  assert.ok(yearly.length>=2);
  assert.equal(await page.locator('#summary .marketRates [data-direction]').count(),2);
  await page.click('#yearPerformance > summary');
  assert.equal(await page.locator('[data-market-year]').count(),yearly.length);
  for(const width of [320,390,768,1024,1440]){
   await page.setViewportSize({width,height:850});
   assert.ok(await page.locator('#summary').evaluate(el=>el.scrollWidth<=el.clientWidth+1),'Performance overflow at '+width);
  }
  const chosen=yearly.find(y=>Object.values(y.directions).some(g=>g.found));
  if(chosen){
   const year=String(chosen.year);
   await page.click('[data-market-year="'+year+'"]');
   const events=page.locator('#table [data-match]');
   assert.equal(await events.count(),Object.values(chosen.directions).reduce((n,g)=>n+g.found,0));
   assert.ok((await events.locator('td:first-child').allTextContents()).every(t=>t.includes(year)));
   assert.match(await page.getAttribute('#workPlot > svg','aria-label'),new RegExp(year));
   await page.click('#clearYear');
   assert.equal(await events.count(),initial.summary.overall.found);
  }
  await page.click('#yearPerformance > summary');
  assert.equal(await page.locator('#pattern option[data-rule]').count(),7);
  const options=await page.locator('#pattern option').evaluateAll(list=>list.map(o=>[o.value,o.getAttribute('aria-label')]));
  assert.deepEqual(options.slice(0,4).filter(([,label])=>label.endsWith(' · Beta')).map(([value])=>value),
   ['head','support_bounce','bullish_retest','bullish_pin_bar']);
  assert.equal(options.slice(4).filter(([,label])=>label.endsWith(' · Experimental')).length,7);
  await page.click('#showChain');
  await page.waitForSelector('#dockChain [data-group="covered"]');
  assert.match(await page.innerText('#dockChain'),/Orca/);
  await page.waitForSelector('#chainPool a[href="https://www.geckoterminal.com/"]');
  assert.equal(await page.locator('#chainEvents [data-event]').count(),initial.summary.overall.evaluated);
  await page.setViewportSize({width:320,height:844});
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),320);
  await page.setViewportSize({width:1440,height:900});
  await page.click('#dockChain [data-group="above"]');
  assert.equal(await page.getAttribute('#dockChain [data-group="above"]','aria-pressed'),'true');
  await page.click('#showResults');
  await page.click('#viewHeat');
  await page.waitForSelector('#futuresCanvas:visible');
  await page.click('#showActivity');
  await page.waitForSelector('#heatmap [data-market]');
  assert.ok(await page.isVisible('#depthPanel a[href="https://www.coingecko.com/en/api"]'));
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
  assert.ok((await page.innerText('#compareConfig')).includes(await page.innerText('.comparePeriods span')));
  assert.ok(await page.locator('.methodTitle').evaluateAll(items=>items.every(el=>el.scrollWidth<=el.clientWidth+1)));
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
  await page.click('#showChain');
  await page.waitForSelector('#chainEvents [data-event]');
  assert.ok(await page.locator('#chainEvents [data-event]').count()>0);
  await page.click('#showResults');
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
  await page.waitForSelector('#backtestChart:visible');
  await page.waitForSelector('#editor:visible');
  assert.equal(await page.inputValue('#pattern'),'custom');
  await page.click('#showStrategies');
  await page.waitForSelector('#saved .versionRow:has-text("Cycle test")');
  await page.click('#saved [data-open]');
  assert.equal(await page.inputValue('#strategyName'),'Cycle test');
  await page.click('#run');
  await page.waitForSelector('#summary .scoreValue');
  await page.click('#viewHeat');
  await page.waitForSelector('#futuresCanvas:visible');
  await page.click('#showActivity');
  await page.waitForSelector('[data-market]');
  await page.goto(base+'/workspace/index.html#onchain');
  await page.waitForSelector('#chainReport [data-group="covered"]');
  assert.equal(await page.inputValue('#pattern'),'support_bounce');
  assert.equal(await page.inputValue('#horizon'),'7');
  assert.deepEqual(errors,[]);
  console.log('OK · browser → FastAPI → PostgreSQL, synthetic OHLC, session, custom v2, period hash, detail, reload, heatmap');
 }catch(e){
  console.error(errors,await page.locator('body').innerText().catch(()=>''));throw e;
 }finally{await browser.close()}
}
test().catch(e=>{console.error(e);process.exitCode=1});
