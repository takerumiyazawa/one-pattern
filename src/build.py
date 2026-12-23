"""乾いた声部を MP3 の片に分けて埋め込み、一枚の index.html を作る。 使い方: build.py [kbps]"""
import numpy as np,json,base64,subprocess,sys,os,re,urllib.request,urllib.parse,io,wave,tempfile,concurrent.futures as cf,imageio_ffmpeg
from score import HERE
FS=48000; FF=imageio_ffmpeg.get_ffmpeg_exe(); B=HERE+'/../build/'; PRE=.06; WIN=10.; BR=dict(vn=80,va=72,vc=72,cb=48,fl=72,hp=72,pf=72,mb=72,be=64,dr=64)
Q=float(sys.argv[1]) if len(sys.argv)>1 else 1.
def mp3(x,br):
    b=io.BytesIO(); w=wave.open(b,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(FS); r=np.random.default_rng(0); w.writeframes((np.clip(x,-1,1)*32766+r.triangular(-1,0,1,len(x))).astype('<i2').tobytes()); w.close()
    return subprocess.run([FF,'-v','error','-i','pipe:0','-c:a','libmp3lame','-b:a',f'{br}k','-ar','48000','-f','mp3','pipe:1'],input=b.getvalue(),capture_output=True,check=True).stdout
P=json.load(open(HERE+'/perf.json')); BAL=json.load(open(HERE+'/balance.json')); LV=json.load(open(B+'levels.json')); jobs=[]; g={}
for s in BAL['db']:
    x=np.load(B+f'stems/{s}.npy'); pk=float(np.abs(x).max()); x=x/pk*.89; g[s]=pk/.89*10**(BAL['db'][s]/20)
    env=np.abs(x).reshape(-1,FS//20 if len(x)%(FS//20)==0 else 1) if False else np.array([np.abs(x[i:i+2400]).max() for i in range(0,len(x),2400)]); on=env>10**(-66/20)
    # 鳴っている区間を求め、10秒前後の片に切る
    i=0; n=len(on)
    while i<n:
        if not on[i]: i+=1; continue
        j=i
        while j<n and on[j:j+12].any(): j+=1
        t0,t1=max(0,i*.05-.1),min(j*.05+.1,len(x)/FS); k=max(1,round((t1-t0)/WIN)); e=np.linspace(t0,t1,k+1)
        for a in range(k): jobs.append((s,float(round(e[a]*FS)/FS),float(round(e[a+1]*FS)/FS),a>0,a<k-1,x))
        i=j+1
def cut(j):
    s,a,b,l,r,x=j; i,k=round((a-PRE)*FS),round((b+.02+PRE)*FS); z=np.zeros(k-i); u,v=max(0,i),min(len(x),k); z[u-i:v-i]=x[u:v]; return dict(s=s,t=a,n=b-a,l=int(l),r=int(r),d=base64.b64encode(mp3(z,int(BR[s]*Q))).decode())
with cf.ThreadPoolExecutor(2) as ex: chunks=list(ex.map(cut,jobs))
pr=np.zeros(FS//2); pr[12000:12040]=np.hanning(40)*.9
beats=P['fine']
D=dict(S=[{k:s[k] for k in('v','st','sc','f','sig','t0','t1','dbl') if k in s} for s in P['S']],N=[[n['i'],n['k'],round(n['t'],4),round(n['e'],4),n['m']] for n in P['N']],beats=beats,end=P['end'],pre=PRE,mix=dict(master=LV['master'],wet=BAL['wet'],send=BAL['send'],g=g),probe=dict(t=float(12000+np.argmax(pr[12000:12040]))/FS,d=base64.b64encode(mp3(pr,96)).decode()),chunks=sorted(chunks,key=lambda c:c['t']))
app,page,room=[open(HERE+'/'+f,encoding='utf8').read() for f in('app.js','page.html','room.js')]
desc='十一の音でできた一本の主題だけから、反行・逆行・拡大・縮小で全曲を組み立てた約六分の器楽曲と、その動く譜面。弦、笛、ハープ、ピアノ、鐘などの音は物理模型で合成している。同じ形の板が速さと向きを変えて回り、針の下で和音になる。板を回して時間を動かし、楽器を一つずつ聴ける。'
ch=''.join(sorted(set(c for c in app+page if c>' ')|set('0123456789')))
fc=B+'font.json'; F=json.load(open(fc)) if os.path.exists(fc) else {}
if F.get('ch')!=ch:
    F=dict(ch=ch)
    for w in(500,900):
        q=urllib.request.Request(f'https://fonts.googleapis.com/css2?family=Zen+Kaku+Gothic+New:wght@{w}&text='+urllib.parse.quote(ch,safe=''),headers={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'})
        u=re.findall(r'url\((.*?)\)',urllib.request.urlopen(q,timeout=30).read().decode()); assert len(u)==1,len(u); f=urllib.request.urlopen(u[0],timeout=30).read(); assert f[:4]==b'wOF2'; F[str(w)]=base64.b64encode(f).decode()
    json.dump(F,open(fc,'w'))
font='/* Zen Kaku Gothic New, SIL Open Font License 1.1 */'+''.join(f'@font-face{{font-family:Zen;font-weight:{w};src:url(data:font/woff2;base64,{F[str(w)]}) format("woff2")}}' for w in(500,900))
h=page.replace('__DESC__',desc).replace('/*FONT*/',font).replace('/*ROOM*/',room.split("if(typeof module")[0]).replace('/*DATA*/null',json.dumps(D,separators=(',',':'),ensure_ascii=False)).replace('/*APP*/',app)
open(HERE+'/../index.html','w',encoding='utf8').write(h); print('片',len(chunks),'音の長さ %.0f秒'%sum(c['n'] for c in chunks),'%.2f MB'%(len(h.encode())/1e6),{s:round(sum(len(c['d']) for c in chunks if c['s']==s)/1e6,2) for s in g}); assert len(h.encode())<16e6
