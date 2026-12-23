"""声部ごとの実測: 音程(セント)、発音の時刻、無音・破綻、長時間平均スペクトル"""
import sys,json; from synth import *
P=json.load(open(HERE+'/perf.json')); res={}
def onset(x,t,f): # 発音点: その音の倍音の帯域の包絡が、その後の最大の半分に届く時刻
    a=int((t-.12)*FS); s=x[max(0,a):a+int(.30*FS)]; return s
for st in sys.argv[1:] or ['vn','va','vc','cb','fl','hp','pf','mb','be']:
    x=np.load(HERE+f'/../build/stems/{st}.npy').astype(float); c=[]; bad=[]; quiet=[]
    for n in P['N']:
        if n['stem']!=st: continue
        L=n['e']-n['t']; f=float(hz(n['m']))
        if st in('vn','va','vc','cb','fl'):
            if L<.22: continue
            a,b=n['t']+max(.07,L*.18),n['e']-L*.12; a=max(a,b-1.2) if L>1.6 else a; s=x[int(a*FS):int(b*FS)]
            if len(s)<int(3.2*FS/f): continue
            q=float(pitch(s,f))
        else:
            
            if L<.3: continue
            a=n['t']+.03; s=x[int(a*FS):int((a+max(.25,min(L,.8)))*FS)]; q=float(pitch_peak(s,f))
        r=np.sqrt(np.mean(s**2)); quiet.append((r,n['n'],round(n['t'],1))); c.append(q)
        if abs(q)>12: bad.append((round(n['t'],2),n['v'],n['n'],round(L,2),round(q,1)))
    c=np.array(c); z=np.sort([20*np.log10(q[0]+1e-9) for q in quiet]); print(st,'音数',len(c),'中央値 %+.1f'%np.median(c),'絶対誤差の中央 %.1f / 95%% %.1fセント'%(np.median(abs(c)),np.percentile(abs(c),95)),'12c超',len(bad),bad[:10],'大きさの幅(dB) %.0f〜%.0f'%(z[len(z)//20],z[-len(z)//20]))
    X=np.zeros(4097); k=0; mxa=1e-3*np.abs(x).max()
    for i in range(0,len(x)-8192,8192*4):
        s=x[i:i+8192]
        if s.std()>mxa: X+=np.abs(np.fft.rfft(s*np.hanning(8192)))**2; k+=1
    fr=np.fft.rfftfreq(8192,1/FS); band=[(125,250),(250,500),(500,1000),(1000,2000),(2000,4000),(4000,8000),(8000,16000)]; e=np.array([X[(fr>=a)&(fr<b)].sum() for a,b in band]); print('   長時間平均(1/1oct, dB)',np.round(10*np.log10(e/e.max()+1e-12)).astype(int))
