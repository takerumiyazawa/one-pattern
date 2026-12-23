"""perf.json を声部ごとに演奏して乾いた音(モノラル, 48kHz)を build/stems/*.npy に書く。 使い方: render.py [声部...]"""
import sys,json,time
from synth import *
OUT=HERE+'/../build/stems/'; os.makedirs(OUT,exist_ok=True); CAL=HERE+'/../build/cal.json'
P=json.load(open(HERE+'/perf.json')); N=P['N']; DUR=P['end']+4.0
CR=FS/HOP
STR=dict(vn=dict(a=.52,be=.115,t60=.9,vib=(5.7,17),lo=0,noise=.13,gl=.012),va=dict(a=.58,be=.115,t60=1.0,vib=(5.3,15),lo=0,noise=.13,gl=.014),
         vc=dict(a=.64,be=.115,t60=1.2,vib=(5.0,13),lo=0,noise=.12,gl=.018),cb=dict(a=.74,be=.12,t60=1.5,vib=(4.5,6),lo=0,noise=.10,gl=.024))
def lpfor(v,m,vel): return np.clip(STR[v]['a']+.10-.22*vel,.2,.9)
def fkfor(m,vel): return .24+.20*vel+.30*np.clip((52-m)/24,0,1)*(1.15-vel)   # 低い弦ほど、弱奏ほど、圧を足さないと二重滑りになる
def ctrl(v,m,vel): 
    be=STR[v]['be']*(1.15-.32*vel); vb=.05+.34*vel; return vb,be,vb/(be*.52)*fkfor(m,vel),lpfor(v,m,vel)
def level(x): return float(np.sqrt(np.mean(lfilter([1,-1.86,.862],[1,-1.905,.907],lfilter([1.5,-1.2],[1,-.72],x))**2)))
def calib():
    if os.path.exists(CAL): return json.load(open(CAL))
    C={}; n=int(1.6*FS); one=np.ones(n//HOP+2)
    for v,(lo,hi) in dict(vn=(55,92),va=(48,79),vc=(36,72),cb=(28,55)).items():
        C[v]={}
        for vel in(.2,.45,.75):
            ms=list(range(lo,hi+1,2)); r=[]
            for m in ms:
                f=float(hz(m)); c=0
                for _ in range(3):
                    vb,be,F,a=ctrl(v,m,vel); x=bowed(one*f*2**(-c/1200),one*vb,one*F,one*be,one*a,one*STR[v]['t60'],.0,5,n); c+=float(pitch(x[n//3:],f))
                r.append(round(c,2))
            C[v][str(vel)]=[ms,r]
    # 胴の共鳴で音ごとに大きさが偏る(狼音)。奏者が弓で均す分として 75% だけ補正する
        ms=list(range(lo,hi+1)); g=[]
        for m in ms:
            vb,be,F,a=ctrl(v,m,.45); x=bowed(one*float(hz(m)),one*vb,one*F,one*be,one*a,one*STR[v]['t60'],.0,5,n); g.append(20*np.log10(level(wood(x,v)[n//3:])/level(x[n//3:])))
        C[v]['lev']=[ms,[round(float(-.75*(q-np.median(g))),2) for q in g]]
    C['fl']={}
    for vel in(.2,.45,.75):
        ms=list(range(60,97,2)); r=[]
        for m in ms:
            f=float(hz(m)); c=0
            for _ in range(4): x=flute(one*f*2**(-c/1200),one*flb(vel),one*.0,one*fjr(m),one*fla(m,vel),5,n); c+=float(pitch(x[n//3:],f))
            r.append(round(c,2))
        C['fl'][str(vel)]=[ms,r]
    json.dump(C,open(CAL,'w')); return C
flb=lambda vel:.86+.34*vel
fjr=lambda m:np.interp(m,[60,74,96],[.47,.44,.43])
fla=lambda m,vel:np.clip(np.interp(m,[60,96],[.80,.62])-.14*vel,.15,.85)
def corr(C,v,m,vel):
    k=[.2,.45,.75]; return np.interp(vel,k,[np.interp(m,*C[v][str(x)]) for x in k])
def sm(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def noise1f(n,rate,rng): # ゆっくりした揺らぎ
    k=max(4,int(n/CR*rate)+4); return np.interp(np.arange(n),np.linspace(0,n,k),rng.normal(0,1,k))
def phrases(ns): # 一枚の板 = 一つの楽句。続けて弾く
    r={}
    for x in ns: r.setdefault(x['i'],[]).append(x)
    return sorted(r.values(),key=lambda a:a[0]['t'])
def strings(v,ns,C,rng):
    n=int(DUR*FS); K=n//HOP+3; t=np.arange(K)/CR; q=STR[v]; midi=np.full(K,float(ns[0]['m'])); vel=np.full(K,.3); sp=np.zeros(K); fb=np.ones(K); dep=np.zeros(K); lift=np.zeros(K)
    ph=phrases(ns); dr=1
    for pi,p in enumerate(ph):
        nxt=ph[pi+1][0]['t'] if pi+1<len(ph) else 1e9; end=min(p[-1]['e'],nxt); joined=nxt-end<.12
        # 弓の割り当て: 短い音はスラーでまとめ、長い音は一弓、長すぎる音は弓を返す
        B=[]; cur=[]
        quick=p[0]['b']>=128 and p[0]['b']<222
        for x in p:
            L=x['e']-x['t']; lim=(1.9 if not quick else .62); mx=6.2-3.6*x['vel']
            if v in('cb',): mx+=1.0
            if cur and (sum(y['e']-y['t'] for y in cur)+L>lim): B.append((cur[0]['t'],cur[-1]['e'],cur)); cur=[]
            if L>mx:
                k=int(np.ceil(L/mx))
                for u in range(k): B.append((x['t']+L*u/k,x['t']+L*(u+1)/k,[x] if u==0 else []))
            else: cur.append(x)
        if cur: B.append((cur[0]['t'],cur[-1]['e'],cur))
        for j,x in enumerate(p):
            a=int(x['t']*CR); b=int((nxt if j==len(p)-1 else p[j+1]['t'])*CR) if (j<len(p)-1 or joined) else int(min(nxt,x['e']+1.5)*CR); b=min(b,K)
            jump=abs(x['m']-midi[max(0,a-1)]) if (j or (pi and a>0)) else 0; L=x['e']-x['t']
            g=q['gl']*(1+(jump>=5 and L>.9 and not quick)*2.2); prev=midi[a-1] if a>0 and (j) else x['m']; u=np.arange(b-a)/CR
            midi[a:b]=prev+(x['m']-prev)*sm(u/g); w=.05; vel[a:b]=(vel[a-1] if a and j else x['vel'])+(x['vel']-(vel[a-1] if a and j else x['vel']))*sm(u/w)
            swell=1+((.20 if L>1.5 else .12)*np.sin(np.pi*np.clip(u/max(L,.01),0,1)**.85) if L>.8 else 0); vel[a:b]*=swell
            d0=q['vib'][1]*(.55+.75*x['vel'])*(np.clip((L-.32)/.7,0,1)); dep[a:b]=d0*sm((u-.10)/.45)*(1-.35*sm((u-L+.35)/.35))
        for j,(a,b,x) in enumerate(B):
            ia,ib=int(a*CR),min(K,int(b*CR)); u=np.arange(ib-ia)/CR; L=b-a; first=j==0; last=j==len(B)-1; V=x[0]['vel'] if x else .4
            at=((.17-.13*V if x and x[0]['b']<128 or x and x[0]['b']>=224 else .06) if first else .040) if not quick else .028; rl=.045 if not last else (.10+.12*(1-V) if not joined else .05); e=sm(u/at+.02)*sm((L-u)/rl)
            if quick: e*=.80+.45*np.exp(-u/.07); fb[ia:ib]*=1+.7*np.exp(-u/.045)
            else: fb[ia:ib]*=1+(.30+.35*V)*np.exp(-u/.06)
            sp[ia:ib]=dr*e; dr=-dr
            if last and not joined: sp[ib:ib+10]=0; fb[ib:min(K,int((nxt-.01)*CR))]=0 # 弓を離し、弦を鳴らしておく
    wob=noise1f(K,3.,rng); midi_v=midi+(dep/100)*np.sin(2*np.pi*np.cumsum(q['vib'][0]*(1+.05*noise1f(K,1.2,rng)))/CR)*(1+.18*noise1f(K,2,rng))+.012*noise1f(K,2.5,rng)
    vel=np.clip(vel*(1+.035*wob),.05,1.1); cc=np.zeros(K); k=[.2,.45,.75]; tab=np.array([np.interp(midi,*C[v][str(x)]) for x in k])
    vv=np.clip(vel,.2,.75); lo=vv<.45; w=np.where(lo,(vv-.2)/.25,(vv-.45)/.3); cc=np.where(lo,tab[0]*(1-w)+tab[1]*w,tab[1]*(1-w)+tab[2]*w)
    vb,be,F,a=ctrl(v,midi,vel); f=hz(midi_v)*2**(-cc/1200)
    x=bowed(f,vb*sp,F*fb*(1+.05*noise1f(K,6,rng)),be,a,np.full(K,q['t60']),q['noise'],int(rng.integers(1e6)),n)
    x=wood(x,v); g=10**(np.interp(midi,*C[v]['lev'])/20); return x*np.interp(np.arange(n)/HOP,np.arange(K),(.72+.5*vel)*g)   # 強奏ほど胴が開く
def tone(x,fc): # 時間変化する低域通過(二つの濾波器の混合)。強く吹くほど明るい
    lo,hi=float(fc.min()),float(fc.max())+1; w=np.clip((fc-lo)/(hi-lo),0,1); f=lambda c:lfilter(*butter(2,c/24000),x); return f(lo)*(1-w)+f(hi)*w
def flutes(ns,C,rng):
    n=int(DUR*FS); K=n//HOP+3; midi=np.full(K,float(ns[0]['m'])); vel=np.full(K,.3); br=np.zeros(K); nz=np.full(K,.05); dep=np.zeros(K); ph=phrases(ns); g=np.zeros(K); sw=np.ones(K)
    for pi,p in enumerate(ph):
        nxt=ph[pi+1][0]['t'] if pi+1<len(ph) else 1e9
        quick=128<=p[0]['b']<222
        for j,x in enumerate(p):
            last=j==len(p)-1; L=x['e']-x['t']; e=x['e']-(.18 if last and nxt-x['e']<.1 else 0); a=int(x['t']*CR); b=min(K,int((e+.6)*CR if last else p[j+1]['t']*CR)); b=min(b,int(nxt*CR)) ; u=np.arange(b-a)/CR
            slur=j>0 and L<.6 and p[j-1]['e']-p[j-1]['t']<1.4
            prev=midi[a-1] if j else x['m']; midi[a:b]=prev+(x['m']-prev)*sm(u/.014); v0=vel[a-1] if j else x['vel']; vel[a:b]=v0+(x['vel']-v0)*sm(u/.05)
            env=sm(u/(.03 if quick else .085-.05*x['vel'])+(.0 if not j else .45)) if not slur else np.ones(b-a)*(1-.12*np.exp(-u/.02)); 
            if last: env=env*sm((e-x['t']+.13-u)/.24)
            if L>.6: sw[a:b]=.86+.26*np.sin(np.pi*np.clip(u/L,0,1)**.8)
            br[a:b]=env; g[a:b]=env; nz[a:b]+=(0 if slur else .55*np.exp(-u/.022))
            dep[a:b]=np.clip((L-.35)/.6,0,1)*sm((u-.12)/.4)
    vib=np.sin(2*np.pi*np.cumsum(5.1*(1+.06*noise1f(K,1.3,rng)))/CR)*dep*(1+.2*noise1f(K,2,rng)); vel=np.clip(vel*(1+.03*noise1f(K,3,rng)),.05,1.)
    k=[.2,.45,.75]; tab=np.array([np.interp(midi,*C['fl'][str(x)]) for x in k]); vv=np.clip(vel,.2,.75); lo=vv<.45; w=np.where(lo,(vv-.2)/.25,(vv-.45)/.3); cc=np.where(lo,tab[0]*(1-w)+tab[1]*w,tab[1]*(1-w)+tab[2]*w)
    f=hz(midi+vib*.06+.012*noise1f(K,3,rng))*2**(-cc/1200)
    x=flute(f,flb(vel)*br*(1+.045*vib),nz*(1.2-.5*vel),fjr(midi),fla(midi,vel),int(rng.integers(1e6)),n)
    x=x-lfilter([.02],[1,-.98],x)*.6; e2=x*x; x=x+.20*(e2-lfilter([.004],[1,-.996],e2)); T=np.arange(n)/HOP; amp=(.10+.9*vel**1.15)*sw*(1+.13*vib)*np.clip(g*1.05,0,1)**.5
    # 息そのものの音(管の共鳴を通らない分)
    w=sosfilt(butter(2,[900/24000,7000/24000],'band',output='sos'),rng.normal(0,1,n)); y=tone(x,np.interp(T,np.arange(K),2300+3800*vel))*np.interp(T,np.arange(K),amp); y+=w*np.interp(T,np.arange(K),br*(.005+.009*vel)+(nz-.05)*.045*vel); return y
EV={}
def even(st,m,vel): # 響板の共鳴で音ごとに出る大きさの凸凹を 75% ならす(調整された楽器に近づける)
    k=(st,m)
    if k not in EV:
        z=(harp if st=='hp' else piano)(m,.5,.7,np.random.default_rng(5))[0]; EV[k]=20*np.log10(level(wood(z,st)[:FS//2])/level(z[:FS//2]))
    return 10**(-.75*(EV[k]-REF[st])/20)
REF=dict(hp=0.,pf=0.)
def struck(st,ns,rng):
    if st in REF:
        for m in sorted({x['m'] for x in ns}): even(st,m,.5)
        REF[st]=float(np.mean([v for k,v in EV.items() if k[0]==st])); print(st,'音ごとの偏り(dB) 補正前の標準偏差 %.1f'%np.std([v for k,v in EV.items() if k[0]==st]))
    n=int(DUR*FS); y=np.zeros(n+FS); tc=[]
    for x in ns:
        L=x['e']-x['t']; pre=0
        if st=='pf': z,c=piano(x['m'],x['vel'],max(.09,L*.97+.03),rng); tc.append((x['m'],x['vel'],c))
        elif st=='hp': z,pre=harp(x['m'],x['vel'],L+min(.7,.5*L+.12),rng)
        elif st=='mb': z,c=marimba(x['m'],x['vel'],L,rng); tc.append((x['m'],x['vel'],c))
        elif st=='be': z,c=bell(x['m'],x['vel'],L,rng)
        else: z=drum(x['vel'],rng,86 if x['j'] in(0,10,1,4) else 98,edge=0 if x['j'] in(0,10,4) else .8)
        if st in REF: z=z*even(st,x['m'],x['vel'])
        a=int(x['t']*FS)-pre; b=min(len(y),a+len(z)); y[a:b]+=z[:b-a]
    y=y[:n]
    if st in('pf','hp'):
        # 開放弦の共振: 止められていない弦が他の音に反応する
        T=int(2.2*FS); tt=np.arange(T)/FS; h=np.zeros(T); r=np.random.default_rng(3)
        for m in range(38,87):
            if (m%12) in(2,4,5,7,9,11,0): 
                for k in range(1,5): h+=np.sin(2*np.pi*float(hz(m))*k*tt+r.uniform(0,6.28))*np.exp(-tt*(3.2+k*1.2+m/40))/k
        h*=sm(tt/.03)/np.sqrt((h**2).sum()); y=y+fftconvolve(y,h)[:n]*(.055 if st=='hp' else .035)
        y=wood(y,st)
    if st=='pf': print(' 槌の接触時間(ms):',[(m,v,round(c*1e3,2)) for m,v,c in sorted(tc)[::40]])
    if st=='mb': print(' 撥の接触時間(ms):',[(m,v,round(c*1e3,2)) for m,v,c in sorted(tc)[::30]])
    return y
SEED=dict(vn=1,va=2,vc=3,cb=4,fl=5,hp=6,pf=7,mb=8,be=9,dr=10)
def main():
    C=calib()
    for st in sys.argv[1:] or SEED:
        t=time.time(); ns=sorted([x for x in N if x['stem']==st],key=lambda x:x['t']); rng=np.random.default_rng(SEED[st]*101)
        y=strings(st,ns,C,rng) if st in STR else flutes(ns,C,rng) if st=='fl' else struck(st,ns,rng)
        y=sosfilt(butter(2,28 if st in('cb','dr','pf') else 45,'high',fs=FS,output='sos'),y); np.save(OUT+st+'.npy',y.astype(np.float32)); print(st,'%.1fs'%(time.time()-t),'peak %.3f'%np.abs(y).max(),'crest %.1f'%(np.abs(y).max()/y.std()),flush=True)
if __name__=='__main__': main()
