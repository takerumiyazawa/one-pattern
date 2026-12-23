"""楽器ごとの性質: 強弱で倍音の量が変わるか、減衰、接触時間、音程"""
from synth import *
r=np.random.default_rng(1)
def cen(x): X=np.abs(np.fft.rfft(x*np.hanning(len(x))));f=np.fft.rfftfreq(len(x),1/FS);return (X**2*f).sum()/(X**2).sum()
def t60(x):
    h=FS//50;e=20*np.log10(np.sqrt((x[:len(x)//h*h]**2).reshape(-1,h).mean(1))+1e-12);i=int(e.argmax());j=[k for k in range(i,len(e)) if e[k]<e[i]-20];k=j[0] if j else len(e)-1;return round((k-i)/50*60/max(1,e[i]-e[k]),2)
for nm,fn,ms,bd in(('ピアノ',piano,(33,45,57,69,81,93),'pf'),('ハープ',harp,(38,50,62,74,86),'hp'),('マリンバ',marimba,(57,69,81,93),None),('鐘',bell,(64,76),None)):
    for m in ms:
        row=[]
        for v in(.2,.5,.9):
            x,c=fn(m,v,4.,np.random.default_rng(2)); y=wood(x,bd) if bd else x; f=float(hz(m)); seg=y[int(.05*FS):int(1.0*FS)]
            row.append(f"{20*np.log10(np.abs(y).max()+1e-9):.0f}dB 重心{cen(y[:FS//3]):.0f} T60 {t60(y)} {float(pitch_peak(seg,f)):+.1f}c"+(f" 接触{c*1e3:.1f}ms" if fn!=harp else ''))
        print(nm,m,' | '.join(row))
