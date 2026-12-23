"""各声部が鳴っている間の大きさ(K特性)をそろえ、役割ごとの差をつけて balance.json の db を決める"""
import json,sys; from mix import *
T=dict(vn=0,va=-1.5,vc=0,cb=-2.5,fl=-1,hp=-2,pf=-2,mb=-4.5,be=-6,dr=-7)  # 相対の目標(dB)
for s,x in load().items():
    y=np.stack([fftconvolve(x,c) for c in ir(s)]); l=blocks(y); P=json.load(open(HERE+'/perf.json')); v=np.median([n['vel'] for n in P['N'] if n['stem']==s])
    a=l[l>l.max()-30]; ref=10*np.log10(np.mean(10**(a/10))); BAL['db'][s]=round(float(-22+T[s]-ref+14*np.log10(v/.45)),1); print(s,'%.1f'%ref,BAL['db'][s])
BAL['wet']=.17; json.dump(BAL,open(HERE+'/balance.json','w'),indent=1)
