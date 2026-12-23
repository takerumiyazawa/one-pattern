"""主題と「板」(変形の指定)から譜面を作る。すべての音はここで主題から生まれる。"""
import json,os
HERE=os.path.dirname(os.path.abspath(__file__))
TD=[2,2,1,1,2,1.5,.5,.5,.5,1,4]; TP=[0,4,3,4,5,4,0,1,0,-1,0]   # 長さ(拍) / 音階の段  D A G A B A D E D C D
B=[0,2,4,5,7,9,11]; FS=[3,0,4,1,5,2,6]; NM='CDEFGAB'
def acc(l,sig):
    i=FS.index(l)
    return 1 if sig>0 and i<sig else -1 if sig<0 and 6-i<-sig else 0
def midi(step,sig):
    o,l=divmod(step,7); return 12*(o+1)+B[l]+acc(l,sig)
def name(step,sig):
    o,l=divmod(step,7); return NM[l]+{1:'#',-1:'b',0:''}[acc(l,sig)]+str(o)
def expand(s,i=0):
    r=[];t=s['st'];idx=range(10,-1,-1) if s['f']&2 else range(11)
    for k,j in enumerate(idx):
        p=s['b']+(-TP[j] if s['f']&1 else TP[j]); d=TD[j]*s['sc']
        r.append(dict(t=t,d=d,m=midi(p,s['sig']),step=p,n=name(p,s['sig']),i=i,k=k,j=j,v=s['v'],sig=s['sig'])); t+=d
    return r
def load(p=HERE+'/score.json'):
    S=json.load(open(p)); return S,[n for i,s in enumerate(S) for n in expand(s,i)]
