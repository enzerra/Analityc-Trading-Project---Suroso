// BackSketch • The same particle grid folds into each successive surface.
(()=>{
const canvas=document.querySelector('#sky'), ctx=canvas.getContext('2d',{alpha:true});
const scenes=[...document.querySelectorAll('.scene')],flash=document.querySelector('#flash');
const layer=()=>document.createElement('canvas'), raw=layer(), small=layer(), bloom=layer();
const source=raw.getContext('2d'), down=small.getContext('2d'), light=bloom.getContext('2d');
const {sin,cos,exp,max,min,pow,floor,PI,abs,sqrt}=Math, tau=PI*2;
const clamp=x=>max(0,min(1,x)),smooth=x=>(x=clamp(x),x*x*(3-2*x)),mix=(x,y,t)=>x+(y-x)*t;
const reduce=matchMedia('(prefers-reduced-motion: reduce)');
let seed=76432;
const rand=()=>((seed=Math.imul(1664525,seed)+1013904223|0)>>>0)/4294967296;
const normal=()=>rand()+rand()+rand()-1.5;
let W,H,frame,bits,nx,ny,rad,narrow,compact,scale,quality,phase=0,scrollPos=0,progress=0;
let mouseX=0,mouseY=0,fx=0,fy=0;
let density=1,slowFrames=0;
const N=250000, buf=()=>new Float32Array(N);
const fuzz=buf(),offset=buf(),gain=buf(),shift=buf(),sparks=buf(),gx=buf(),gy=buf(),gz=buf(),stars=buf();
for(let i=0;i<N;i++){
 const chaos=rand();
 fuzz[i]=normal()*(chaos<.58?.003:chaos<.92?.037:.135);
 offset[i]=normal()*(chaos<.58?.002:.06);
 gain[i]=(.55+pow(rand(),4)*2.1)*(chaos<.58?.9:chaos<.92?.86:.59);
 shift[i]=normal();sparks[i]=rand();stars[i]=rand();
 const r=pow(rand(),1.8), ang=10.8*pow(r,.59)+PI*(i%2)+normal()*(.25+.14*r)+(rand()<.2?rand()*tau:0);
 gx[i]=r*cos(ang);gy[i]=r*sin(ang);gz[i]=normal()*(.012+.04*r);
}
function resize(){
 const w=canvas.clientWidth,h=canvas.clientHeight;
 compact=w/h<1.1;narrow=w<701&&w<h;
 const dpi=min(devicePixelRatio||1,2,sqrt(2450000/(w*h)));
 W=canvas.width=raw.width=Math.round(w*dpi);H=canvas.height=raw.height=Math.round(h*dpi);
 small.width=bloom.width=Math.round(W/5);small.height=bloom.height=Math.round(H/5);
 rad=narrow?max(W*.61,H*.345):compact?min(H*.52,W*.54):min(max(H*.506,W*.305),W*.41);
 nx=min(1280,max(550,Math.round(rad*1.95)));ny=min(176,max(92,Math.round(rad*.291)));
 nx=Math.round(nx*density);ny=Math.round(ny*density);
 frame=source.createImageData(W,H); bits=frame.data;scale=rad/480;
 quality=min(2.3,max(.52,rad*rad/(nx*ny)*.62));read();
}
function read(){scrollPos=clamp(scrollY/(document.documentElement.scrollHeight-innerHeight||1))*5.98}
addEventListener('scroll',read,{passive:true});
addEventListener('resize',resize);
addEventListener('pointermove',e=>{mouseX=e.clientX/innerWidth-.5;mouseY=e.clientY/innerHeight-.5});
let dest=null, previousProgress=0, flashTime=-1;
const stops=[0,1.46,4.13,5.98];
const chapters=Array.from(document.querySelectorAll('[data-stop]'));
let chapter=-1;
for(const link of chapters)link.onclick=()=>jump(Number(link.dataset.stop));
function updateChapter(p){
 const index=p<.76?0:p<1.85?1:p<3.4?2:p<5.14?3:4;
 if(index===chapter)return;
 chapters[chapter]?.removeAttribute('aria-current');
 chapters[index].setAttribute('aria-current','step');chapter=index;
}
document.querySelectorAll('a[href^="#"]').forEach(a=>a.onclick=e=>{
 e.preventDefault();let end=stops[scenes.findIndex(s=>s.id===a.hash.slice(1))];
 jump(end)
});
function jump(end){
 let start=performance.now(),from=scrollPos;dest=end;
 function scroll(t){if(dest!==end)return;let k=reduce.matches?1:clamp((t-start)/1620);scrollTo(0,mix(from,end,smooth(k))/5.98*(document.documentElement.scrollHeight-innerHeight));if(k<1)requestAnimationFrame(scroll);else {dest=null;setTimeout(()=>scenes[end===2.57?1:stops.indexOf(end)]?.querySelector('a')?.focus({preventScroll:true}),200)}}
 requestAnimationFrame(scroll)
}
for(let type of ['wheel','touchstart','keydown'])addEventListener(type,()=>dest=null,{passive:true});
const palette=[];
for(let i=0;i<256;i++){
 const c=i/255, rgb=[[.14,.33,1],[.24,.415,1],[.40,.48,1],[.67,.49,.91],[.99,.46,.62],[1,.33,.23],[1,.242,.094],[1,.238,.11]],k=c*6.999,j=floor(k);
 palette.push(rgb[j].map((v,l)=>mix(v,rgb[j+1][l],k-j)))
}
function dot(at,value,col){
 bits[at]+=value*col[0];bits[at+1]+=value*col[1];bits[at+2]+=value*col[2];bits[at+3]=255
}
function plot(x,y,amp,c){
 if(x<0||y<0||x>=W-1||y>=H-1)return;
 const ix=x|0,iy=y|0,u=x-ix,v=y-iy,id=(iy*W+ix)*4;
 dot(id,amp*(1-u)*(1-v),c);dot(id+4,amp*u*(1-v),c);
 dot(id+W*4,amp*(1-u)*v,c);dot(id+W*4+4,amp*u*v,c)
}
function show(el,v,shift){
 const enabled=v>.42;
 if(el.inert===enabled){el.inert=!enabled;el.classList.toggle('active',enabled)}
 el.style.opacity=v; el.style.visibility=v?'visible':'hidden';
 if(v){el.style.transform='translateY('+shift+'vh)';el.style.filter=v>.995?'none':'blur('+(1-v)*10+'px)'}
}
// Carry the existing particles into a rotating disk. The camera approaches
// the disk axis until the event horizon fills the viewport.
let flight=null;
function fly(e){
 if(e.button!==0||e.altKey||e.ctrlKey||e.metaKey||e.shiftKey||reduce.matches)return;
 e.preventDefault();
 if(flight)return;
 dest=null;
 const url=e.currentTarget.href;
 flight={url,start:performance.now(),p:progress,origin:progress>4};
 document.documentElement.classList.add('moving');
 for(const scene of scenes)scene.inert=true;
 document.querySelector('.screen').setAttribute('aria-busy','true');
}
for(const a of document.querySelectorAll('a.primary:not([href^="#"]),#draw a:not([href^="#"]),.galaxyLink'))a.addEventListener('click',fly);
addEventListener('pageshow',e=>{
 if(!e.persisted)return;
 flight=null;
 document.documentElement.classList.remove('moving');
 document.querySelector('.screen').removeAttribute('aria-busy');
 dirty=true;
});
function eventHorizon(time){
 const rise=smooth(time/.43),roll=smooth((time-.09)/.73),dive=clamp((time-.35)/.65);
 const cx=W/2,cy=H*(.535-.035*roll);
 const radius=min(W,H)*(.001+.17*rise)/(1-.987*dive**3);
 const angle=.043-.24*roll+.72*dive*dive;
 const flat=.24+.76*roll;
 return {cx,cy,radius,angle,flat,roll,rise,dive,time};
}
function lens({cx,cy,radius:r,angle,flat,roll,rise,dive,time}){
 const m=min(W,H);
 ctx.save();ctx.translate(cx,cy);ctx.rotate(angle);
 ctx.globalCompositeOperation='lighter';
 // Two ribbons of lensed light wrap around the silhouette.
 const tone=ctx.createLinearGradient(-r,0,r,0);
 ['#ff6038','#ffbf93','#fff8f0','#cbdaff','#4672ff'].forEach((c,i)=>tone.addColorStop(i/4,c));
 ctx.strokeStyle=tone;
 for(let k=0;k<82;k++){
  const f=k/82,s=1+f*f*.88;
  ctx.globalAlpha=rise*(1-f)*(.13+.28*stars[k]);
  ctx.lineWidth=max(.6,m*.0012*(1+dive));
  ctx.beginPath();
  ctx.ellipse(0,0,r*s,r*(1+(s-1)*flat),0,stars[k]*tau+time*5,stars[k]*tau+time*5+2.6);
  ctx.stroke()
 }
 const flare=ctx.createRadialGradient(0,0,r*.97,0,0,r*2.2);
 flare.addColorStop(0,'#fffafc');flare.addColorStop(.025,'#ffb997b0');flare.addColorStop(.095,'#ff724332');flare.addColorStop(1,'#ff452000');
 ctx.globalAlpha=rise;ctx.fillStyle=flare;ctx.fillRect(-r*2.2,-r*2.2,r*4.4,r*4.4);
 ctx.save();ctx.scale(1,.03+flat*.09);
 ctx.globalAlpha=rise*(1-roll)*.65;ctx.fillStyle=tone;ctx.beginPath();ctx.ellipse(0,0,r*4.3,r*.73,0,0,tau);ctx.fill();ctx.restore();
 ctx.globalCompositeOperation='source-over';ctx.globalAlpha=rise;
 ctx.beginPath();ctx.arc(0,0,r,0,tau);ctx.fillStyle='#010106';ctx.fill();
 ctx.lineWidth=m*.0027;ctx.strokeStyle=tone;ctx.stroke();
 // As the camera accelerates, stars trace perspective streaks through the tunnel.
 ctx.globalCompositeOperation='lighter';
 for(let i=0;i<930;i++){
  const a=tau*sparks[i]+.32*time;
  const z=(stars[i]+time*.34+dive**3*.62)%1,dist=m*.034/(1.012-z);
  const x=cos(a)*dist,y=sin(a)*dist,tail=.008+dive**4*.92;
  ctx.globalAlpha=clamp(roll*.27+dive*.8)*z*z;
  ctx.strokeStyle=i%4===0?'#ff9972':i%2?'#88acff':'#ffedfb';
  ctx.lineWidth=max(.5,m*.0012*z);
  ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x*(1+tail),y*(1+tail));ctx.stroke();
 }
 ctx.restore();
 const exit=smooth((time-.848)/.15);
 if(exit>0){
  const r=m*(.001+exit*2.8),white=ctx.createRadialGradient(cx,cy,0,cx,cy,r);
  white.addColorStop(0,'#fff');white.addColorStop(.55,'#fff');white.addColorStop(.73,'#bdceffcc');white.addColorStop(1,'#7596ff00');
  ctx.fillStyle=white;ctx.fillRect(0,0,W,H)
 }
 flash.style.background='white';flash.style.opacity=smooth((time-.946)/.05)
}

// Illustrative turning points. This animation shares no data with the backtest.
const examples=[
 {name:'Double bottom',key:'double',side:'Bullish',pivots:[[0,.89],[4,.78],[12,.11],[20,.62],[28,.12],[36,.87],[40,.96]],neck:.62,
  copy:'Two lows form near the same price. Test whether the rebound lasted after the price broke above the middle peak.'},
 {name:'Head & shoulders',key:'head',side:'Bearish',pivots:[[0,.12],[4,.23],[10,.68],[15,.34],[20,.94],[25,.34],[30,.67],[36,.12],[40,.04]],neck:.34,
  copy:'A taller peak sits between two lower ones. Test whether the decline continued after the price fell below the neckline.'}
];
const graphic=document.querySelector('#match'),nameEl=graphic.querySelector('h2'),summaryEl=graphic.querySelector('p');
const testLink=graphic.querySelector('a'),kicker=graphic.querySelector('.eyebrow span');
const selectors=[...graphic.querySelectorAll('button')];
const stacked=matchMedia('(max-aspect-ratio: 11/10)');
let active=-1;
function series(example){
 const pivots=example.pivots,values=[];
 for(let i=0,segment=1;i<=40;i++){
  while(i>pivots[segment][0])segment++;
  const [start,from]=pivots[segment-1],[end,to]=pivots[segment];
  const q=(i-start)/(end-start);
  const variation=(.073*sin(2.21*i)+.04*sin(4.8*i))*sin(PI*q);
  values.push(mix(from,to,q)+variation);
 }
 return values
}
const [bottom,shoulders]=examples.map(series);
function priceField(scroll,t){
 const morph=smooth((scroll-1.61)/.48);
 const index=morph<.5?0:1,model=examples[index];
 if(active!==index){
  active=index;
  nameEl.textContent=model.name;summaryEl.textContent=model.copy;
  testLink.href='workspace/index.html?pattern='+model.key;
  kicker.textContent=model.side+' reversal';
  selectors.forEach((button,k)=>button.setAttribute('aria-pressed',String(k===index)));
 }
 const fade=1-4*morph*(1-morph);
 graphic.querySelector('.patternText').style.opacity=.78+.22*fade;
 const stack=stacked.matches,midY=stack?.247:.5;
 const width=W*(stack?.88:.515),height=min(H*(stack?.31:.51),width*.68);
 const start=W*(stack?.06:.052)+fx*.009*W;
 const center=H*midY+fy*.012*H;
 const gap=width/40,unit=gap*.63;
 const mapY=value=>center+(.5-value)*height;
 const candles=[];
 for(let k=0;k<=40;k++){
  const open=k?candles[k-1].close:mapY(.83-.64*morph);
  const close=mapY(mix(bottom[k],shoulders[k],morph)+.005*sin(t*1.6+k*.72));
  const high=min(open,close)-height*(.017+.036*stars[k+110]);
  const low=max(open,close)+height*(.018+.031*stars[k+730]);
  const x=start+gap*k;
  const body=max(unit*.39,abs(open-close)),mid=(open+close)*.5;
  const hot=smooth((close-open)/unit+.5);
  candles.push({x,close,high,low,mid,body,hot});
 }
 const path=model.pivots.slice(1,-1).map(([k,v])=>[candles[k].x,mapY(v)]);
 const trace=index?smooth((scroll-1.96)/.53):smooth((scroll-.87)/.54);
 return {gap,unit,candles,start,width,height,center,path,trace,fade,neck:mapY(model.neck)}
}
function strokePattern(field,visibility,t){
 const {path,trace,gap,unit,start,width,neck,fade,height,center}=field;
 const px=max(.8,canvas.width/canvas.clientWidth);
 ctx.save();ctx.globalCompositeOperation='source-over';ctx.globalAlpha=visibility;
 const grid=ctx.createLinearGradient(start,0,start+width,0);
 grid.addColorStop(0,'#97aaff00');grid.addColorStop(.22,'#97aaff29');grid.addColorStop(.78,'#97aaff29');grid.addColorStop(1,'#97aaff00');
 ctx.strokeStyle=grid;ctx.lineWidth=px*.75;
 ctx.beginPath();
 for(let i=-3;i<=3;i++){let y=center+i*height/5;ctx.moveTo(start-gap,y);ctx.lineTo(start+width+gap,y)}
 ctx.stroke();
 ctx.globalAlpha=visibility*fade;
 ctx.strokeStyle='#ccd6ff88';ctx.lineWidth=px;ctx.setLineDash([4*px,6*px]);
 ctx.beginPath();ctx.moveTo(start,neck);ctx.lineTo(start+width,neck);ctx.stroke();ctx.setLineDash([]);
 const length=trace*(path.length-1);
 ctx.strokeStyle='#fcfdff';ctx.lineWidth=max(px*1.65,unit*.145);
 ctx.shadowColor='#a0b9ff';ctx.shadowBlur=px*7;ctx.lineCap='round';ctx.lineJoin='round';
 ctx.beginPath();ctx.moveTo(...path[0]);
 for(let i=1;i<path.length;i++){
  const k=clamp(length-i+1);
  ctx.lineTo(mix(path[i-1][0],path[i][0],k),mix(path[i-1][1],path[i][1],k));
  if(k<1)break
 }
 ctx.stroke();
 for(let i=0;i<=length;i++){
  const [x,y]=path[i],r=max(px*3.4,unit*.41);
  ctx.beginPath();ctx.arc(x,y,r,0,tau);ctx.fillStyle='#070918';ctx.fill();ctx.stroke();
 }
 ctx.restore()
}

selectors.forEach((button,k)=>button.onclick=()=>jump(k?2.57:1.46));
function draw(scroll,t,entrance,portal=null){
 const p=scroll<1.56?scroll:max(1.56,scroll-1.08);

 const s=(a,b)=>smooth((p-a)/(b-a));
 const assemble=s(.18,.94),wave=s(1.86,2.86),tunnel=s(3.36,4.03),galaxy=s(4.06,4.61);
 if (previousProgress<4.23 && p>=4.23) flashTime=t;
 previousProgress=p;
 const pop=reduce.matches?0:.72*exp(-((t-flashTime)**2)/.009);
 flash.style.opacity=pop;
 const v0=(1-s(.07,.51))*(1-.68*entrance),v1=s(.72,1.02)*(1-s(1.83,2.14)),v2=s(2.61,2.99)*(1-s(3.32,3.7)),v3=s(4.38,4.81);
 show(scenes[0],v0,-p*14+entrance*2);show(scenes[1],v1,(1-v1)*4);show(scenes[2],v2,(3.06-p)*16);show(scenes[3],v3,(1-v3)*5);
 if(portal)for(const el of scenes){
  el.style.opacity=Number(el.style.opacity)*(1-smooth(portal.time/.18));
  el.style.transform='scale('+(1+portal.time*.46)+')';
  el.style.filter='blur('+min(16,portal.time*60)+'px)';
  el.inert=true;
 }
 bits.fill(0);
 const centerX=W*(.5+fx*.021),centerY=H*(.5+fy*.022),base=rad*(1+entrance*.46);
 const dust=nx*ny*.041;
 for(let i=0;i<dust;i++)plot(((stars[i]+t*.0009*shift[i]+1)%1)*W,sparks[i]*H,(12+70*stars[i+1500]**7)*min(2,scale)*(.36+galaxy),palette[80]);
 const ga=cos(t*.095),gb=sin(t*.095),gzScale=min(W*.49,H*.87)*(1.06+2.6*(1-galaxy)),coreY=H*(.535-.035*(1-galaxy));
 const rGain=quality*149,scatter=sin(PI*assemble);
 const market=assemble>0&&wave<1?priceField(scroll,t):null;
 const perspective=narrow?min(.88,W*.63/rad):1;
 const breathe=sin(t*.64)*.011;
 const veil=(1-assemble)*(portal?1-smooth(portal.time/.22):1);
 const warp=sin(PI*wave),blast=sin(PI*galaxy);
 for(let j=0;j<nx;j++){
 const u=j/nx,a=u*tau,ct=cos(a),st=sin(a);
 const contour=1+breathe+.032*sin(3*a+.6*t)+.017*sin(5*a-.62*t)+.012*cos(8*a+.53*t)+.009*cos(13*a-.8*t)+.004*sin(24*a+.91*t);
 const flow=2.5*sin(3*a+.51*t)+.91*sin(7*a-.63*t)+t*.6+5*a;
 const field=.062+.019*sin(6*a+t)+.017*cos(3*a-.5*t);
 const hue=.48+.415*ct-.58*st+.072*sin(a*4+t*.35);
 const col=palette[clamp(hue)*255|0];
 const dx=ct+fy*.035*st,dy=st+fx*.035*ct;
 const wind=sin(u*9+t*.56)+.48*sin(u*17-.5*t)+.21*cos(u*33+t*.78);
 const wx=(u-.5)*1.44,wh=H*(.685+.32*wx*wx+.025*wind);
 const whue=clamp(.49+wx*1.31+.07*sin(u*14+t*.34));
 const pulse=(1-assemble)*rGain;
 for(let k=0;k<ny;k++){
 const i=j*ny+k,v=k/ny,q=v-.5,noise=fuzz[i];
 let x=0,y=0,light=0,color=col;
 if(assemble<1){
 const l=v*tau, ripple=flow+l*1.88;
 const band=contour+field*sin(ripple)+.034*cos(2*l-4*a+.47*t)+.021*sin(11*a+3*l+t*.59)+.01*sin(23*a+l*4-.82*t)+.055*q;
 const radius=base*(band+noise);
 x=centerX+(dx*radius-st*offset[i]*base*.19)*perspective;
 y=centerY+dy*radius+ct*offset[i]*base*.19;
 light=pulse*gain[i]*(1+.27*cos(2*a+.5*t+l));
 }
 if(assemble>0&&wave<1){
  const candle=market.candles[floor(u*41)];
  const {gap,unit,height}=market;
  const wick=stars[i]<.105,loose=stars[i]>.72;
  const flicker=sin(t*1.27+shift[i]*8+candle.x*.008);
  const spread=(loose?.89:.032)+.09*flicker;
  const dx=wick?.098:1;
  const xx=candle.x+unit*((sparks[i]-.5)*dx+noise*1.5+shift[i]*spread);
  const yy=(wick?mix(candle.high,candle.low,v):candle.mid+q*candle.body)
   +height*(noise*.26+(loose?offset[i]*2.1:0)+.0016*flicker);
  x=mix(x,xx,assemble)+scatter*W*.22*shift[i];
  y=mix(y,yy,assemble)+scatter*H*.29*(sparks[i]-.5);
  const density=clamp(unit*candle.body*41/(nx*ny))+.13;
  light+=assemble*gain[i]*(loose?42:wick?84:154)*density*(1+flicker*.24);
  color=palette[clamp(mix(hue,.13+.77*candle.hot+.078*shift[i],assemble))*255|0]
 }
 if(wave>0&&tunnel<1){
 const z=q*2,dy=.048*sin(13*u+z*3+t*.77)+.015*cos(32*u-z*5-t*.6)+.008*sin(58*u+4*z+t*1.1);
 let xx=W*(wx*(1+.34*z)+.5+noise*.072);
 let yy=wh+H*(.12*z+.11*z*z+dy*(.68+z*.3)+noise*.21);
 if(warp>0){xx+=W*(shift[i]*.44+sin(a)*.14)*warp;yy-=H*(.27+.79*(stars[i]-.5))*warp}
 x=mix(x,xx,wave);y=mix(y,yy,wave);
 color=palette[clamp(mix(.18,whue+q*.07,wave))*255|0];
 light=mix(light,(86+94*sin(v*94)**8)*(1-v*.85)*quality*gain[i],wave)+warp*80*gain[i];
 }
 if(tunnel>0&&galaxy<1){
 const z=(v+t*.074)%1,r=(.094+pow(z,3)*1.02+noise*.1)*H*(1+blast*3.1);
 const aa=a+z*1.45+t*.19;
 x=mix(x,W*.5+r*cos(aa),tunnel);y=mix(y,H*.49+r*sin(aa)-z*H*.15,tunnel);
 color=palette[clamp(mix(whue,.5+.43*cos(aa)+shift[i]*.24,tunnel))*255|0];
 light=mix(light,(20+z*143)*quality*gain[i],tunnel);
 }
 if(galaxy>0){
 const r2=gx[i]*gx[i]+gy[i]*gy[i],rx=(ga*gx[i]-gb*gy[i])*gzScale,ry=(gb*gx[i]+ga*gy[i])*gzScale;
 x=mix(x,W*.5+rx,galaxy);y=mix(y,coreY+ry*.232+rx*.043+gz[i]*gzScale,galaxy);
 color=palette[clamp(.83-.72*min(1,sqrt(r2)*1.75)+shift[i]*.18)*255|0];
 light=mix(light,(.19+stars[i]**3*1.53)*quality*126*gain[i]*(1.12-.64*r2),galaxy);
 }
 if(portal){
  const {cx,cy,time,radius,flat,angle}=portal;
  const a=tau*stars[i]+(.8+4.3*time*time)/(1+sparks[i]*3)+gx[i]*3.4;
  const r=1.006+4.6*sparks[i]**2.55+abs(noise);
  const xx=cos(a)*r,yy=sin(a)*r*flat;
  const weight=smooth(time/(flight.origin?.35:.45));
  x=mix(x,cx+(xx*cos(angle)-yy*sin(angle))*radius,weight);
  y=mix(y,cy+(xx*sin(angle)+yy*cos(angle))*radius,weight);
  const hot=.49-.43*cos(a)-.18*sin(a*3+r*4+time*6)+.21*shift[i];
  color=palette[clamp(hot)*255|0];
  light=mix(light,quality*(57+155*gain[i])*min(1,1.6/r),weight);
 }
 plot(x,y,light,color);
 }
 }
 source.putImageData(frame,0,0);
 // Accentuate the folds with fine threads that follow the moving particle field.
 if(veil>0){
  source.save();source.globalCompositeOperation='lighter';
  const grad=source.createLinearGradient(centerX-base*.58,centerY+base*.79,centerX+base*.58,centerY-base*.79);
  ['#396bff','#5c87ff','#afa5ff','#ffac9a','#ff6845','#ff4f28'].forEach((c,i)=>grad.addColorStop(i/5,c));
  source.strokeStyle=grad;
  source.lineWidth=max(.55,scale*.81);
  for(let k=0;k<72;k++){
   const z=k/72*2-1,l=z*1.42+t*.28;
   source.beginPath();source.globalAlpha=veil*veil*(.09+.29*stars[k]**3);
   for(let j=0;j<=480;j++){
    const a=j*tau/480,ct=cos(a),st=sin(a);
    const contour=1+breathe+.032*sin(3*a+.6*t)+.017*sin(5*a-.62*t)+.012*cos(8*a+.53*t)+.009*cos(13*a-.8*t)+.004*sin(24*a+.91*t);
    const dr=.046*sin(4*a+.94*t+z*2.4)+.026*sin(9*a+l*2)+.012*cos(17*a-l*3)+.007*sin(22*a+l*2)+.006*sin(33*a+l*3)+.035*z;
    const r=base*(contour+dr+shift[k]*.006)*(1-.7*assemble);
    source.lineTo(centerX+(ct+fy*.035*st)*r*perspective,centerY+(st+fx*.035*ct)*r)
   }
   source.stroke()
  }
  source.restore()
 }
 down.clearRect(0,0,small.width,small.height);down.drawImage(raw,0,0,small.width,small.height);
 ctx.clearRect(0,0,W,H);ctx.globalCompositeOperation='lighter';ctx.drawImage(raw,0,0);
 for(const factor of [.016,.061,.158]){
 light.clearRect(0,0,bloom.width,bloom.height);
 light.filter='blur('+max(1,rad*factor/5)+'px)';light.drawImage(small,0,0);
 ctx.globalAlpha=(factor===.016?.99:factor===.061?.93:.68)*(1-.29*galaxy);
 ctx.drawImage(bloom,0,0,W,H)
 }
 ctx.globalAlpha=1;
 if(market&&!portal&&v1>0)strokePattern(market,v1,t);
 if(galaxy>0){
 const r=gzScale*.208,glow=ctx.createRadialGradient(0,0,0,0,0,r);
 glow.addColorStop(0,'white');glow.addColorStop(.1,'#fff7e4');glow.addColorStop(.28,'#ff5c3dba');glow.addColorStop(1,'#ff250000');
 ctx.save();ctx.globalAlpha=galaxy*(portal?1-portal.rise:1);ctx.translate(W/2,coreY);ctx.scale(1,.63);ctx.fillStyle=glow;ctx.fillRect(-r,-r,r*2,r*2);ctx.restore()
 }
}
resize();progress=scrollPos;
let last=0,init=performance.now(),dirty=true;
function loop(now){
 requestAnimationFrame(loop);
 const dt=min(80,now-last);
 if(dt<15)return;
 if(reduce.matches&&!flight&&!dirty&&progress===scrollPos)return;
 // Keep the same geometry and colour on slower displays. Sample a smaller grid only after sustained delays.
 if(!flight&&!reduce.matches&&density>.71&&now-init>1500){
  slowFrames=dt>44?slowFrames+1:max(0,slowFrames-1);
  if(slowFrames>=18){density-=.15;slowFrames=0;resize()}
 }
 last=now;dirty=false;
 const ease=reduce.matches?1:1-exp(-dt/98);
 progress+=ease*(scrollPos-progress);if(abs(scrollPos-progress)<.0005)progress=scrollPos;
 fx+=(mouseX-fx)*ease*.48;fy+=(mouseY-fy)*ease*.48;
 if(!reduce.matches)phase+=dt*.001;
 updateChapter(progress);
 if(flight){
  const pct=reduce.matches?1:clamp((now-flight.start)/2060);
  if(!flight.done){
   draw(flight.p,phase,0,eventHorizon(pct));lens(eventHorizon(pct));
   if(pct===1){flight.done=true;location.assign(flight.url)}
  }
 }else draw(progress,phase,reduce.matches?0:pow(1-clamp((now-init)/1200),4))
}
addEventListener('resize',()=>dirty=true);
reduce.addEventListener('change',()=>dirty=true);
requestAnimationFrame(loop)
})();
