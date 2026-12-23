'use strict';
const $=s=>document.querySelector(s),TAU=Math.PI*2,clamp=(x,a,b)=>x<a?a:x>b?b:x,mix=(a,b,t)=>a+(b-a)*t,ease=x=>{x=clamp(x,0,1);return x*x*(3-2*x)};
const calm=matchMedia('(prefers-reduced-motion: reduce)').matches;
// 型紙: 長さ(拍)と、音階の上での段。曲の全部の音がここから生まれる
const TD=[2,2,1,1,2,1.5,.5,.5,.5,1,4],TP=[0,4,3,4,5,4,0,1,0,-1,0],TS=[];TD.reduce((a,d,i)=>(TS[i]=a,a+d),0);
const V={ // 声部: 名前・紙の色・音源の束
 vn:['ヴァイオリン','#d9452f','vn'],va:['ヴィオラ','#ef8f3c','va'],vc:['チェロ','#20549c','vc'],cb:['コントラバス','#16243f','cb'],fl:['フルート','#f7f5ee','fl'],
 hq:['ハープ','#1f8a6a','hp'],hp:['ハープ','#1f8a6a','hp'],pr:['ピアノ','#24242a','pf'],pl:['ピアノ','#24242a','pf'],mb:['マリンバ','#f3c623','mb'],be:['鐘','#eda9b8','be'],dr:['太鼓','#8a5a38','dr']};
const LIST=['vn','va','vc','cb','fl','hp','pf','mb','be','dr'],NAME={},COL={};for(const k in V){NAME[V[k][2]]=V[k][0];COL[V[k][2]]=V[k][1]}
const SEC=[[0,'ひとり','チェロが十一の音をひと回り弾く。それが型紙。同じ形の板が、高さを変えて次々に重なる。','#e2b13c'],
 [64,'鏡','板の上下を返すと、のぼる節はくだる節になる。元の板と返した板が、向かい合って鳴る。','#a9c9bd'],
 [128,'はやい板','二分の一、四分の一に縮めた板が先を争う。調は、だんだん暗いほうへ降りていく。','#e6896b'],
 [224,'おそい板','コントラバスが八倍に延ばした板を弾きはじめる。回り終えるのは、塔のいちばん上。','#5f8796'],
 [288,'塔','八倍から四分の一まで、六とおりの速さの板が積み重なり、同じ瞬間に回り終える。','#dfe3df'],
 [352,'かえり','型紙が長調で戻る。最後はハープが裏返した板を、終わりから始めへ読む。','#e2b13c']];
const BT=DATA.beats,S=DATA.S,END=DATA.end;
const interp=(x,i,j)=>{let a=0,b=BT.length-1;if(x<=BT[0][i])return BT[0][j];if(x>=BT[b][i])return BT[b][j];while(b-a>1){const m=a+b>>1;BT[m][i]<=x?a=m:b=m}const p=BT[a],q=BT[b];return p[j]+(q[j]-p[j])*(x-p[i])/(q[i]-p[i]||1)};
const secOf=b=>interp(b,0,1),beatOf=t=>interp(t,1,0);
for(const s of S)s.N=[];for(const[i,k,t,e,m]of DATA.N)S[i].N.push({k,t,e,m});
const byV={};for(const v in V)byV[v]=S.filter(s=>s.v===v);
// 板を「弾く順」に並べ直したもの
const SHAPE=[0,1,2,3].map(f=>{const o=[];let y=0;for(let i=0;i<11;i++){const j=f&2?10-i:i;o.push([y,y+TD[j],TP[j]]);y+=TD[j]}return o});
/* ---------------------------------------------------------------- 音 */
const A={ctx:null,play:false,pos:0,org:0,buf:new Map,src:new Set,off:0,mute:new Set,solo:new Set,all:false};
const CH=DATA.chunks,b64=s=>{const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return u.buffer};
function graph(ctx){ // 声部 → 初期反射(位置ごと) と 残響 → 出力
  const out=ctx.createGain(),late=ctx.createConvolver(),wet=ctx.createGain(),bus=ctx.createGain(),g={},sr=ctx.sampleRate;out.gain.value=DATA.mix.master;wet.gain.value=DATA.mix.wet;
  const put=(c,[l,r])=>{const b=ctx.createBuffer(2,l.length,sr);b.copyToChannel(l,0);b.copyToChannel(r,1);c.normalize=false;c.buffer=b};
  put(late,lateIR(sr));bus.connect(late).connect(wet).connect(out);
  for(const s of LIST){const i=ctx.createGain(),d=ctx.createConvolver(),n=ctx.createGain();i.channelCount=1;i.channelCountMode='explicit';put(d,earlyIR(s,sr));n.gain.value=DATA.mix.send[s];i.connect(d).connect(out);i.connect(n).connect(bus);g[s]=i}
  return{out,g}}
async function probe(ctx){ // MP3 の復号で頭に何標本の遅れが付くかは環境で違う。印の音を復号して実測する
  const b=await ctx.decodeAudioData(b64(DATA.probe.d)),x=b.getChannelData(0);let k=0;for(let i=0;i<x.length;i++)if(Math.abs(x[i])>Math.abs(x[k]))k=i;return k/b.sampleRate-DATA.probe.t}
let boot=null;function start0(){if(A.ctx&&A.ctx.state!=='running')A.ctx.resume();return boot||=(async()=>{const C=window.AudioContext||window.webkitAudioContext;A.ctx=new C({latencyHint:'playback'});A.ctx.resume();const g=graph(A.ctx);A.g=g.g;A.vol=A.ctx.createGain();g.out.connect(A.vol).connect(A.ctx.destination);A.off=await probe(A.ctx);gains(0)})()}
const need=(p,q)=>CH.filter(c=>c.t<q&&c.t+c.n>p);
function load(c){let p=A.buf.get(c);if(!p){p=A.ctx.decodeAudioData(b64(c.d)).then(b=>c.b=b);A.buf.set(c,p);if(A.buf.size>44)for(const k of A.buf.keys())if(k.t+k.n<now()-2||k.t>now()+20){A.buf.delete(k);k.b=null;if(A.buf.size<=36)break}}return p}
function sched(c){ // 一片を、時計の決まった時刻に置く。片どうしは 20ms の直線で重ねてつなぐ
  if(c.on||!c.b)return;const ct=A.ctx.currentTime,X=.02,s=A.ctx.createBufferSource(),g=A.ctx.createGain();s.buffer=c.b;let at=A.org+c.t,o=A.off+DATA.pre,skip=Math.max(0,ct+.01-at);if(skip>=c.n)return;
  const L=c.n+X;g.gain.value=1;if(skip<=0){if(c.l){g.gain.setValueAtTime(0,at);g.gain.linearRampToValueAtTime(1,at+X)}}else{g.gain.setValueAtTime(0,at+skip);g.gain.linearRampToValueAtTime(1,at+skip+.012)}
  if(c.r){g.gain.setValueAtTime(1,at+c.n);g.gain.linearRampToValueAtTime(0,at+L)}
  s.connect(g).connect(A.g[c.s]);s.start(at+skip,o+skip,L-skip);c.on=s;s.g=g;A.src.add(c);s.onended=()=>{if(c.on===s){c.on=null;A.src.delete(c)}}}
function halt(){const t=A.ctx.currentTime;for(const c of A.src){const s=c.on;s.g.gain.cancelScheduledValues(t);s.g.gain.setTargetAtTime(0,t,.012);s.stop(t+.08);c.on=null}A.src.clear()}
let tok=0;
async function play(from){const k=++tok;A.want=true;await start0();if(A.ctx.state!=='running')await A.ctx.resume();if(from!=null)A.pos=from;if(A.pos>=END-.05)A.pos=0;const p=A.pos;halt();A.play=false;
  const slow=setTimeout(()=>k===tok&&($('#msg').textContent='音を用意しています'),400);await Promise.all(need(p-.1,p+3).map(load));clearTimeout(slow);$('#msg').textContent='';if(k!==tok)return;
  A.org=A.ctx.currentTime+.1-p;A.play=true;pump()}
function pause(){tok++;A.want=false;if(A.play){A.pos=clamp(now(),0,END);A.play=false;halt()}}
function pump(){if(!A.play)return;const p=A.ctx.currentTime-A.org;for(const c of need(p-.05,p+7))if(!c.on){if(c.b)sched(c);else load(c).then(()=>A.play&&need(A.ctx.currentTime-A.org-.05,A.ctx.currentTime-A.org+8).includes(c)&&sched(c))}
  if(p>END+3.5){A.play=false;A.want=false;A.pos=END}}
setInterval(pump,200);
function now(){ // いま耳に届いているはずの曲中の時刻。基準は AudioContext の時計
  if(!A.play)return A.pos;const c=A.ctx;let t=c.currentTime-(c.outputLatency||c.baseLatency||0);if(c.getOutputTimestamp){const s=c.getOutputTimestamp();if(s.performanceTime>0&&s.contextTime>0){const u=s.contextTime+(performance.now()-s.performanceTime)/1000;if(Math.abs(u-t)<.5)t=u}}
  return Math.max(A.floor??-9,t-A.org)}
const heard=s=>A.solo.size?A.solo.has(s):!A.mute.has(s);
function gains(k=.03){if(!A.g)return;for(const s of LIST){const g=A.g[s].gain,v=heard(s)?DATA.mix.g[s]:0;k?g.setTargetAtTime(v,A.ctx.currentTime,k):g.value=v}A.vol.gain.setTargetAtTime(A.all?0:1,A.ctx.currentTime,.02)}
function seek(t){t=clamp(t,0,END);if(A.want)play(t);else A.pos=t}
let gl=0;function grain(t){ // 板を手で回している間は、その場所の音を短く切って鳴らす
  if(!A.g||performance.now()-gl<62)return;gl=performance.now();for(const c of need(t,t+.05)){if(!c.b){load(c);continue}const s=A.ctx.createBufferSource(),g=A.ctx.createGain(),n=A.ctx.currentTime+.005;s.buffer=c.b;g.gain.setValueAtTime(0,n);g.gain.linearRampToValueAtTime(.8,n+.025);g.gain.setValueAtTime(.8,n+.07);g.gain.linearRampToValueAtTime(0,n+.13);s.connect(g).connect(A.g[c.s]);s.start(n,A.off+DATA.pre+t-c.t,.14)}}
/* ---------------------------------------------------------------- 絵 */
const cv=$('#cv'),cx=cv.getContext('2d'),mp=$('#map'),mx=mp.getContext('2d');let W=0,H=0,D=1,R0=100,CX=0,CY=0;
const BASE={.25:.27,.5:.36,1:.53,2:.68,4:.82,8:.95};
let KA=.046; // 一段あたりの出っ張り(半径に対する割合)
const st={};for(const v in V)st[v]={r:0,a:0,sg:1,flip:0,from:null,s:null,pop:0};
let ovl=0,ovT=0,few=1;
function prof(sh,x){ // 弾く順の拍 x での段。継ぎ目は短い坂
  const h=.13;x=((x%16)+16)%16;for(let i=0;i<11;i++){const[a,b,p]=sh[i];if(x<b||i===10){const q=sh[(i+10)%11][2],n=sh[(i+1)%11][2];if(x-a<h)return mix((q+p)/2,p,ease((x-a)/h));if(b-x<h)return mix((p+n)/2,p,ease((b-x)/h));return p}}}
const GRID=(()=>{const g=new Set;for(let i=0;i<=128;i++)g.add(i/8);for(const s of SHAPE)for(const[a]of s)for(let k=-5;k<=5;k++)g.add(clamp(a+k*.026,0,16));return[...g].sort((a,b)=>a-b)})();
const OUT=SHAPE.map(s=>GRID.map(x=>prof(s,x))); // 形ごとの輪郭
const cur=(v,t)=>{let r=null;for(const s of byV[v])if(t>=s.t0-1.01&&t<s.t1+.05)r=!r||t>=s.t0?s:r;return r};
const hex=(c,k)=>{const n=parseInt(c.slice(1),16),f=x=>Math.round(k>0?mix(x,255,k):x*(1+k));return`rgb(${f(n>>16)},${f(n>>8&255)},${f(n&255)})`};
const SH={};for(const v in V)SH[v]={c:V[v][1],lo:hex(V[v][1],-.16),hi:v==='fl'?'#ffffff':hex(V[v][1],.34),back:hex(V[v][1],v==='fl'?-.07:.16),ln:v==='fl'||v==='mb'||v==='be'?'rgba(20,26,34,.28)':'rgba(255,255,255,.30)'};
const grainP=(()=>{const c=document.createElement('canvas');c.width=c.height=160;const x=c.getContext('2d'),d=x.createImageData(160,160);let s=7;for(let i=0;i<d.data.length;i+=4){s=(s*16807)%2147483647;const v=s%255;d.data[i]=d.data[i+1]=d.data[i+2]=v>127?255:0;d.data[i+3]=Math.abs(v-127)*.085}x.putImageData(d,0,0);return c})();
let pat=null;
function size(){D=Math.min(2,devicePixelRatio||1);const b=cv.getBoundingClientRect();W=b.width;H=b.height;cv.width=W*D;cv.height=H*D;R0=Math.min(W*.485,H*.475);CX=W/2;CY=H/2+R0*.02;pat=cx.createPattern(grainP,'repeat');mapBase()}
function step(dt,t){ // 板ごとの状態を目標へ寄せる
  const act=[];for(const v in V){const q=st[v],s=cur(v,t);if(s!==q.s){if(s){if(q.s&&q.a>.3){if((s.f&2)!==(q.s.f&2)&&!calm){q.flip=1;q.from=q.s}}else{q.sg=s.f&1?-1:1;q.r=0;q.flip=0}q.sc=s.sc}q.last=q.s;if(s)q.s=s;else q.gone=1}
    const live=!!s&&!s.dbl;q.gone=!s;const keep=t>=END-.05&&q.s&&q.s.t1>END-.2&&!q.s.dbl;if(live||keep)act.push(v);q.ta=live||keep?1:0;
    q.a+=(q.ta-q.a)*(1-Math.exp(-dt*(q.ta?7:4)));q.flip=Math.max(0,q.flip-dt*2.4);if(q.s){const sg=v==='dr'?0:q.s.f&1?-1:1;q.sg+=(sg-q.sg)*(1-Math.exp(-dt*8))}}
  // 大きさ: 長い板ほど大きく、同じ長さなら低い声ほど外。重なるときは輪郭が隠れないところまで外へ押す
  const LOW=['cb','pl','vc','dr','hp','va','be','vn','fl','hq','pr','mb'];act.sort((a,b)=>st[a].s.sc-st[b].s.sc||LOW.indexOf(b)-LOW.indexOf(a));
  few+=((clamp((5-act.length)/4,0,1))-few)*(1-Math.exp(-dt*2.5));KA=mix(.043,.072,Math.max(few,ovl));
  let e=0;const tr={};for(const v of act){const q=st[v],s=q.s.f&1,lo=v==='dr'?0:(s?-5:-1)*KA,hi=v==='dr'?.02:(s?1:5)*KA;let r=BASE[q.s.sc];if(e)r=Math.max(r,(e+.012)/(1+lo*.55));tr[v]=r;e=r*(1+hi*.55)}
  const mxe=Math.max(...act.map(v=>tr[v]*(1+(v==='dr'?.02:(st[v].s.f&1?1:5)*KA))),.80);for(const v of act){const q=st[v],g=tr[v]/mxe;q.r+=(g-q.r)*(1-Math.exp(-dt*(q.r?5:60)))}
  return act}
function geom(v,t){ // 板 v の輪郭を画面座標にする関数を返す
  const q=st[v],s=q.s,y=clamp((beatOf(t)-s.st)/s.sc,-1.2,16),f=q.flip>.5&&q.from?q.from.f:s.f,rev=f&2?-1:1;let fx=q.flip?Math.abs(Math.cos(Math.PI*(1-q.flip))):1;
  const w=ovl,k=TAU/16,xn=rev<0?16-y:y,c=(((xn+8)%16+16)%16-8);let m=rev;if(w>0&&rev<0){m=Math.cos(Math.PI*(1-w))||.01}const B=.62,r=mix(q.r,B,w)*R0,sg=v==='dr'?w:mix(q.sg,1,w);
  // x は型紙の上の拍。針の位置(上)が xn になるよう回し、重ねる表示では回転をほどく
  return{y,xn,s,q,r,pt:(x,add=0,p)=>{const a=(x-xn+c*w)*k,rr=r*(1+(p*sg)*KA+(add||0));let X=Math.sin(a)*rr*(w>0&&rev<0?m:rev)*fx,Y=-Math.cos(a)*rr;return[CX+X,CY+Y]}}}
function outline(g,v,add=0){const o=OUT[0],P=new Path2D;for(let i=0;i<GRID.length;i++){let p=o[i],ad=add;if(v==='dr'){const n=TS.reduce((m,s)=>Math.min(m,Math.abs(GRID[i]-s),Math.abs(GRID[i]-s-16)),9);ad+=n<.14?-.055*(1-ovl):0;}const[a,b]=g.pt(GRID[i],ad,p);i?P.lineTo(a,b):P.moveTo(a,b)}P.closePath();return P}
function wedge(g,v,n,add){const j=g.s.f&2?10-n.k:n.k,a=TS[j],b=a+TD[j],P=new Path2D;P.moveTo(CX,CY);for(let i=0;i<=14;i++){const x=mix(a+.05,b-.05,i/14);let p=OUT[0][0];p=prof(SHAPE[0],x);const[X,Y]=g.pt(x,add,p);P.lineTo(X,Y)}P.closePath();return P}
const dblOf=(v,t)=>{const r=[];for(const s of S)if(s.dbl&&t>=s.t0-.1&&t<s.t1&&(s.dbl===v))r.push(s);return r};
let order=[];
function draw(t,dt){
  const act=step(dt,t);cx.setTransform(D,0,0,D,0,0);cx.clearRect(0,0,W,H);
  const vs=Object.keys(V).filter(v=>st[v].a>.01&&st[v].s);vs.sort((a,b)=>st[b].r-st[a].r);order=vs;const beads=[];
  for(const v of vs){const q=st[v],g=geom(v,t),on=heard(V[v][2]),al=q.a*(on?1:.22),P=outline(g,v),c=SH[v],s=q.s;
    cx.save();
    if(ovl<.02){ // 紙の影
      cx.globalAlpha=.20*al;cx.fillStyle='#0c1420';cx.save();cx.translate(R0*.008,R0*.018);cx.fill(P);cx.translate(R0*.006,R0*.014);cx.globalAlpha=.10*al;cx.fill(P);cx.restore()}
    const ds=dblOf(v,t);if(ds.length&&ovl<.5)ds.forEach((d,i)=>{const O=outline(g,v,.022*(i+1));cx.globalCompositeOperation='destination-over';cx.globalCompositeOperation='source-over'});
    if(ds.length){for(let i=ds.length;i>0;i--){cx.globalAlpha=al*(1-ovl);cx.lineWidth=R0*.020*i+1;cx.strokeStyle=SH[ds[i-1].v].c;cx.lineJoin='round';cx.stroke(P)}}
    cx.globalAlpha=al*mix(1,.045,ovl);cx.fillStyle=(s.f&2)?c.back:c.c;cx.fill(P);
    if(ovl<.98){cx.globalAlpha=al*(1-ovl)*.9;cx.fillStyle=pat;cx.fill(P)}
    // 音の切れ目
    cx.globalAlpha=al*mix(.55,.0,ovl);cx.strokeStyle=c.ln;cx.lineWidth=1;cx.beginPath();if(v!=='dr')for(let j=0;j<11;j++){const p=TP[j],[a,b]=g.pt(TS[j]+.0,0,(p+TP[(j+10)%11])/2);cx.moveTo(mix(CX,a,.2),mix(CY,b,.2));cx.lineTo(a,b)}cx.stroke();
    // いま鳴っている音: その区画の紙が少し持ち上がる
    for(const n of s.N)if(t>=n.t&&t<n.e+.12){const age=t-n.t,k=Math.exp(-age*2.6)*.75+.25,z=clamp((n.e+.12-t)/.12,0,1);const add=(calm?.006:.03*Math.exp(-age*5)+.008);const Q=wedge(g,v,n,add);cx.globalAlpha=al*k*z*mix(1,.5,ovl);cx.fillStyle=c.hi;cx.fill(Q)}
    if(ovl>.02){cx.globalAlpha=al*ovl;cx.lineWidth=2.5;cx.strokeStyle=c.c;cx.stroke(P)}
    cx.restore();
    if(t>=s.t0-.05&&q.ta){const p=prof(SHAPE[0],g.xn),n=s.N.find(n=>t>=n.t&&t<n.e);const[a,b]=g.pt(g.xn,.0,p);beads.push([a,b,v,n?t-n.t:9,al])}}
  // 針と、輪郭をたどる玉
  const ink=getComputedStyle(document.body).color,hub=Math.max(25,R0*.105);cx.globalAlpha=(1-ovl)*.85;cx.strokeStyle=ink;cx.lineWidth=1.6;cx.beginPath();cx.moveTo(CX,CY-hub);cx.lineTo(CX,Math.max(4,CY-R0*1.035));cx.stroke();
  cx.fillStyle=ink;cx.beginPath();cx.moveTo(CX-7,Math.max(1,CY-R0*1.05));cx.lineTo(CX+7,Math.max(1,CY-R0*1.05));cx.lineTo(CX,Math.max(13,CY-R0*1.05+12));cx.fill();
  for(const[a,b,v,age,al]of beads){const r=(R0*.013+2.2)*(1+(calm?.15:.75)*Math.exp(-age*7));cx.globalAlpha=al;cx.fillStyle=ink;cx.beginPath();cx.arc(a,b,r+1.6,0,TAU);cx.fill();cx.fillStyle=SH[v].hi;cx.beginPath();cx.arc(a,b,r,0,TAU);cx.fill()}
  // 中心のボタン
  if(cv.matches(':focus-visible')){cx.globalAlpha=1;cx.strokeStyle=ink;cx.lineWidth=3;cx.beginPath();cx.arc(CX,CY,hub+6,0,TAU);cx.stroke()}
  cx.globalAlpha=1;cx.fillStyle=ink;cx.beginPath();cx.arc(CX,CY,hub,0,TAU);cx.fill();cx.fillStyle=ground;const z=hub*.36;cx.beginPath();if(A.want){cx.rect(CX-z*.85,CY-z,z*.6,z*2);cx.rect(CX+z*.25,CY-z,z*.6,z*2)}else{cx.moveTo(CX-z*.7,CY-z*1.05);cx.lineTo(CX+z*1.1,CY);cx.lineTo(CX-z*.7,CY+z*1.05)}cx.fill()}
/* ---------------------------------------------------------------- 全体図: 段は板の速さ。上ほど速い */
let mapI=null,rows=[];const MH=()=>mp.clientHeight;
function mapBase(){const w=mp.clientWidth,h=MH();mp.width=w*D;mp.height=h*D;const c=document.createElement('canvas');c.width=mp.width;c.height=mp.height;const x=c.getContext('2d');x.scale(D,D);rows=[];
  for(const sc of[.25,.5,1,2,4,8]){const L=[];for(const s of S.filter(s=>s.sc===sc&&!s.dbl&&s.v!=='dr').sort((a,b)=>a.st-b.st)){let k=L.findIndex(e=>e<=s.st+1e-6);if(k<0)k=L.push(0)-1;L[k]=s.st+16*sc;s.row=[sc,k]}rows.push([sc,L.length])}
  const wt=s=>s===.25?.62:s===.5?.8:s>=4?1.25:1,tot=rows.reduce((a,[s,n])=>a+n*wt(s),0);let y=3;for(const[sc,n]of rows){const rh=(h-10)/tot*wt(sc);for(const s of S)if(s.row&&s.row[0]===sc){const y0=y+(s.row[1]+1)*rh-1,x0=s.t0/END*w,x1=s.t1/END*w,hh=rh*.92;x.fillStyle=V[s.v][1];x.beginPath();x.moveTo(x0,y0);
      for(const n of s.N){const j=s.f&2?10-n.k:n.k,p=(s.f&1?5-TP[j]-0:TP[j]+1)/6,X0=mix(x0,x1,(beatOf(n.t)-s.st)/(16*s.sc));const b=SHAPE[s.f][n.k];const a0=secOf(s.st+b[0]*s.sc)/END*w,a1=secOf(s.st+b[1]*s.sc-1e-3)/END*w,Y=y0-hh*(.30+.70*p);x.lineTo(a0,Y);x.lineTo(a1,Y)}
      x.lineTo(x1,y0);x.closePath();x.fill()}y+=n*rh}
  mapI=c;const l=$('#lab');l.innerHTML='';SEC.forEach(([b,n],i)=>{const e=document.createElement('button');e.textContent=n;e.style.left=secOf(b)/END*100+'%';e.style.width=((i<5?secOf(SEC[i+1][0]):END)-secOf(b))/END*100+'%';e.style.overflow='hidden';e.setAttribute('aria-label',n+'へ移動');e.onclick=()=>seek(secOf(b));l.append(e)})}
function drawMap(t){const w=mp.width,h=mp.height,X=clamp(t/END,0,1)*w;mx.clearRect(0,0,w,h);mx.globalAlpha=.42;mx.drawImage(mapI,0,0);mx.save();mx.beginPath();mx.rect(0,0,X,h);mx.clip();mx.globalAlpha=1;mx.drawImage(mapI,0,0);mx.restore();mx.globalAlpha=1;mx.fillStyle=getComputedStyle(document.body).color;mx.fillRect(X-D,0,2*D,h);mp.setAttribute('aria-valuenow',Math.round(t));mp.setAttribute('aria-valuemax',Math.round(END));mp.setAttribute('aria-valuetext',Math.floor(t/60)+'分'+Math.floor(t%60)+'秒')}
/* ---------------------------------------------------------------- 声部の一覧 */
const rowsV={};for(const s of LIST){const e=document.createElement('div');e.className='v idle';e.innerHTML=`<button class="a" aria-pressed="false" aria-label="${NAME[s]}だけを聴く"><canvas width="68" height="68"></canvas><span class="n">${NAME[s]}</span><span class="s"></span></button><button class="m" aria-pressed="false" aria-label="${NAME[s]}を消す"><svg viewBox="0 0 24 24"><path d="M4 9v6h4l5 4V5L8 9z"/><path class="on" d="M16.5 8.5a5 5 0 0 1 0 7M19 6a9 9 0 0 1 0 12"/><path class="off" d="M16.5 9.5l5 5m0-5l-5 5"/></svg></button>`;
  const[a,m]=e.querySelectorAll('button');a.onclick=()=>solo(s);m.onclick=()=>{A.solo.clear();A.mute.has(s)?A.mute.delete(s):A.mute.add(s);voice()};$('#vo').append(e);rowsV[s]={e,a,m,c:e.querySelector('canvas').getContext('2d'),t:e.querySelector('.s'),k:''}}
function solo(s){A.solo.has(s)?A.solo.delete(s):A.solo.add(s);A.mute.clear();voice()}
function voice(){for(const s of LIST){const r=rowsV[s];r.e.classList.toggle('mute',!heard(s));r.e.classList.toggle('quiet',!heard(s));r.e.classList.toggle('solo',A.solo.has(s));r.a.setAttribute('aria-pressed',A.solo.has(s));r.m.setAttribute('aria-pressed',!heard(s))}gains()}
const FW=['もとの形','上下を返す','うしろから','返してうしろから'],SW={.25:'4倍の速さ',.5:'2倍の速さ',1:'',2:'半分の速さ',4:'4分の1の速さ',8:'8分の1の速さ'};
function voices(t){for(const s of LIST){const r=rowsV[s],c=Object.keys(V).filter(v=>V[v][2]===s).map(v=>cur(v,t)).filter(Boolean).sort((a,b)=>a.sc-b.sc),k=c.map(x=>x.f+':'+x.sc).join();if(k===r.k&&r.init)continue;r.k=k;r.init=1;r.e.classList.toggle('idle',!c.length);const x=c[0];r.t.textContent=x?(s==='dr'?'拍だけ':FW[x.f])+(SW[x.sc]?'・'+SW[x.sc]:''):'';
    const g=r.c,f=x?x.f:0;g.clearRect(0,0,68,68);g.fillStyle=COL[s];g.beginPath();GRID.forEach((q,i)=>{const p=s==='dr'?0:OUT[f][i]*(f&1?-1:1),R=(f&1?31:22)*(1+p*.075),a=q*TAU/16;g.lineTo(34+Math.sin(a)*R,34-Math.cos(a)*R)});g.fill()}}
/* ---------------------------------------------------------------- 場面 */
let ground=SEC[0][3],secI=-1;const rgb=c=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16));
function scene(t){let i=0;while(i<5&&t>=secOf(SEC[i+1][0])-.01)i++;if(i!==secI){secI=i;$('#sec b').textContent=SEC[i][1];$('#sec p').textContent=SEC[i][2]}
  const b=secOf(SEC[i][0]),k=i?ease((t-b+.6)/2.2):1,a=rgb(SEC[Math.max(0,i-1)][3]),c=rgb(SEC[i][3]),g='rgb('+a.map((x,j)=>Math.round(mix(x,c[j],k)))+')';if(g!==ground){ground=g;document.documentElement.style.setProperty('--g',g)}}
let last=0;function frame(n){const dt=Math.min(.1,(n-last)/1000);last=n;ovT=$('#ov').getAttribute('aria-pressed')==='true'?1:0;ovl+=(ovT-ovl)*(calm?1:1-Math.exp(-dt*6));if(Math.abs(ovT-ovl)<.002)ovl=ovT;const t=clamp(now(),0,END);A.shown=t;scene(t);draw(t,dt);drawMap(t);voices(t);requestAnimationFrame(frame)}
/* ---------------------------------------------------------------- 触る */
const at=e=>{const b=cv.getBoundingClientRect();return[e.clientX-b.left-CX,e.clientY-b.top-CY]};let dr=null;
cv.onpointerdown=e=>{const[x,y]=at(e),r=Math.hypot(x,y);cv.setPointerCapture(e.pointerId);const hub=Math.max(27,R0*.115);let v=null;if(r>hub)for(let i=order.length-1;i>=0;i--)if(r<=st[order[i]].r*R0*1.12){v=order[i];break}
  dr={hub:r<=hub,v,a:Math.atan2(y,x),x:e.clientX,y:e.clientY,mv:false,was:A.want,p:now(),beat:beatOf(now())};start0().catch(()=>{})};
cv.onpointermove=e=>{if(!dr||dr.hub)return;if(!dr.mv){if(Math.hypot(e.clientX-dr.x,e.clientY-dr.y)<6)return;dr.mv=true;if(A.want)pause();A.want=false;cv.classList.add('drag');A.ctx&&A.ctx.resume()}const[x,y]=at(e),a=Math.atan2(y,x);let d=a-dr.a;if(d>Math.PI)d-=TAU;if(d<-Math.PI)d+=TAU;dr.a=a;const sc=dr.v?st[dr.v].s.sc:1;dr.beat=clamp(dr.beat-d/TAU*16*sc,0,400);A.pos=secOf(dr.beat);grain(A.pos)};
cv.onpointerup=cv.onpointercancel=e=>{if(!dr)return;const d=dr;dr=null;cv.classList.remove('drag');if(d.mv){if(d.was)play(A.pos)}else if(d.hub||(!A.want&&A.pos===0))A.want?pause():play();else if(d.v&&e.type==='pointerup')solo(V[d.v][2])};
const mseek=e=>{const b=mp.getBoundingClientRect();return clamp((e.clientX-b.left)/b.width,0,1)*END};let md=false,mw=false;mp.onpointerdown=e=>{md=true;mw=A.want;mp.setPointerCapture(e.pointerId);pause();A.pos=mseek(e);start0().catch(()=>{})};mp.onpointermove=e=>{if(md){A.pos=mseek(e);grain(A.pos)}};mp.onpointerup=mp.onpointercancel=()=>{if(md){md=false;if(mw)play(A.pos)}};
addEventListener('keydown',e=>{if($('#dlg').open||e.ctrlKey||e.metaKey||e.altKey)return;const k=e.key,b=e.target.tagName==='BUTTON';if(k===' '&&!b||k==='k'){e.preventDefault();A.want?pause():play()}else if(k==='ArrowRight'||k==='ArrowLeft'){e.preventDefault();seek(now()+(k==='ArrowRight'?5:-5))}else if(k==='m')$('#mu').click();else if(k==='o')$('#ov').click();else if(/^[0-9]$/.test(k))solo(LIST[(+k+9)%10])});
$('#ov').onclick=e=>{const b=$('#ov'),v=b.getAttribute('aria-pressed')!=='true';b.setAttribute('aria-pressed',v);b.textContent=v?'板を戻す':'一枚に重ねる'};
$('#mu').onclick=()=>{A.all=!A.all;$('#mu').setAttribute('aria-pressed',A.all);gains()};
$('#ab').onclick=()=>{$('#chk').innerHTML=check();$('#dlg').showModal();$('#dlg').scrollTop=0};$('#cl').onclick=()=>$('#dlg').close();
function check(){ // 演奏された音の高さ(半音)だけから、もう一度この場で型紙に戻せるかを確かめる
  const PC=k=>{const f=[5,0,7,2,9,4,11],s=new Set([0,2,4,5,7,9,11]);for(let i=0;i<k;i++){s.delete(f[i]);s.add((f[i]+1)%12)}for(let i=0;i<-k;i++){const b=[11,4,9,2,7,0,5][i];s.delete(b);s.add((b+11)%12)}return[...s].sort((a,b)=>a-b)};
  let ok=0,bad=0,rh=0;for(const s of S){if(s.N.length!==11){bad+=s.N.length;continue}if(s.v==='dr'){rh+=11;continue}const pc=PC(s.sig),deg=s.N.map(n=>{const i=pc.indexOf(n.m%12);return i<0?NaN:Math.floor(n.m/12)*7+i});const seq=s.f&2?[...deg].reverse():deg;for(let j=0;j<11;j++)(seq[j]-seq[0])*(s.f&1?-1:1)===TP[j]?ok++:bad++}
  const E=S.filter(s=>Math.abs(s.st+16*s.sc-352)<1e-6),sp=[...new Set(E.map(s=>s.sc))].length,fm=[0,1,2,3].map(f=>S.filter(s=>s.f===f&&s.v!=='dr').length);
  return`<p>いまこの画面で、演奏される全部の音の高さを型紙と照らし合わせました。</p><dl><dt>${ok}</dt><dd>高さのある音のうち、型紙に戻せた数</dd><dt>${bad}</dt><dd>戻せなかった数</dd><dt>${rh}</dt><dd>太鼓の音。型紙のリズムだけを打つ</dd><dt>${S.length}</dt><dd>板の枚数(${FW.map((n,i)=>n+' '+fm[i]).join('、')}、太鼓 ${rh/11})</dd><dt>${sp}とおり</dt><dd>「塔」の終わりに同時に回り終える板の速さ</dd></dl><p>板に許したのは、上下を返す、うしろから読む、延び縮みさせる、音階の上で高さを変える、の四つだけです。飾りの音も、伴奏のための音も足していません。和音は板どうしの重なりだけで生まれます。</p><p>楽器の録音は使っていません。弓と弦の摩擦、笛の息、槌と弦の衝突、膜や棒や鐘の揺れを方程式で解き、23×17×10.5メートルの部屋に並べて鳴らしています。</p><p>板をつかんで回すと時間が動きます。大きな板ほど少しの角度で大きく進みます。板に軽く触れると、その楽器だけになります。</p>`}
addEventListener('resize',size);size();voice();requestAnimationFrame(frame);
window.__t={A,graph,sched,load,gains,need,probe,CH,S,V,st,now,play,pause,seek,LIST,secOf,ready:true};
