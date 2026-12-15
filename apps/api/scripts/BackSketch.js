const labels={overall:"Kedua arah",bullish:"Naik",bearish:"Turun",correct:"Sesuai",incorrect:"Tidak sesuai",unresolved:"Belum dinilai"};
const prices=new Map(data.bars.map((b,i)=>[b.date,i]));
const combined=data.directions.length===2;
const selectedDirections=combined?["overall","bullish","bearish"]:data.directions;
const initial=data.reports.find(r=>r.horizon===14)||data.reports[0];
document.querySelector("nav span:last-child").textContent="1D   ·   v"+initial.engine_version;
let index=Math.max(0,initial.items.findIndex(i=>i.slug==="support"));
let matches=[],record,report,calendar;
let sketchRun=null;
$("period").textContent=date(data.start)+" – "+date(data.end)+"   ·   "+fmt(data.bars.length,0)+" candle   ·   "+data.coverage.gaps.length+" hari kosong";
$("title").textContent="Hasil historis pola";
$("tools").innerHTML=field("horizon","Evaluasi")+field("direction","Arah yang diuji")+field("scope","Cakupan");
options("horizon",data.reports.map(r=>[r.horizon,r.horizon+" hari"]));
$("horizon").value=initial.horizon;
options("direction",selectedDirections.map(d=>[d,labels[d]]));
options("scope",[["full","Semua temuan"],...(initial.common_dates?[["common","Hari yang sama"]]:[])]);
$("overview").innerHTML='<div class="pad"><h2>Perbandingan metode</h2><p class="sub" id="coverage"></p></div><table><thead><tr><th id="category">Metode</th><th>Temuan</th><th>Sesuai / diuji</th><th>Persen</th></tr></thead><tbody id="body"></tbody></table><div class="note" id="tip"></div>';
$("stats").insertAdjacentHTML("afterend",'<section id="history" aria-label="Hasil tiap pola" aria-live="polite"></section>');
$("total").before($("badge"));
$("badge").classList.add("event-result");
$("picker").innerHTML=field("outcome","Filter grafik")+field("match","Tanggal konfirmasi dan arah yang diuji")+'<button id="prev" aria-label="Sinyal sebelumnya">←</button><button id="next" aria-label="Sinyal berikutnya">→</button>';
options("outcome",[["all","Semua hasil"],...["correct","incorrect","unresolved"].map(key=>[key,labels[key]])]);
$("foot").textContent="CoinGecko · Penutupan harian UTC · Perubahan harus melebihi "+pct(data.min_move_pct)+" sesuai arah. Hasil historis tidak mengukur laba.   Dataset "+data.hash.slice(0,12);
function patternName(rule){
  return rule.split("_").map(w=>w[0].toUpperCase()+w.slice(1)).join(" ").replace("Head Shoulders","Head & Shoulders");
}
function renderHistory(direction,scope){
  const source=record.slug==="draw"?sketchRun.history:data.history;
  const rows=source.filter(r=>r.horizon_days===report.horizon && r.scope===scope &&
    record.rules[r.direction]===r.pattern && (direction==="overall"||direction===r.direction));
  const history=$("history");
  history.replaceChildren();
  for(const r of rows){
    const row=document.createElement("div");
    row.className="history-row";
    const switchable=combined&&record.slug!=="draw";
    const name=document.createElement(switchable?"button":"strong");
    name.textContent=patternName(r.pattern);
    if(switchable){
      const selected=direction===r.direction;
      name.setAttribute("aria-pressed",String(selected));
      name.title=selected?"Kembali ke kedua arah":"Lihat kejadian untuk pola ini";
      name.onclick=()=>{
        $("direction").value=selected?"overall":r.direction;
        $("outcome").value="all";
        $("direction").dispatchEvent(new Event("change"));
        history.querySelector('[data-direction="'+r.direction+'"]').focus({preventScroll:true});
      };
      name.dataset.direction=r.direction;
    }
    const group=document.createElement("div");
    const note=document.createElement("small");
    note.textContent=r.found?r.up+" naik · "+r.down+" turun · "+r.flat+" tetap"+(r.unresolved?" · "+r.unresolved+" belum dinilai":""):"Tidak ditemukan";
    group.append(name,note);
    const result=document.createElement("div");
    const change=labels[r.direction].toLowerCase()+(r.min_move_pct?" > "+pct(r.min_move_pct):"");
    const rate=document.createElement("strong");
    rate.textContent=r.evaluated?r.correct+" dari "+r.evaluated+" "+change+" ("+pct(r.success_pct)+")":"Belum ada evaluasi";
    const reference=document.createElement("small");
    if(r.evaluated){
      const sign=r.difference_pp>0?"+":"";
      reference.textContent="Semua hari layak uji "+pct(r.baseline_pct)+" · Selisih "+sign+fmt(r.difference_pp)+" poin";
      if(r.evaluated<30)rate.textContent+=" *";
    }else reference.textContent="Arah yang diuji · "+change;
    result.append(rate,reference);
    row.append(group,result);
    history.append(row);
  }
  const note=document.createElement("p");
  note.className="sub";
  const count=rows[0].baseline_days;
  note.textContent=count?"Pembanding mencakup "+fmt(count,0)+" hari dengan data lengkap, termasuk hari saat pola muncul.":"Belum ada hari dengan data lengkap untuk pembanding.";
  history.append(note);
}
function summary(){
  report=data.reports.find(r=>r.horizon===Number($("horizon").value));
  const common=$("scope").value==="common";
  const direction=$("direction").value;
  const sketch=sketchRun?.reports[report.horizon][direction];
  if(sketch && (!common||sketch.common))report={...report,items:[...report.items,sketch]};
  if(index>=report.items.length)index=0;
  $("category").textContent=direction==="overall"?"Metode":"Pola";
  calendar=common?new Set(report.common_dates):null;
  $("coverage").textContent=common?fmt(calendar.size,0)+" tanggal layak uji untuk semua metode":"Setiap metode memakai riwayat yang tersedia.";
  $("body").replaceChildren();
  report.items.forEach((item,i)=>{
    const row=document.createElement("tr");
    row.dataset.i=i;
    const s=item[$("scope").value][direction];
    row.className=index===i?"active":"";
    row.innerHTML='<td><button aria-pressed="'+(index===i)+'"></button></td><td>'+s.found+'</td><td>'+s.correct+' / '+s.evaluated+'</td><td>'+pct(s.accuracy_pct)+(s.evaluated>0&&s.evaluated<30?" *":"")+
      (s.evaluated?'<div class="meter"><i style="width:'+s.accuracy_pct+'%"></i></div>':"")+'</td>';
    row.querySelector("button").textContent=direction==="overall"?item.name:patternName(item.rules[direction]);
    row.onclick=()=>{index=i;$("outcome").value="all";summary();$("body").rows[i].querySelector("button").focus({preventScroll:true});};
    $("body").appendChild(row);
  });
  $("tip").textContent="Persentase = kejadian sesuai arah dibagi kejadian yang bisa diuji. * Sampel kecil, kurang dari 30 evaluasi. Tanda — berarti belum ada evaluasi.";
  if(sketchRun && direction==="overall")$("tip").textContent="Pilih Naik atau Turun untuk menampilkan sketsa. Setiap pola dihitung sekali per hipotesis.";
  else if(sketch && common && !sketch.common)$("tip").textContent="Pilih Semua temuan untuk melihat sketsa. Sebagian hari bersama tidak memiliki cukup riwayat untuk bentuk ini.";
  record=report.items[index];
  $("family").textContent="SOL/USD    /    "+report.horizon+" HARI";
  $("heading").textContent=record.name;
  const result=record[$("scope").value];
  const s=result[direction];
  $("stats").innerHTML='<div class="metrics">'+[["Temuan",s.found],["Sesuai arah",s.correct],["Tidak sesuai",s.incorrect],["Belum dinilai",s.unresolved]].map(([k,v])=>'<div><small>'+k+'</small><strong>'+v+'</strong></div>').join("")+'</div>';
  renderHistory(direction,$("scope").value);
  $("extra").innerHTML='<details><summary>Rincian per arah dan cakupan</summary>'+
    data.directions.filter(d=>direction==="overall"||direction===d).map(d=>{const v=result[d];return '<p>'+labels[d]+" · "+v.correct+" / "+v.evaluated+" sesuai ("+pct(v.accuracy_pct)+") · rerata perubahan "+pct(v.mean_return_pct)+" · median "+pct(v.median_return_pct)+(v.evaluated&&v.evaluated<30?" · sampel kecil":"")+'</p>';}).join("")+
    '<p>'+record.eligible_days+' hari memiliki cukup riwayat sebelum penyaringan tanggal bersama. '+result.conflict_dates+' tanggal konflik dan '+result.overlap_pairs+' pasang pola tumpang tindih.</p>'+
    '<p>Run '+record.run_id+'</p></details>';
  filterMatches();
}
function filterMatches(){
  const direction=$("direction").value;
  const outcome=$("outcome").value;
  matches=record.matches.filter(m=>(!calendar||calendar.has(m.confirmation_date))&&
    (direction==="overall"||direction===m.direction)&&(outcome==="all"||m.outcome===outcome));
  options("match",matches.map((m,i)=>[i,date(m.confirmation_date)+" · "+labels[m.direction]+" · "+labels[m.outcome]]));
  $("match").disabled=!matches.length;
  show();
}
function show(){
  const i=$("match").selectedIndex,m=matches[i];
  $("prev").disabled=i<=0;
  $("next").disabled=i<0||i>=matches.length-1;
  $("total").textContent=m?"Kejadian "+(i+1)+" dari "+matches.length+" sesuai filter.":"Tidak ada kejadian sesuai filter.";
  $("empty").hidden=!!m;$("visual").hidden=!m;$("badge").hidden=!m;
  if(!m){
    $("empty").textContent=record.matches.length?"Ubah arah, hasil, atau periode untuk melihat kejadian lain.":"Tidak ada pola yang memenuhi aturan pada rentang ini.";
    return;
  }
  $("badge").className="badge event-result "+m.outcome;
  $("badge").textContent=labels[m.outcome];
  const ev=m.evidence;
  if(m.components){
    ev.showClose=true;
    ev.sketch={start:m.start_date,points:sketchRun.points};
  }
  const start=Math.max(0, Math.min(prices.get(m.start_date)-3,prices.get(m.confirmation_date)-22));
  const stop=Math.min(data.bars.length,(prices.get(m.evaluation_date)??(prices.get(m.confirmation_date)+report.horizon))+4);
  const title=patternName(record.rules[m.direction]);
  $("legend").innerHTML='<span style="--color:#3252be">D · Konfirmasi</span>'+(m.evaluation_price!=null?'<span style="--color:#142a3c">H · Evaluasi</span>':"")+
    (ev.zone?'<span style="--color:#eaba50">Zona</span>':"")+(ev.breakout_date?'<span style="--color:#976510">B · Penembusan</span>':"")+
    (ev.neckline.length?'<span style="--color:#8b4cc7">Neckline</span>':"");
  draw(data.bars.slice(start,stop),m.confirmation_date,ev,m.evaluation_price!=null?m.evaluation_date:null);
  if(m.components)$("legend").insertAdjacentHTML("beforeend",'<span style="--color:#bc560d">Sketsa</span><span style="--color:#23416b">Close</span>');
  const notes=[title+" · Arah yang diuji "+labels[m.direction].toLowerCase()];
  if(m.return_pct!=null){
    const movement=m.return_pct===0?"tetap":(m.return_pct>0?"naik ":"turun ")+pct(Math.abs(m.return_pct));
    notes.push("Harga "+movement+" dalam "+report.horizon+" hari.");
  }
  notes.push(date(m.confirmation_date)+"   "+usd(m.confirmation_price)+"   →   "+date(m.evaluation_date)+"   "+usd(m.evaluation_price));
  if(m.reason)notes.push(m.reason==="MISSING_TARGET"?"Harga penutupan pada hari evaluasi tidak tersedia.":"Tanggal evaluasi di luar periode.");
  if(ev.reason)notes.push(ev.reason);
  if(["3.1.1","3.1.2","3.1.3","3.1.4","3.1.5"].includes(report.engine_version) && ["double","shoulders","engulfing"].includes(record.slug)){
    const at=prices.get(ev.pivots[0]?.date||m.start_date);
    const prior=data.bars.slice(at-5,at);
    notes.push("Tren sebelum pola · "+date(prior[0].date)+" – "+date(prior[4].date)+
      " · "+usd(prior[0].close)+" → "+usd(prior[4].close)+(["3.1.4","3.1.5"].includes(report.engine_version)?" · tren lima hari atau dua pergerakan berurutan menuju ekstrem.":" · kemiringan dan perubahan lima penutupan searah."));
    if(record.slug==="engulfing")notes.push("Badan candle kedua melebihi sepertiga rentang hariannya.");
  }
  if(["3.1.2","3.1.3","3.1.4","3.1.5"].includes(report.engine_version)){
    if(record.slug==="double")notes.push("Pivot pertama mencapai titik ekstrem dari tren lima hari sebelumnya.");
    if(record.slug==="shoulders")notes.push("Kedua bahu dan kepala memiliki jarak terhadap garis leher.");
    if(record.slug==="engulfing")notes.push("Badan candle pertama melebihi 10% rentangnya.");
    if(record.slug==="triangle")notes.push("Jarak antar sisi mengecil dan penembusan terjadi sebelum titik pertemuan kedua garis.");
    if(record.slug==="support"){
      const c=data.bars[prices.get(m.confirmation_date)];
      const move=m.direction==="bullish"?c.close-c.low:c.high-c.close;
      if(6*move<c.high-c.low)notes.push("Respons tipis · Harga berbalik dari ekstrem hanya "+pct(100*move/(c.high-c.low))+" dari rentang hari ini.");
    }
  }
  if(ev.zone)notes.push("Zona "+usd(ev.zone.lower)+" – "+usd(ev.zone.upper));
  if(ev.breakout_date)notes.push("Penembusan "+date(ev.breakout_date));
  if(ev.neckline.length)notes.push("Neckline akhir "+usd(ev.neckline.at(-1).price));
  if(m.score!=null)notes.push("Kemiripan "+record.config.algorithm.toUpperCase()+"   "+fmt(m.score)+"/100");
  if(m.components){
    const c=m.components;
    notes.push("Pola "+date(m.start_date)+" – "+date(m.confirmation_date)+" · Tersedia "+date((day(m.confirmation_date)+1)*86400000)+" 00.00 UTC");
    notes.push("Qetch-inspired "+pct(100*c.q)+" · PIP "+pct(100*c.pip)+" · Struktur "+pct(100*c.structure)+" · Support "+pct(100*c.support));
  }
  if(ev.candles)for(const c of ev.candles)notes.push(date(c.date,false)+" · Badan "+usd(c.body)+" · sumbu atas "+usd(c.upper_wick)+" · bawah "+usd(c.lower_wick));
  $("evidence").replaceChildren(...notes.map((s,i)=>{const el=document.createElement("p");el.textContent=s;if(!i)el.style.fontWeight="600";return el;}));
}
for(const key of ["direction","horizon","scope"])$(key).onchange=summary;
$("outcome").onchange=filterMatches;
$("match").onchange=show;
$("prev").onclick=()=>{$("match").selectedIndex--;show();};
$("next").onclick=()=>{$("match").selectedIndex++;show();};
summary();
