// 部屋の響き。直方体の部屋の鏡像音源で初期反射を、帯域ごとに減衰の違う雑音で後期残響を作る。
// ブラウザの作品と、Python 側の測定(node 経由)の両方で同じ関数を使う。
const ROOM={size:[23,17,10.5],mic:[11.5,4.6,1.9],pos:{ // x:右, y:奥 (マイクから, m), z:高さ
  vn:[-2.3,3.0,1.35],va:[-0.75,3.9,1.2],vc:[1.5,3.3,.8],cb:[3.3,4.8,1.0],fl:[0.35,5.0,1.5],hp:[-3.9,4.6,1.1],pf:[2.7,6.0,1.1],mb:[4.6,6.4,1.0],be:[-2.6,7.0,1.3],dr:[0.9,7.6,.9]}};
function rng32(a){return()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296*2-1}}
function earlyIR(name,sr){
  const N=Math.round(sr*.11),L=new Float32Array(N),R=new Float32Array(N),[W,D,H]=ROOM.size,m=ROOM.mic,p=ROOM.pos[name];
  const s=[m[0]+p[0],m[1]+p[1],p[2]],ref=Math.hypot(p[0],p[1],p[2]-m[2]);
  for(let i=-2;i<=2;i++)for(let j=-2;j<=2;j++)for(let k=-1;k<=1;k++){
    const x=i%2?(i+1)*W-s[0]:i*W+s[0],y=j%2?(j+1)*D-s[1]:j*D+s[1],z=k%2?(k+1)*H-s[2]:k*H+s[2],n=Math.abs(i)+Math.abs(j)+Math.abs(k);if(n>3)continue;
    for(const[ch,sg]of[[L,-1],[R,1]]){ // 22cm 離し、外へ 50 度ずつ開いた単一指向性二本
      const dx=x-m[0]-sg*.11,dy=y-m[1],dz=z-m[2],d=Math.hypot(dx,dy,dz),a=50*Math.PI/180;
      const dir=.5+.5*((dx*sg*Math.sin(a)+dy*Math.cos(a))/d),g=(n?.55:1)*dir*Math.pow(.80,n)*ref/d,t=(d-ref+.6)/343*sr,q=Math.floor(t),f=t-q;
      const lp=Math.min(.75,.0+.22*n+.004*d);if(q>=N-24)continue; // 壁と空気が高域を吸う分は短い一次低域通過で
      let e=g*(1-lp);for(let u=0;u<22;u++){ch[q+u]+=e*(1-f);ch[q+u+1]+=e*f;e*=lp;if(e*e<1e-12)break}}}
  return[L,R]}
function lateIR(sr){
  const N=Math.round(sr*2.9),out=[];
  for(let c=0;c<2;c++){const r=rng32(9173+c*77),o=new Float32Array(N);let a=0,b=0,h=0;const k1=1-Math.exp(-2*Math.PI*380/sr),k2=1-Math.exp(-2*Math.PI*2600/sr),k3=1-Math.exp(-2*Math.PI*8500/sr);
    for(let i=0;i<N;i++){const t=i/sr,w=r();h+=k3*(w-h);b+=k2*(h-b);a+=k1*(b-a);
      const on=t<.022?0:t<.075?Math.pow((t-.022)/.053,1.3):1; // 初期反射の後ろから立ち上がる
      o[i]=on*(1.55*a*Math.exp(-6.91*t/2.35)+1.0*(b-a)*Math.exp(-6.91*t/2.0)+.62*(h-b)*Math.exp(-6.91*t/1.05))*(t>2.6?(2.9-t)/.3:1)}
    let e=0;for(const x of o)e+=x*x;e=1/Math.sqrt(e);for(let i=0;i<N;i++)o[i]*=e;out.push(o)}
  return out}
if(typeof module!=='undefined')module.exports={ROOM,earlyIR,lateIR};
