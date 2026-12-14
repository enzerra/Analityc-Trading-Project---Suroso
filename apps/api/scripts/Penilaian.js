document.title="BackSketch · Penilaian bentuk";
$("layout").style.display="block";
$("overview").hidden=true;
$("inspector").classList.add("review");
$("title").textContent="Penilaian pola";
$("period").textContent="Nilai bentuk sampai candle terakhir. Harga setelah konfirmasi disembunyikan.";
$("badge").hidden=true;
$("evidence").hidden=true;
$("tools").innerHTML='<button id="download" class="action">Unduh jawaban</button>';
$("picker").innerHTML='<button id="prev" aria-label="Sebelumnya">←</button>'+field("review","Sampel")+'<button id="next" aria-label="Berikutnya">→</button>';
$("legend").textContent="D · Tanggal sinyal";
$("foot").textContent="Sampel pertama dan terakhir per aturan yang terdeteksi. Unduh penilaian sebelum menutup halaman.";
const answers={};
options("review",data.samples.map((s,i)=>[i,(i+1)+" · "+date(s.date)]));
const values=["Sesuai","Tidak sesuai","Ragu"];
function show(){
  const i=$("review").selectedIndex;
  const s=data.samples[i];
  $("prev").disabled=i<=0;
  $("next").disabled=i<0||i>=data.samples.length-1;
  $("total").textContent=Object.keys(answers).length+" dari "+data.samples.length+" dinilai";
  $("visual").hidden=!s;
  if(!s){$("heading").textContent="Belum ada sampel";return;}
  $("family").textContent="SOL/USD · 1 HARI";
  $("heading").textContent=s.rule.replaceAll("_"," ").toUpperCase();
  draw(s.bars,s.date);
  $("extra").innerHTML='<div class="row"><p>Apakah bentuknya sesuai?</p><div class="row" id="answers"></div></div>';
  for(const v of values){
    const b=document.createElement("button");
    b.textContent=v;
    b.className=answers[i]===v?"chosen":"";
    b.setAttribute("aria-pressed",answers[i]===v);
    b.onclick=()=>{answers[i]=v;show();};
    $("answers").appendChild(b);
  }
}
$("review").onchange=show;
$("prev").onclick=()=>{$("review").selectedIndex--;show();};
$("next").onclick=()=>{$("review").selectedIndex++;show();};
$("download").onclick=()=>{
  const rows=data.samples.map((s,i)=>({date:s.date,rule:s.rule,answer:answers[i]||null}));
  const link=document.createElement("a");
  link.href=URL.createObjectURL(new Blob([JSON.stringify({hash:data.hash,rows},null,2)],{type:"application/json"}));
  link.download="BackSketch-Penilaian.json";link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
show();
