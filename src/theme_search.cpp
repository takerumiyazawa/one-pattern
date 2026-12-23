// 主題探し: 旋律として自然で、かつ自分自身の 反行・逆行・拡大・縮小 と重なる形を総当たりに近い形で探す。
// 音高は音階の段(0=主音)。時間は半拍単位。
#include <bits/stdc++.h>
using namespace std; typedef vector<int> V;
struct T{V d,p;int n;}; // d:長さ(1/2拍) p:段
static int md(int a,int m){return ((a%m)+m)%m;}
struct S{int p[128];int on[128];float st[128];}; // 展開: その時刻の段, 音の始まり, 経過音らしさ
static void ex(const T&t,int form,int sc,S&s){ // form bit0=反行 bit1=逆行
  int k=0,n=t.n;for(int i=0;i<n;i++){int j=(form&2)?n-1-i:i;int q=(form&1)?-t.p[j]:t.p[j];
    auto g=[&](int i2){int j2=(form&2)?n-1-i2:i2;return (form&1)?-t.p[j2]:t.p[j2];};
    bool a=i>0&&abs(q-g(i-1))==1,b=i<n-1&&abs(g(i+1)-q)==1;float f=a&&b?.18f:(a||b?.6f:1.f);
    for(int u=0;u<t.d[j]*sc;u++){s.p[k]=q;s.on[k]=u==0?0:u;s.st[k]=f;k++;}}}
static float mw(int t){return t%8==0?1.f:t%4==0?.8f:t%2==0?.6f:.3f;}
// A を基準に B(+tr) を時刻 off(A上) から重ねた費用, 1拍あたり
static float pc(const S&A,int a0,const S&B,int b0,int len,int tr){float c=0;int pi=-1,pa=0,pb=0;
  for(int t=0;t<len;t++){int x=A.p[a0+t],y=B.p[b0+t]+tr;int i=md(y-x,7);bool na=A.on[a0+t]==0,nb=B.on[b0+t]==0;
    float w=mw(a0+t);
    if(i==1||i==6||i==3){float k=(i==3?.35f:1.f);float f=1; if(nb&&!na)f=B.st[b0+t];else if(na&&!nb)f=A.st[a0+t];else if(na&&nb)f=1.15f;else f=.8f*min(A.st[a0+t],B.st[b0+t])+.1f; c+=k*w*f;}
    if(i==0)c+=.05f*w; if((i==0||i==4)&&pi==i&&na&&nb&&x!=pa&&y!=pb)c+=1.2f;
    if(na||nb||t==0){pi=i;pa=x;pb=y;} else {pi=i;pa=x;pb=y;}}
  return c/(len/2.f);}
struct Res{float tot,mel,stack,can,mir,ret;T t;string info;};
static float melody(const T&t){int n=t.n;const V&p=t.p;float s=0;int hi=*max_element(p.begin(),p.end()),lo=*min_element(p.begin(),p.end());int r=hi-lo;
  if(r<5||r>8)return -99; int ch=count(p.begin(),p.end(),hi);if(ch>1)s-=1.5;int pk=max_element(p.begin(),p.end())-p.begin();int tt=0;for(int i=0;i<pk;i++)tt+=t.d[i];if(tt>=6&&tt<=22)s+=1;else s-=.6;
  int leaps=0,st=0,same=0,dirch=0;for(int i=1;i<n;i++){int d=p[i]-p[i-1];if(d==0)return -99;if(abs(d)==1)st++;if(abs(d)>=3){leaps++;if(i<n-1){int e=p[i+1]-p[i];if(e*d>0)s-=abs(e)>1?1.5:.5;else if(abs(e)==1)s+=.4;}if(t.d[i-1]<2)s-=1;}
    if(abs(d)==6)return -99;if(i>1){int e=p[i-1]-p[i-2];if(d*e<0)dirch++;if(d==-e&&i>2&&p[i-3]==p[i-1])s-=1.2;}
    if(i>2&&d==p[i-1]-p[i-2]&&d==p[i-2]-p[i-3]&&abs(d)==1&&i>3&&d==p[i-3]-p[i-4])s-=.6;}
  if(leaps<1||leaps>3)return -99; s+=st>=n*0.5?.8:-1; if(dirch>n*0.7)s-=1.2;if(dirch<3)s-=1;
  if(abs(p[n-1]-p[n-2])==1)s+=1;else s-=1.5; int f=p[1]-p[0];if(abs(f)>=3)s+=1.2; V u=p;sort(u.begin(),u.end());u.erase(unique(u.begin(),u.end()),u.end());s+=.25*u.size();
  // 三全音の輪郭 (F=2,B=5): 直接の跳躍を禁ずる
  for(int i=1;i<n;i++){int a=md(p[i],7),b=md(p[i-1],7);if((a==2&&b==5)||(a==5&&b==2))return -99;}
  return s;}
static bool eval(Res&r){const T&t=r.t;static thread_local S s1[4],s2[4],s4[2];for(int f=0;f<4;f++){ex(t,f,1,s1[f]);ex(t,f,2,s2[f]);if(f<2)ex(t,f,4,s4[f]);}
  char b[200];string inf;
  // 鏡: P と I 同時
  float mir=9;int mt=0;for(int k=0;k<7;k++){float c=pc(s1[0],0,s1[1],0,32,k);if(c<mir)mir=c,mt=k;}
  float ret=9;int rf=0,rt=0;for(int f=2;f<4;f++)for(int k=0;k<7;k++){float c=pc(s1[0],0,s1[f],0,32,k);if(c<ret)ret=c,rf=f,rt=k;}
  // カノン: 同形 (P/P), 反行 (P/I)
  vector<float> cs;string cinf;for(int f=0;f<2;f++)for(int o=2;o<=16;o+=2){float bc=9;int bk=0;for(int k=0;k<7;k++){float c=pc(s1[0],o,s1[f],0,32-o,k);if(c<bc)bc=c,bk=k;}cs.push_back(bc);if(bc<.12){snprintf(b,200," %c+%d拍/%d度:%.2f",f?'I':'P',o/2,bk+1,bc);cinf+=b;}}
  sort(cs.begin(),cs.end());float can=0;for(int i=0;i<6;i++)can+=cs[i]/6;
  // 塔: x4 上に x2 を2回, x1 を4回
  float best=9;string si;for(int f4=0;f4<2;f4++){float tot=0;string q;for(int h=0;h<2;h++){float bh=9;string qh;for(int f2=0;f2<4;f2++)for(int k2=0;k2<7;k2++){float c=pc(s4[f4],h*64,s2[f2],0,64,k2);if(c>.5)continue;float cc=c;string z;for(int g=0;g<2;g++){float bg=9;int bf=0,bk=0;for(int f1=0;f1<4;f1++)for(int k1=0;k1<7;k1++){float e=pc(s4[f4],h*64+g*32,s1[f1],0,32,k1);if(e>bg)continue;e+=pc(s2[f2],g*32,s1[f1],0,32,k1);if(e<bg)bg=e,bf=f1,bk=k1;}cc+=bg/2;snprintf(b,200,"(%d,%d)",bf,bk);z+=b;}
        if(cc<bh){bh=cc;snprintf(b,200," [x2 %d,%d %s]",f2,k2,z.c_str());qh=b;}}tot+=bh/2;q+=qh;}
    if(tot<best){best=tot;snprintf(b,200,"x4 %d",f4);si=b+q;}}
  r.stack=best;r.can=can;r.mir=mir;r.ret=ret;r.tot=r.mel*.12f-best*1.0f-can*1.2f-mir*.8f-ret*.4f;
  snprintf(b,200,"鏡+%d 逆%d+%d |",mt,rf,rt);r.info=b+si+" |"+cinf;return true;}
int main(int c,char**v){double secs=atof(v[1]);int seed=atoi(v[2]);vector<V> R={{6,2,4,2,2,3,1,1,1,2,8},{4,4,2,2,4,3,1,1,1,2,8},{6,1,1,4,4,2,2,2,2,8},{4,2,2,6,2,2,2,1,1,2,8},{6,2,3,1,2,2,4,2,2,8},{4,3,1,4,2,2,1,1,1,1,4,8},{4,2,2,3,1,2,2,6,2,8},{6,2,3,1,2,2,1,1,2,4,8},{6,2,6,1,1,2,2,2,2,8},{4,4,3,1,4,2,2,1,1,2,8}};
  auto t0=chrono::steady_clock::now();vector<thread> th;mutex m;vector<vector<Res>> all(R.size());atomic<long> cnt{0},mc{0};
  for(int w=0;w<2;w++)th.emplace_back([&,w]{mt19937 g(seed*77+w);vector<vector<Res>> L(R.size());static const int stp[]={-1,1,-1,1,-1,1,-2,2,-1,1,-2,2,3,-3,4,-4,5};long n=0,k=0;
    while(chrono::duration<double>(chrono::steady_clock::now()-t0).count()<secs)for(int z=0;z<2000;z++){int ri=g()%R.size();Res r;r.t.d=R[ri];r.t.n=r.t.d.size();r.t.p.resize(r.t.n);auto&p=r.t.p;p[0]=0;for(int i=1;i<r.t.n;i++)p[i]=p[i-1]+stp[g()%17];if(p.back()!=0&&p.back()!=0)continue;n++;r.mel=melody(r.t);if(r.mel<3.2)continue;k++;eval(r);auto&q=L[ri];q.push_back(r);if(q.size()>400){sort(q.begin(),q.end(),[](auto&a,auto&b){return a.tot>b.tot;});q.resize(150);}}
    cnt+=n;mc+=k;lock_guard<mutex> l(m);for(size_t i=0;i<R.size();i++)for(auto&x:L[i])all[i].push_back(x);});
  for(auto&x:th)x.join();fprintf(stderr,"生成 %ld 旋律合格 %ld\n",cnt.load(),mc.load());const char*N="DEFGABC";
  for(size_t i=0;i<R.size();i++){auto&q=all[i];sort(q.begin(),q.end(),[](auto&a,auto&b){return a.tot>b.tot;});set<V> seen;int o=0;for(auto&r:q){if(o>=7)break;if(!seen.insert(r.t.p).second)continue;o++;printf("R%zu %.3f mel%.1f 塔%.3f 輪%.3f 鏡%.3f 逆%.3f  ",i,r.tot,r.mel,r.stack,r.can,r.mir,r.ret);for(int j=0;j<r.t.n;j++){int p=r.t.p[j];printf("%c%s%d ",N[md(p,7)],p<0?",":p>6?"'":"",r.t.d[j]);}printf(" [");for(int x:r.t.p)printf("%d,",x);printf("]\n     %s\n",r.info.c_str());}}}
