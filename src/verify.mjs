// 作品そのものの再生経路(復号→配置→部屋→混合)を OfflineAudioContext で走らせ、PCM を取り出す。 node verify.mjs 開始 終わり [声部]
import {open} from '../../tools/browser.mjs';import {writeFileSync,mkdirSync} from 'node:fs';
const [,,a,z,stem]=process.argv,o='../../05-music/';mkdirSync(o+'build/web',{recursive:true});
const b=await open(o+'index.html',{w:400,h:400});
try{await b.until('window.__t&&__t.ready',40000);
const r=await b.js(`(async()=>{const T=__t,A=T.A,a=${a},z=${z},pre=a>3?3:0,sr=48000,c=new OfflineAudioContext(2,Math.round((z-a+pre)*sr),sr);A.ctx=c;const g=T.graph(c);A.g=g.g;A.vol={gain:{setTargetAtTime(){}}};g.out.connect(c.destination);A.off=await T.probe(c);${stem?`A.solo.add('${stem}');`:''}T.gains(0);A.org=-(a-pre);
 const L=T.need(a-pre,z);await Promise.all(L.map(T.load));L.forEach(T.sched);const x=await c.startRendering();window.__pcm=[0,1].map(i=>x.getChannelData(i).subarray(pre*sr));let pk=0;for(const q of __pcm)for(const v of q)pk=Math.max(pk,Math.abs(v));return{off:A.off*sr,len:__pcm[0].length,pk,n:L.length}})()`);
console.log(JSON.stringify(r));const S=480000;const f=[[],[]];for(let i=0;i<r.len;i+=S)for(const k of[0,1]){const s=await b.js(`(()=>{const q=__pcm[${k}].slice(${i},${i+S}),u=new Uint8Array(q.buffer);let s='';for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return btoa(s)})()`);f[k].push(Buffer.from(s,'base64'))}
writeFileSync(o+`build/web/${stem||'mix'}_${a}.f32`,Buffer.concat([...f[0],...f[1]]));
}finally{if(b.logs.length)console.log(b.logs.join('\n'));await b.close()}
