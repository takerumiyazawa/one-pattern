// 実時間の再生で、絵に使う時刻と AudioContext の時計を比べる。操作の確認も行う
import {open} from '../../tools/browser.mjs';
const o='../../05-music/',w=+(process.argv[2]||1280),h=+(process.argv[3]||800),R0=0;
const b=await open(o+'index.html',{w,h,mobile:w<600});const J=s=>b.js(s),ok=(n,v,x='')=>console.log(v?'可':'否',n,x);
try{await b.until('window.__t&&__t.ready',40000);await b.sleep(500);
const c=JSON.parse(await J(`JSON.stringify((()=>{const r=document.querySelector('#cv').getBoundingClientRect();const R=Math.min(r.width*.485,r.height*.475);return[r.left+r.width/2,r.top+r.height/2+R*.02,R]})())`));
await b.mouse('mousePressed',c[0],c[1]);await b.mouse('mouseReleased',c[0],c[1]);await b.until('__t.A.play',30000);ok('中央を押して再生',true);
const s=JSON.parse(await J(`new Promise(r=>{const a=[],A=__t.A;let last=0;const f=()=>{const c=A.ctx;a.push([performance.now()/1000,c.currentTime-A.org,A.shown]);a[a.length-1][0]-a[0][0]<9?requestAnimationFrame(f):r(JSON.stringify({a,ol:c.outputLatency,bl:c.baseLatency,sr:c.sampleRate,on:A.src.size}))};f()})`));
const all=s.a;s.a=all.filter(q=>q[0]-all[0][0]>1);const d=s.a.map(q=>q[2]-q[1]),fr=s.a.slice(1).map((q,i)=>q[0]-s.a[i][0]),sl=(s.a.at(-1)[2]-s.a[0][2])/(s.a.at(-1)[0]-s.a[0][0]);d.sort((a,b)=>a-b);
console.log('絵の時刻−音の時計(ms) 中央',(d[d.length>>1]*1e3).toFixed(1),'範囲',(d[0]*1e3).toFixed(1),(d.at(-1)*1e3).toFixed(1),'進みの比',sl.toFixed(5),'音の時計の進み',((s.a.at(-1)[1]-s.a[0][1])/(s.a.at(-1)[0]-s.a[0][0])).toFixed(5),'5%/95%',(d[d.length*.05|0]*1e3).toFixed(1),(d[d.length*.95|0]*1e3).toFixed(1),'枚',s.a.length,'平均間隔ms',(fr.reduce((a,b)=>a+b)/fr.length*1e3).toFixed(0),'latency',s.ol,s.bl,s.sr,'鳴っている片',s.on);
// 板をつかんで回す
let p0=await J('__t.now()');await b.mouse('mousePressed',c[0]+c[2]*.38,c[1]);for(let i=1;i<=8;i++){const a=-i*.12;await b.mouse('mouseMoved',c[0]+c[2]*.38*Math.cos(a),c[1]+c[2]*.38*Math.sin(a));await b.sleep(60)}const pm=await J('__t.now()');await b.mouse('mouseReleased',c[0]+c[2]*.3,c[1]-c[2]*.3);ok('板を回すと時間が進む',pm>p0+1.5,`${p0.toFixed(2)}→${pm.toFixed(2)}`);await b.until('__t.A.play',30000);ok('放すと続きから鳴る',true);
await b.key(' ','Space',' ');await b.sleep(200);ok('スペースで停止',!(await J('__t.A.play')));p0=await J('__t.now()');await b.key('ArrowRight');await b.sleep(200);ok('→で5秒',Math.abs(await J('__t.now()')-p0-5)<.05);
await J(`document.querySelectorAll('.v .a')[2].click()`);ok('独奏',await J('__t.A.solo.has("vc")'));await J(`document.querySelectorAll('.v .a')[2].click();document.querySelectorAll('.v .m')[0].click()`);ok('消す',await J('__t.A.mute.has("vn")&&!__t.A.solo.size'));await J(`document.querySelectorAll('.v .m')[0].click()`);
await J(`document.querySelector('#ab').click()`);await b.sleep(400);console.log(await J(`document.querySelector('#chk dl').innerText.replace(/\\n+/g,' ')`));await b.shot(o+`shots/check_${w}.png`);await J(`document.querySelector('#cl').click()`);
await J(`__t.A.pos=285;document.querySelector('#ov').click()`);await b.sleep(4000);await b.shot(o+`shots/overlay_${w}.png`);await J(`document.querySelector('#ov').click()`);
await J(`__t.A.pos=${process.argv[4]||288}`);await b.sleep(3500);await b.shot(o+`shots/play_${w}.png`);
const small=await J(`JSON.stringify([...document.querySelectorAll('button')].filter(e=>e.offsetParent&&(e.getBoundingClientRect().height<44||e.getBoundingClientRect().width<44)).map(e=>e.textContent||e.ariaLabel))`);ok('44px未満のボタンなし',small==='[]',small);ok('横にはみ出さない',await J('document.documentElement.scrollWidth<=innerWidth'));
// 終わりまで行って止まるか
await J('__t.play(342)');await b.until('!__t.A.play&&!__t.A.want',30000);ok('終わりで止まる',true,await J('__t.A.pos'));await b.sleep(800);await b.shot(o+`shots/end_${w}.png`)
}finally{console.log(b.logs.join('\n'));await b.close()}
