"""作曲用とは別に書いた譜面検査: 並行5度8度・音域・不協和とその処理・主題以外の音の有無"""
import sys,collections
from score import *
S,N=load(sys.argv[1]) if len(sys.argv)>1 else load()
show=[a for a in sys.argv[2:]]
F='PIRJ'; ev=sorted({n['t'] for n in N}); RNG=dict(vn=(55,93),va=(48,79),vc=(36,72),cb=(28,55),fl=(60,96),hp=(24,103),hq=(24,103),pl=(21,108),pr=(21,108),mb=(45,96),be=(60,96))
ring=dict(mb=1,hp=3,hq=3,pl=4,pr=4,be=6)
bad=collections.Counter(); par=[]; rows=[]; rng=[]
by={}
for n in N: by[(n['i'],n['k'])]=n
def step(n):
    a,b=by.get((n['i'],n['k']-1)),by.get((n['i'],n['k']+1))
    return (a is not None and abs(a['step']-n['step'])==1),(b is not None and abs(b['step']-n['step'])==1)
for n in N:
    lo,hi=RNG[n['v']]
    if not lo<=n['m']<=hi: rng.append((n['v'],n['t'],n['n']))
kinds=collections.Counter(); harsh=[]
for t in ev:
    cur=[n for n in N if n['t']<=t<n['t']+n['d'] and t-n['t']<=2.2*ring.get(n['v'],1e9)]; cur.sort(key=lambda n:n['m'])
    new=[n for n in cur if n['t']==t]; dz=[]
    for i,a in enumerate(cur):
        for b in cur[i+1:]:
            if a['t']!=t and b['t']!=t: continue
            iv=b['m']-a['m'];ic=iv%12
            d=ic in(1,2,10,11) or ic==6 or (ic==5 and a is cur[0])
            if a['t']==t==b['t'] and ic in(0,7) and a['i']!=b['i'] and not (S[a['i']].get('dbl') or S[b['i']].get('dbl')):
                pa,pb=by.get((a['i'],a['k']-1)),by.get((b['i'],b['k']-1))
                if pa and pb and (pb['m']-pa['m'])%12==ic and pa['m']!=a['m'] and pb['m']!=b['m']: par.append((t,a['v'],pa['n']+'>'+a['n'],b['v'],pb['n']+'>'+b['n']))
            if not d: continue
            mv=max((a,b),key=lambda n:n['t']); hd=b if mv is a else a; l,r=step(mv); ov=min(a['t']+a['d'],b['t']+b['d'])-t
            if ic==6: k='三全音'
            elif ic==5: k='低音上の4度'
            elif a['t']!=b['t'] and l and r and ov<=1: k='経過・刺繍'
            elif a['t']!=b['t'] and (l or r) and ov<=.5: k='先取・逸音'
            elif a['t']!=b['t'] and step(hd)[1] and hd['t']+hd['d']-t<=2 : k='掛留'
            elif ic==10: k='短7度の和音音'
            elif ov<=.25: k='瞬間'
            elif ic==2 : k='長2度9度の持続'
            else: k='強い不協和'
            kinds[k]+=1; dz.append(f"{a['v']}{a['n']}-{b['v']}{b['n']}:{k}")
            if k in('強い不協和','長2度9度の持続'): harsh.append((t,a['v']+a['n'],b['v']+b['n'],k,ov))
    rows.append((t,cur,dz))
print('音',len(N),'板',len(S),'余り',sum(1 for i in range(len(S)) if sum(n['i']==i for n in N)!=11))
print('音域外',rng[:8]);print('並行5・8度',len(par),par[:30]);print(dict(kinds));print('要確認',len(harsh))
if show:
    a,b=map(float,show[:2])
    for i,s in enumerate(S):
        if a<=s['st']<b: print(s['v'],s['st'],'x%g'%s['sc'],F[s['f']],name(s['b'],s['sig']),s['sig'],end=' | ')
    print()
    for t,cur,dz in rows:
        if a<=t<b and (t%1==0 or dz): print('%7.3f'%t,' '.join(('*' if n['t']==t else '')+n['v']+n['n'] for n in cur),'   ' + ' '.join(z for z in dz if z.endswith(('強い不協和','持続')) ) )
