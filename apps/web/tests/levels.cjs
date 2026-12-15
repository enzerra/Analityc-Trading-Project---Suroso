const assert=require('node:assert/strict');
const {parseGecko,priceActivity}=require('../dist/workspace/levels.js');
const fs=require('node:fs');
const sample=require('../dist/workspace/coingecko.json');
const {days,markets}=parseGecko(sample);
assert.ok(markets.length>0&&days.length>=7);
for(const t of markets)assert.ok(t.base==='SOL'&&t.target==='USD'&&t.up>0&&t.down>0);
for(const d of days){
 assert.equal(d.samples.length,24);
 assert.ok(d.time+86400000<=Date.parse(sample.fetched_at));
 if(d.open!==undefined){
  assert.ok(d.low<=Math.min(d.open,d.price)&&d.high>=Math.max(d.open,d.price));
  const source=sample.candles.filter(c=>c[0]>d.time&&c[0]<=d.time+86400000);
  assert.equal(source.length,6);
  assert.deepEqual([d.open,d.high,d.low,d.price],[source[0][1],Math.max(...source.map(c=>c[2])),Math.min(...source.map(c=>c[3])),source.at(-1)[4]]);
 }
}
assert.throws(()=>parseGecko({...sample,currency:'btc'}));
assert.throws(()=>parseGecko({...sample,coin_id:'bitcoin'}));
const rejected=sample.tickers.flatMap(r=>[{...r,target:'USDT'},{...r,down:0},{...r,timestamp:'2020-01-01'}]);
assert.deepEqual(parseGecko({...sample,tickers:rejected}).markets,[]);
const line=parseGecko({...sample,candles:[]});
assert.ok(line.days.every(d=>d.open===undefined));
const heat=priceActivity(days,7);
assert.equal(heat[5].length,0);
assert.equal(heat[6].reduce((n,c)=>n+c.amount,0),168);
assert.equal(heat.at(-1).reduce((n,c)=>n+c.amount,0),168);
assert.deepEqual(heat.slice(0,7),priceActivity(days.slice(0,7),7));
const tiny=[{samples:[1.01,1.06,1.29]},{samples:[1.15,1.10,1.19]}];
assert.deepEqual(priceActivity(tiny,1).map(a=>a.map(c=>c.amount)),[[2,1],[3]]);
const engine=fs.readFileSync('dist/workspace/scan.js','utf8');
const {candleDemo,scan,shapes}=Function(engine+';return {candleDemo,scan,shapes}')();
const data=candleDemo();
assert.deepEqual(data,candleDemo());
assert.ok(data.every((d,i)=>d.low>0&&d.low<=Math.min(d.price,d.open)&&d.high>=Math.max(d.price,d.open)&&(!i||data[i-1].price===d.open)));
for(const kind of ['double','head']){
 const t=['up','down'].map(dir=>({dir,points:shapes[kind].map((y,i)=>[6*i,dir==='up'?y:1-y])}));
 const m=scan(data,t,kind,85,14);
 assert.ok(m.some(v=>v.correct===false)&&m.some(v=>v.correct===true));
 assert.deepEqual(m,scan(data.map(({price})=>({price})),t,kind,85,14));
}
console.log('OK ·',days.length,'complete UTC days,',days.filter(d=>d.open).length,'daily bars,',markets.length,'USD venues, rolling activity, partial coverage and candle demo');
