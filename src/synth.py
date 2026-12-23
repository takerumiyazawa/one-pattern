"""物理模型(phys.cpp)を楽器として仕立てる。胴・響板・共鳴管も様式の集まりとして合成する。録音素材は使わない。"""
import ctypes as C,numpy as np,os
from scipy.signal import oaconvolve as fftconvolve,lfilter,butter,sosfilt
HERE=os.path.dirname(os.path.abspath(__file__)); L=C.CDLL(HERE+'/../build/libphys.so'); FS=48000; HOP=32
D=np.ctypeslib.ndpointer(np.float64,flags='C'); d=C.c_double; I=C.c_int
L.bowed.argtypes=[I,I,d]+[D]*6+[d,C.c_uint64,D]; L.flute.argtypes=[I,I,d]+[D]*5+[d,d,d,C.c_uint64,D]
L.strike.argtypes=[I,D,D,D,d,d,d,d,d,d,d,I,D,D,D]; L.ring.argtypes=[I,D,D,D,D,d,I,I,d,I,D]
c_=lambda a:np.ascontiguousarray(a,dtype=np.float64)
hz=lambda m:440*2**((np.asarray(m,float)-69)/12)
def bowed(f,vb,fb,be,lp,t60,noise,seed,n):
    o=np.zeros(n); L.bowed(n,HOP,FS,*[c_(x) for x in(f,vb,fb,be,lp,t60)],noise,seed,o); return o
def flute(f,br,na,jr,lp,seed,n,er=.85,jrf=-.3,off=.15):
    o=np.zeros(n); L.flute(n,HOP,FS,*[c_(x) for x in(f,br,na,jr,lp)],er,jrf,off,seed,o); return o
# ---------------------------------------------------------------- 胴(響板)の応答
def body(modes,seed,n=None,dens=None,lo=300,hi=9000,q=(18,45),tilt=0,hill=None,direct=.0,T=.35):
    """modes: 低い固有振動 [(Hz,Q,重み)]。それより上は統計的に並ぶ様式で埋める(実物も高域は個体差の統計になる)"""
    r=np.random.default_rng(seed); n=int(T*FS); t=np.arange(n)/FS; h=np.zeros(n); M=list(modes)
    f=lo
    while f<hi:
        f+=dens*(.35+1.3*r.random())*(1+f/6000); g=(f/1000)**tilt
        if hill: g*=.35+hill[2]*np.exp(-.5*(np.log(f/hill[0])/hill[1])**2)
        M.append((f,r.uniform(*q),g*r.choice([-1,1])*(.4+.8*r.random())))
    for f,Q,g in M:
        a=np.pi*f/Q; h+=g*np.exp(-a*t)*np.sin(2*np.pi*f*t)*(2*np.pi*f/FS/Q)
    h[0]+=direct; H=np.abs(np.fft.rfft(h,1<<16)); fr=np.fft.rfftfreq(1<<16,1/FS); k=(fr>200)&(fr<4000)
    return h/np.sqrt(np.mean(H[k]**2))
BODY=dict(
 vn=body([(275,14,1.1),(395,22,.5),(460,28,1.2),(545,30,1.3),(700,25,.7)],11,dens=95,lo=780,hi=11000,q=(18,40),tilt=-.35,hill=(2600,.42,1.0),direct=.03),
 va=body([(225,13,1.1),(330,20,.5),(375,26,1.2),(445,28,1.2),(590,25,.7)],12,dens=80,lo=640,hi=9000,q=(18,40),tilt=-.5,hill=(1900,.42,.8),direct=.02),
 vc=body([(102,9,.8),(139,10,.6),(178,14,1.0),(207,14,.9),(290,24,.8)],13,dens=52,lo=330,hi=7500,q=(16,36),tilt=-.65,hill=(1300,.5,.7),direct=.015),
 cb=body([(62,11,1.0),(98,16,1.1),(116,20,1.1),(150,22,.9),(205,22,.7)],14,dens=40,lo=230,hi=5000,q=(14,30),tilt=-.8,hill=(800,.5,.6),direct=.01),
 hp=body([(110,14,.8),(165,20,1.0),(220,24,1.0),(300,25,.9)],15,dens=60,lo=350,hi=9000,q=(14,30),tilt=-.25,direct=.30),
 pf=body([(75,14,.8),(110,18,1.0),(150,20,1.0),(205,22,1.0)],16,dens=38,lo=240,hi=11000,q=(12,30),tilt=-.1,direct=.45,T=.35),
)
def wood(x,k): return fftconvolve(x,BODY[k])[:len(x)]
# ---------------------------------------------------------------- 弾く・叩く
def modal(w,s,ac,asn,n,rel=1<<30,sd=0,out=None,start=0):
    out=np.zeros(n) if out is None else out; L.ring(len(w),c_(w),c_(s),c_(ac),c_(asn),FS,n,int(min(rel,2**30)),sd,start,out); return out
HF=192000
def strike(w,s,ph,minv,mh,K,p,v0,hys,maxt=.02):
    m=len(w);q=np.zeros(m);qd=np.zeros(m);F=np.zeros(int(maxt*HF)+1)
    k=L.strike(m,c_(w),c_(s),c_(ph),minv,mh,K,p,v0,hys,HF,len(F)-1,q,qd,F); return q,qd,F[:k],k/HF
def stiff(tau,vref,p): # 速さ vref で当たったとき接触時間がおよそ tau になる槌の硬さ
    return (np.pi/tau)**2/(vref*tau/np.pi)**(p-1)
def dec4(x): # 192k→48k
    h=np.sinc((np.arange(-64,65))/4*.9)*np.hanning(129); return np.convolve(x,h/h.sum())[64::4]
def piano(m,vel,dur,rng):
    f0=float(hz(m)); B=2.2e-4*2**((m-60)/9.) if m>50 else 1.1e-4*2**((50-m)/14.)+0*m; B=min(B,.02)
    N=int(min(90,17000/f0)); k=np.arange(1,N+1); st=np.sqrt(1+B*k*k)/np.sqrt(1+B); f=f0*k*st; N=int((f<19000).sum()); k,f=k[:N],f[:N]
    w=2*np.pi*f; T1=np.clip(14*2**(-(m-40)/13.),.5,16); s=6.91/T1*(1+.0*k)+.12*(f/1000)**1.6+.25*(f/1000)
    b=.122 if m<72 else .122-.05*(m-72)/30; ph=np.sin(k*np.pi*b)
    x=(m-21)/87.; ratio=.13+1.6*x**1.8 # 槌/弦の質量比
    v0=.35+5.2*vel**1.6; p=2.3+1.1*x; mh=1.; minv=2*ratio; K=stiff(1.05e-3*2**(-(m-60)/21.),2.6,p)
    q,qd,F,tc=strike(w,s,ph,minv,mh,K,p,v0,.00004,.02)
    n=int((dur+1.2)*FS); g=k*(-1.)**k*1. # 駒の力 ∝ 弦の傾き
    y=np.zeros(n); rel=int(dur*FS); sd=6.91/(.16+.25*max(0,(60-m)/40))
    A=q*g; Bq=(qd+s*q)/w*g
    for det,amp,sl in((0,.62,1.35),(rng.normal(0,.35),.30,.8),(rng.normal(0,.5),.14,.28)): # 三本の弦と二段減衰
        r=2**(det/1200); modal(w*r,s*sl,A*amp,Bq*amp,n,rel,sd,y)
    y*=1/ratio**.5*2**((m-60)/40.)
    knock=dec4(F); knock=knock/ (np.abs(knock).max()+1e-9)*np.abs(y).max()*(.10+.10*vel); y[:len(knock)]+=knock[:n]
    # 鍵盤が底を打つ音と止音器
    e=int(.03*FS); y[:e]+=rng.normal(0,1,e)*np.exp(-np.arange(e)/(.004*FS))*np.abs(y).max()*.012
    return y*400,tc
def harp(m,vel,dur,rng):
    f0=float(hz(m)); N=int(min(70,15000/f0)); k=np.arange(1,N+1); B=4e-5*2**((m-60)/14.); f=f0*k*np.sqrt(1+B*k*k)/np.sqrt(1+B); w=2*np.pi*f
    b=.36+.03*rng.normal(); soft=(.085-.066*vel)*(1+.3*max(0,(m-60)/24)); a=np.sin(k*np.pi*b)/k*np.exp(-(k*soft*2.2)**2)
    T1=np.clip(8*2**(-(m-45)/22.),.7,9); s=6.91/T1+.35*(f/1000)**1.4+.5*(f/1000)
    n=int((dur+1.5)*FS); y=np.zeros(n); rel=int(dur*FS); sd=6.91/.55; ph=rng.normal(0,.25,N)
    for amp,det,sl in((.75,0,1.25),(.35,rng.normal(0,.6),.55)): modal(w*2**(det/1200),s*sl,a*amp*np.sin(ph),a*amp*np.cos(ph),n,rel,sd,y)
    y*=.12+1.3*vel**1.4
    e=int(.018*FS); nz=rng.normal(0,1,e)*np.hanning(e); nz=lfilter([1,-.9],[1,-.55],nz) # 指が弦を離れる擦れ
    pre=int(.007*FS); z=np.zeros(n+pre); z[pre:]=y; z[:e]+=nz*np.abs(y).max()*(.05+.03*vel); at=int(.0012*FS); z[pre:pre+at]*=np.linspace(.2,1,at)
    return z[pre-0:] if False else z,pre
def marimba(m,vel,dur,rng):
    f0=float(hz(m)); r=np.array([1,3.98,9.55,16.3,2.05,5.6]); f=f0*r*(1+np.r_[0,rng.normal(0,.004,5)]); g=np.array([1,.75,.5,.3,.10,.10]); T=np.array([np.clip(1.5*2**(-(m-57)/15.),.16,2.2)]*6)*np.array([1,.16,.06,.03,.25,.08])
    ok=f<19000; f,g,T=f[ok],g[ok],T[ok]; w=2*np.pi*f; s=6.91/T; xh=.42+.05*rng.normal(); ph=g*np.array([1,-.55,.45,.4,.5,.5])[ok]
    v0=.5+3.6*vel**1.4; q,qd,F,tc=strike(w,s,ph,.55,1.0,stiff(.62e-3*2**(-(m-60)/20.),2.,2.6),2.6,v0,2e-5,.02)
    n=int((T[0]*1.3+.1)*FS); A=q*w*ph/w[0]; Bq=qd*ph/w[0]; y=modal(w,s,A,Bq,n)
    # 共鳴管: 基音だけに合う管が遅れて鳴りだす
    R=22.; wr=2*np.pi*f0/FS; al=np.sin(wr)/(2*R); y=y*.8+.8*lfilter([al,0,-al],[1+al,-2*np.cos(wr),1-al],y)
    kn=dec4(F); kn=kn/np.abs(kn).max()*np.abs(y).max()*(.12+.12*vel); y[:len(kn)]+=kn[:n]
    return y*400*2**((m-69)/18.),tc
def bell(m,vel,dur,rng):
    f0=float(hz(m)); r=np.array([.5,1,2.0,2.99,4.18,5.42,6.8,8.2,9.9]); a=np.array([.10,1,.50,.55,.22,.20,.12,.08,.05]); T=np.array([9,8.5,6,3.8,2.4,1.7,1.1,.8,.5])*2**(-(m-69)/20.)
    f=f0*r; w=2*np.pi*f; s=6.91/T; q,qd,F,tc=strike(w,s,np.sqrt(a),.4,1.0,stiff(.55e-3,1.5,2.2),2.2,.4+2.4*vel,2e-5,.02)
    n=int(min(9,dur+5)*FS); y=np.zeros(n); g=np.sqrt(a)/w[1]
    for det,am in((-.16,.5),(.16,.5)): # わずかな歪みで様式が対に割れ、うなる
        dw=2*np.pi*det*np.linspace(.4,2.2,len(w)); modal(w+dw,s,q*w*g*am,qd*g*am,n,int((dur+1.5)*FS),2.,y)
    return y*2000,tc
def drum(vel,rng,f0=86.,edge=0.):
    # 円膜の様式 J_mn の零点。強く打つほど張力が上がり、音がわずかに下がりながら減衰する
    z=np.array([2.405,3.832,5.136,5.520,6.380,7.016,7.588,8.417,8.654,8.771,9.761,10.174,11.065,11.62,12.3,13.0,13.6,14.4]); r=z/2.405*np.r_[.90,1.0,1.02,np.ones(15)]
    n=int(1.5*FS); t=np.arange(n)/FS; y=np.zeros(n); hit=.35+.3*edge+.04*rng.normal()
    from scipy.special import jv
    order=[0,1,2,0,3,1,4,2,0,5,3,1,4,2,0,5,3,1]
    for i,(q,o) in enumerate(zip(r,order)):
        T=[.55,.62,.5][i] if i<3 else .42/(1+.22*i); a=jv(o,z[i]*hit)*np.exp(-(i*(.17-.11*vel)))
        ph=2*np.pi*f0*q*(t+ .035*vel*.05*(1-np.exp(-t/.05))/1.); y+=a*np.exp(-6.91*t/T)*np.sin(ph)
    e=int(.05*FS); sl=rng.normal(0,1,e)*np.exp(-np.arange(e)/(.006*FS)); sl=lfilter(*butter(2,[350/24000,4200/24000],'band'),sl); y[:e]+=sl*(.25+.6*vel)
    y[:24]*=np.linspace(0,1,24); return y*(.15+vel**1.5)
# ---------------------------------------------------------------- 測定
def pitch(x,f,fs=FS):
    """想定音高 f の近くで、位相差分から実際の周波数を求める(複数の倍音の重みつき平均)。返り値はセント誤差"""
    n=len(x)//2; w=np.hanning(n); h=min(n,int(fs*.02)); t=np.arange(n)/fs; best=[]
    def comp(fr,o): return np.sum(x[o:o+n]*w*np.exp(-2j*np.pi*fr*t))
    # 粗探索は自己相関
    N2=1<<int(np.ceil(np.log2(2*len(x)))); X=np.fft.rfft(x*np.hanning(len(x)),N2); ac=np.fft.irfft(np.abs(X)**2); lo,hi=int(fs/f/1.12),int(fs/f*1.12)+2; k=lo+int(np.argmax(ac[lo:hi]))
    if k<1 or k+1>=len(ac): return 9999.
    a,b,c=ac[k-1],ac[k],ac[k+1]; k=k+.5*(a-c)/(a-2*b+c+1e-30); fr=fs/k
    return 1200*np.log2(fr/f) if fr>0 else 9999.

def pitch_peak(x,f,fs=FS):
    """基音の山の位置(放物線補間)。倍音が整数比でない打楽器・鍵盤用"""
    n=1<<17; X=np.abs(np.fft.rfft(x*np.hanning(len(x)),n)); lo,hi=int(f*.95*n/fs),int(f*1.05*n/fs)+2; k=lo+int(X[lo:hi].argmax()); a,b,c=np.log(X[k-1:k+2]+1e-30); return 1200*np.log2((k+.5*(a-c)/(a-2*b+c))*fs/n/f)
