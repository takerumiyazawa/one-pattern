"""ブラウザの再生経路から取り出した音の測定と、Python の混合との照合"""
import glob; from mix import *
from scipy.signal import correlate
W={int(f.split('_')[-1][:-4]):np.fromfile(f,np.float32).reshape(2,-1) for f in glob.glob(B+'web/mix_*.f32')}; D=np.concatenate([W[k] for k in sorted(W)],1); H=FS
w=wave.open(B+'mix.wav'); M=(np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).T/32768).astype(np.float32)
pk=np.array([np.abs(D[:,i:i+H]).max() for i in range(0,D.shape[1],H)]); up=max(np.abs(resample_poly(D[:,max(0,i*H-200):(i+1)*H+200],4,1,axis=1)).max() for i in np.argsort(pk)[-12:])
print('長さ %.1f'%(D.shape[1]/FS),'LUFS %.2f'%lufs(D),'真のピーク %.2f dBTP'%(20*np.log10(up)),'LRA %.1f'%lra(D),'DC',D.mean(1),'左右相関 %.2f'%np.corrcoef(D)[0,1],'最大短期 %.1f'%blocks(D,3,.5).max(),'最小短期 %.1f'%blocks(D,3,.5).min())
for t in(10,70,140,200,230,300,340):
    a=D[0,t*FS:t*FS+4*FS]; b=M[0,t*FS:t*FS+4*FS]; c=correlate(a[2400:-2400],b,'valid'); k=int(np.abs(c).argmax())-2400; bb=b[2400+k:2400+k+len(a)-4800]; aa=a[2400:-2400]; g=(aa@bb)/(bb@bb); r=aa-g*bb; print(t,'秒: ずれ',-k,'標本  利得 %.3f'%g,'残差 %.1f dB'%(10*np.log10((r@r)/(aa@aa))))
# 継ぎ目などの不連続: 二階差分が周囲の実効値から飛び抜けた点を数える
x=D[0].astype(float); d=np.diff(x,2); n=len(d)//480; q=np.abs(d[:n*480]).reshape(n,480); m=np.sqrt((q**2).mean(1)); l=np.array([np.median(m[max(0,i-10):i+11]) for i in range(n)]); z=q.max(1)/(l+1e-5); i=np.argsort(z)[::-1][:8]; print('不連続の候補(秒, 倍率)',[(round(k*.01,2),round(float(z[k]),1)) for k in i])
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
f,ax=plt.subplots(2,1,figsize=(18,8)); ax[0].specgram(D.mean(0)+1e-9,NFFT=4096,Fs=FS,noverlap=1024,cmap='magma',vmin=-150,vmax=-45); ax[0].set_ylim(0,8000); s=blocks(D,3,.5); ax[1].plot(np.arange(len(s))*.5,s); ax[1].grid(); ax[1].set_ylim(-45,-8); plt.tight_layout(); plt.savefig(HERE+'/../shots/spectrogram.png',dpi=70)
