"""声部を部屋に置いて混ぜ、測る。BAL は声部の音量(dB)。 出力 build/mix.wav, build/levels.json"""
import numpy as np,json,sys,wave
from scipy.signal import oaconvolve as fftconvolve,lfilter,resample_poly
from synth import FS,HERE
B=HERE+'/../build/'
BAL=json.load(open(HERE+'/balance.json')); STEMS=list(BAL['db'])
def ir(n): a=np.fromfile(B+f'ir/{n}.f32',np.float32); return a.reshape(2,-1)
def kw(x):
    x=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x); return lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],x)
def blocks(x,win=.4,hop=.1):
    p=[kw(c)**2 for c in np.atleast_2d(x)]; w,h=int(win*FS),int(hop*FS); s=sum(np.r_[0,np.cumsum(q)] for q in p); i=np.arange(0,len(s)-w-1,h); return -.691+10*np.log10((s[i+w]-s[i])/w+1e-12)
def lufs(x):
    l=blocks(x); g=l[l>-70]; m=lambda v:10*np.log10(np.mean(10**(v/10))); return m(g[g>m(g)-10]) if len(g) else -99
def lra(x):
    l=blocks(x,3,.5); g=l[l>-70]; m=10*np.log10(np.mean(10**(g/10))); g=g[g>m-20]; return np.percentile(g,95)-np.percentile(g,10)
def wav(p,x):
    w=wave.open(p,'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(FS); w.writeframes((np.clip(x.T,-1,1)*32767).astype('<i2').tobytes()); w.close()
def load(): return {s:np.load(B+f'stems/{s}.npy') for s in STEMS}
def render(X):
    n=max(len(x) for x in X.values()); D=np.zeros((2,n+FS*3)); send=np.zeros(n); per={}
    for s,x in X.items():
        g=10**(BAL['db'][s]/20); e=ir(s); y=np.stack([fftconvolve(x*g,c) for c in e]); per[s]=y; D[:,:y.shape[1]]+=y; send[:len(x)]+=x*g*BAL['send'][s]
    l=ir('late'); w=np.stack([fftconvolve(send,c) for c in l])*BAL['wet']; k=min(D.shape[1],w.shape[1]); D[:,:k]+=w[:,:k]; return D,per,w
if __name__=='__main__':
    X=load(); D,per,w=render(X); P=json.load(open(HERE+'/perf.json')); bt=dict(map(tuple,P['beats']))
    L=lufs(D); H=FS; pk=np.array([np.abs(D[:,i:i+H]).max() for i in range(0,D.shape[1],H)]); up=max(np.abs(resample_poly(D[:,max(0,i*H-200):(i+1)*H+200],4,1,axis=1)).max() for i in np.argsort(pk)[-12:]); g=min(10**((BAL['lufs']-L)/20),10**(-1.2/20)/up); print('LUFS %.1f → %.1f  真のピーク %.1f dBTP  LRA %.1f'%(L,L+20*np.log10(g),20*np.log10(up*g),lra(D)),'全体利得 %.4f'%g)
    json.dump(dict(master=g),open(B+'levels.json','w')); D*=g
    wav(B+'mix.wav',D); print('長さ',D.shape[1]/FS,'DC',D.mean(1))
    if 'quick' in sys.argv: sys.exit()
    for a,b,nm in((0,64,'一'),(64,128,'二'),(128,176,'三a'),(176,224,'三b'),(224,288,'四'),(288,336,'五a'),(336,352,'五b'),(352,400,'六')):
        i,j=int(bt[a]*FS),int(bt[b]*FS); seg=D[:,i:j]; print(nm,'%.1f LUFS'%lufs(seg),'相関 %.2f'%np.corrcoef(seg)[0,1],' '.join(f'{s}{lufs(per[s][:,i:j]*g):.0f}' for s in STEMS if np.abs(per[s][:,i:j]).max()*g>1e-3),'残響 %.0f'%lufs(w[:,i:j]*g))

