const {ROOM,earlyIR,lateIR}=require('./room.js'),fs=require('fs');const o=__dirname+'/../build/ir/';fs.mkdirSync(o,{recursive:true});
const w=(n,[l,r])=>fs.writeFileSync(o+n+'.f32',Buffer.concat([Buffer.from(l.buffer),Buffer.from(r.buffer)]));
for(const k in ROOM.pos)w(k,earlyIR(k,48000));w('late',lateIR(48000));
