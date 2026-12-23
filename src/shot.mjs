// 使い方: node shot.mjs 名前 幅 高さ 秒,秒,... [式]
import {open} from '../../tools/browser.mjs';
const [,,n,w,h,ts,ex]=process.argv,o='../../05-music/';
const b=await open(o+'index.html',{w:+w,h:+h,mobile:+w<600});
try{await b.until('window.__t&&__t.ready',30000);await b.sleep(700);if(ex)await b.js(ex);
for(const t of ts.split(',')){await b.js(`__t.A.pos=${t}`);await b.sleep(1700);await b.shot(`${o}shots/${n}_${t}.png`)}}finally{console.log(b.logs.join('\n'),await b.js('[document.documentElement.scrollWidth,document.documentElement.scrollHeight,innerWidth].join()').catch(()=>''));await b.close()}
