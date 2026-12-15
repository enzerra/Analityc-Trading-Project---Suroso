const fs = require('node:fs');
const assert = require('node:assert/strict');
const engine = fs.readFileSync('dist/workspace/scan.js', 'utf8');
const {scan, demoData, parseData, shapes, summarize} = Function(engine + '\nreturn {scan,demoData,parseData,shapes,summarize}')();
const csv = 'date,price\n' + [70,65,60,55,60,65,70].map((v,i) => '2025-01-0'+(i+1)+','+v).join('\n');
const rows = parseData(csv);
assert.throws(() => parseData(csv.replace('01-02','01-03')));
assert.throws(() => parseData(csv.replace(',55',',0')));
const template = [{dir:'up', points:[[0,1],[3,0],[6,1]]}];
const res = scan(rows,template,'custom',100,1);
assert.equal(res.length,1);
assert.equal(res[0].correct,null);
for (const [price,expected] of [[71,true],[68,false]]) {
  const next = scan([...rows,{price}],template,'custom',100,1);
  assert.equal(next[0].correct,expected);
  assert.equal(next[0].end,res[0].end);
}
for (const [kind,values] of Object.entries(shapes)) {
  if(kind==="wave") continue;
  const patterns=['up','down'].map(dir=>({dir,points:values.map((v,j)=>[6*j,dir==='up'?v:1-v])}));
  const result=scan(demoData(),patterns,kind,85,14);
  assert.deepEqual(result,scan(demoData(),patterns,kind,85,14));
  assert.equal(new Set(result.map(m=>m.dir)).size,2);
  assert.ok(result.every(m=>m.score>=85));
}
console.log('OK · CSV validation, custom match, horizon, direction, deterministic templates');
const candles = 'date,open,high,low,close,symbol,currency\n' +
 rows.map(({date,price})=>[date,price+1,price+2,price-1,price,'SOL','USD'].join(',')).join('\n');
assert.equal(parseData(candles)[0].high,72);
assert.throws(()=>parseData(candles.replace('SOL','BTC')));
assert.throws(()=>parseData(candles.replace('USD','EUR')));
assert.throws(()=>parseData(candles.replace('71,72','71,66')));
assert.throws(()=>parseData(csv.replace('01-03','02-31')));
assert.equal(summarize([]).accuracy,null);
assert.equal(summarize(res).unresolved,1);
assert.equal(summarize(res).evaluated,0);
assert.equal(scan([...rows,{price:70}],template,'custom',100,1)[0].correct,false);
assert.equal(scan([...rows,{price:71}],template,'custom',100,1,2)[0].correct,false);
const series=(n,k)=>Array.from({length:n},(_,i)=>({change:i<k?1:-1,correct:i<k}));
const combined=summarize([...series(300,280),...series(400,300),...res]);
assert.equal(combined.accuracy.toFixed(2),'82.86');
assert.equal(combined.evaluated,700);
assert.equal(combined.correct,580);
assert.equal(combined.incorrect,120);
assert.equal(combined.median,1);
assert.equal(scan(rows,[{...template[0],dir:'down'}],'custom',100,1)[0].end,res[0].end);
assert.equal(scan(Array(15).fill({price:5}),template,'custom',85,1).length,0);
const sameDirection=scan(demoData(),template,'custom',85,14);
for(let i=1;i<sameDirection.length;i++){
 const a=sameDirection[i-1],b=sameDirection[i];
 assert.ok(a.end-b.end>3);
 assert.ok((b.end-Math.max(a.start,b.start)+1)/(a.end-Math.min(a.start,b.start)+1)<.5);
}
console.log('OK · OHLC, asset and currency validation, partial results, no matches, deduplication, combined accuracy');
