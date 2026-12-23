"""譜面 → 演奏。テンポの揺れ、強弱、フレージング、奏者ごとの時差を決め、秒単位の音符表 perf.json を作る。"""
import numpy as np,json,sys
from score import *
G=32 # 1拍あたりの刻み
KEY=[(0,54),(8,60),(24,63),(44,66),(60,62),(64,64),(70,71),(96,74),(120,72),(127.9,58),(128,100),(134,106),(160,108),(192,114),(206,116),(212,98),(223.9,66),(224,58),(240,62),(272,63),(286,58),(288,60),(304,64),(320,67),(336,71),(344,72),(348,66),(350,56),(352,46),(352.01,52),(358,57),(376,58),(383.99,53),(384,70),(391,64),(397,48),(400,34)]
PAUSE={352:1.5}      # 塔が鳴りやむ間
def tempo():
    b=np.arange(0,404*G+1)/G; q=np.interp(b,[k[0] for k in KEY],[k[1] for k in KEY]); q*=1+.030*np.sin(np.pi*((b%16)/16))**1.0-.018 # 四小節ごとの弧
    for a in range(16,400,16): q*=1-.07*np.exp(-.5*((b-a+.4)/.55)**2)*(0.35 if 128<=a<=216 else 1)   # 句の継ぎ目の小さな息
    t=np.r_[0,np.cumsum(60/q[:-1]/G)]
    for k,v in PAUSE.items(): # 休止の直前に点を足し、間(ま)が前の拍へにじまないようにする
        i=int(np.searchsorted(b,k)); b=np.insert(b,i,k-1e-4); t=np.insert(t,i,t[i]-1e-4*60/q[i-1]); q=np.insert(q,i,q[i-1]); t[i+1:]+=v
    return b,t+1.0,q
BT,TT,QT=tempo(); sec=lambda x:float(np.interp(x,BT,TT))
def off(x): # 休止の直前で終わる音は、休止を含まない時刻で終わる
    return sec(x-1e-3)+1e-3*60/float(np.interp(x-1e-3,BT,QT)) if x in PAUSE else sec(x)
LEV=[(0,.47),(16,.44),(48,.53),(58,.57),(64,.44),(80,.46),(104,.53),(120,.45),(127.9,.46),(128,.62),(144,.57),(176,.64),(192,.76),(204,.82),(210,.62),(222,.40),(224,.36),(264,.38),(287,.32),(288,.40),(304,.48),(320,.58),(336,.72),(346,.84),(352,.90),(352.01,.43),(368,.46),(376,.47),(383.9,.42),(384,.66),(392,.62),(400,.50)]
lev=lambda b:float(np.interp(b,*zip(*LEV)))
LEAD={(v,s) for v,s in [('vc',0),('va',16),('vn',32),('vn',48),('va',50),('fl',64),('vn',80),('fl',96),('fl',112),('be',112),('pr',128),('mb',129),('vc',144),('vn',160),('va',162),('fl',176),('vn',178),('vn',194),('fl',194),('fl',232),('va',248),('vn',264),('fl',272),('vc',288),('vn',304),('vn',320),('vn',336),('fl',336),('vc',352),('vn',368),('hp',384)]}
STEM=dict(hq='hp',pl='pf',pr='pf')
JIT=dict(vn=.010,va=.011,vc=.012,cb=.014,fl=.009,hp=.007,pf=.005,mb=.005,be=.008,dr=.005)
DRUM=[(160,1),(176,1),(192,.5),(200,.5),(336,1),(344,.5)]
def drums(): return [dict(v='dr',st=s,sc=c,f=0,b=22,sig=0) for s,c in DRUM]
def perform():
    S=json.load(open(HERE+'/score.json')); S=[s for s in S if s['v']!='dr']+drums(); S.sort(key=lambda s:(s['st'],-s['sc'],s['v'])); out=[]; rng=np.random.default_rng(1685)
    drift={}
    for i,s in enumerate(S):
        v=s['v']; st=STEM.get(v,v); lead=(v,s['st']) in LEAD; N=expand(s,i); lo=min(n['m'] for n in N); hi=max(n['m'] for n in N)
        s['lead']=lead; s['stem']=st; s['form']='PIRJ'[s['f']]; s['base']=name(s['b'],s['sig'])
        for n in N:
            L=lev(n['t']); con=(n['m']-lo)/(hi-lo)-.45; x=(n['t']-s['st'])/(16*s['sc']); arch=np.sin(np.pi*min(1,(x+.12)/1.05))
            met=1 if n['t']%4==0 else .6 if n['t']%2==0 else .3 if n['t']%1==0 else 0
            u=L*(1.0 if lead else .74)*(1+.20*con+.10*(met-.4)+.16*(arch-.7)+.03*rng.normal())
            if n['j']==10: u*=.90 if not s['f']&2 else 1
            d=drift.get(st,0)*.7+rng.normal(0,JIT[st]*.7); drift[st]=np.clip(d,-.022,.022)
            fast=s['sc']<=.25; dt=drift[st]*(.35 if fast else 1)*(.5 if 128<=n['t']<222 else 1)-(.010 if lead and n['t']>1 else 0)
            t0=sec(n['t'])+dt; t1=off(n['t']+n['d'])
            out.append(dict(i=i,k=n['k'],j=n['j'],stem=st,v=v,t=round(t0,5),e=round(t1,5),m=n['m'],vel=round(float(np.clip(u,.08,1.)),4),b=n['t'],d=n['d'],n=n['n']))
        s['t0']=round(sec(s['st']),4); s['t1']=round(off(s['st']+16*s['sc']),4)
    beats=[[int(b) ,round(sec(b),4)] for b in range(0,401)]
    fine=sorted(set([i/4 for i in range(1601)]+[k-1e-3 for k in PAUSE])); fine=[[b,round(off(b) if False else sec(b),4)] for b in fine]
    json.dump(dict(fine=fine,S=S,N=out,beats=beats,end=round(sec(400),3)),open(HERE+'/perf.json','w'),ensure_ascii=False)
    return S,out
if __name__=='__main__':
    S,N=perform(); print('板',len(S),'音',len(N),'終わり %.1f秒'%sec(400),[ (b,round(sec(b),1)) for b in(0,64,128,224,288,352,384,400)])
    for st in JIT: print(st,sum(n['stem']==st for n in N),'%.0f秒'%sum(n['e']-n['t'] for n in N if n['stem']==st),end=' / ')
    print()
