// Dependency-free contract checks for the frontend adapter.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const script=name=>fs.readFileSync(path.join(__dirname,'../dist/workspace',name),'utf8');
const {api,parseData}=Function(script('scan.js')+'\n'+script('api.js')+'\nreturn {api:BackSketchAPI,parseData}')();
const data=Array.from({length:20},(_,i)=>({date:'2024-01-'+String(i+1).padStart(2,'0'),price:90+i}));
const metadata={source:'coingecko',dataset_hash:'a'.repeat(64),coin_id:'solana',resolution:'1d',currency:'usd',
 price_kind:'ohlc_close',coverage:{actual_start:data[0].date,actual_end:data.at(-1).date},fetched_at:'2024-02-01T00:00:00Z'};
const bars=data.map(({date,price})=>({date,price,open:price-1,high:price+3,low:price-2,close:price}));
const market=api.parseMarket({...metadata,bars});
assert.equal(market[0].price,90);
for(const change of [{coin_id:'bitcoin'},{currency:'eur'},{resolution:'1h'},{coverage:{}},{dataset_hash:''}]){
 assert.throws(()=>api.parseMarket({...metadata,bars,...change}))
}
for(const change of [{low:95},{price:0},{date:'2024-01-01'},{date:'2024-02-31'},{coin_id:'bitcoin'}]){
 const bad=bars.slice();bad[2]={...bars[2],...change};
 assert.throws(()=>api.parseMarket({...metadata,bars:bad}))
}
const csv='date,price,symbol,coin_id,currency\n'+data.map(r=>[r.date,r.price,'SOL','bitcoin','USD'].join(',')).join('\n');
assert.throws(()=>parseData(csv));
const points=[[0,105],[3,95],[6,110]];
const draft={points,arrow:[8,115],startDate:data[0].date,endDate:data[6].date};
const template=api.payload('up',draft);
assert.equal(template.duration_days,6);
assert.deepEqual(template.prediction,{direction:'up'});
assert.equal(template.points.length,3);
const saved={id:'one',name:'Test',patterns:{bullish:{...template,version:1,direction:'bullish'},bearish:null}};
assert.deepEqual(api.decodeStrategy(saved).draft.up.points,points);
assert.throws(()=>api.decodeStrategy({...saved,patterns:{bullish:{...template,version:1,direction:'bearish'}}}));
const run={meta:metadata,rows:data,patterns:[{dir:'up',points}],horizon:7,threshold:85,move:0};
const summary={bullish:{found:2,evaluated:1,correct:1,incorrect:0,unresolved:1,accuracy_pct:100}};
const report={id:'r1',dataset_hash:metadata.dataset_hash,summary};
const first={id:'m1',direction:'bullish',score:95,start_date:data[0].date,confirmation_date:data[6].date,
 confirmation_price:96,evaluation_date:data[13].date,evaluation_price:103,return_pct:100*(103/96-1),outcome:'correct'};
const last={id:'m2',direction:'bullish',score:92,start_date:data[12].date,confirmation_date:data[18].date,
 confirmation_price:108,evaluation_price:null,return_pct:null,outcome:'unresolved'};
const decoded=api.decodeReport(report,[first,last],run);
assert.equal(decoded.total.accuracy,100);
assert.equal(decoded.total.unresolved,1);
for(const change of [{outcome:'incorrect'},{return_pct:99},{score:83},{evaluation_price:110},{evaluation_date:data[12].date}]){
 assert.throws(()=>api.decodeReport(report,[{...first,...change},last],run));
}
assert.throws(()=>api.decodeReport({...report,dataset_hash:'old'},[first,last],run));
assert.throws(()=>api.decodeReport(report,[first],run));
assert.throws(()=>api.decodeReport(report,[first,first],run));
console.log('OK · SOL/USD, OHLC, CSV identity, template round trip, snapshot, outcome and totals');
