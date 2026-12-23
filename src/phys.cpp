// 楽器の物理模型。制御曲線(音高・弓速・弓圧・息など)は Python 側が作り、ここは振動だけを解く。
#include <cmath>
#include <vector>
#include <cstdint>
#include <algorithm>
using std::vector;
struct Rng{uint64_t s;double u(){s^=s<<13;s^=s>>7;s^=s<<17;return (s>>11)*(1.0/9007199254740992.0)*2-1;}};
struct Delay{vector<double> b;int w=0,m;Delay(int n){m=1;while(m<n)m<<=1;b.assign(m,0);m--;}
  void push(double x){b[w]=x;w=(w+1)&m;}
  double read(double d)const{ // 3次ラグランジュ補間。d>=1
    int i=(int)d;double f=d-i;auto g=[&](int k){return b[(w-k)&m];};double a=g(i-1<1?1:i-1),c=g(i),e=g(i+1),h=g(i+2);
    double fm=f+1;return -f*(f-1)*(f-2)/6*a+fm*(f-1)*(f-2)/2*c-fm*f*(f-2)/2*e+fm*f*(f-1)/6*h;}};
static inline double lerp(const double*c,int i,int hop){int k=i/hop;double f=(i%hop)/(double)hop;return c[k]+(c[k+1]-c[k])*f;}
extern "C"{
// 弓奏弦: 弓の接点で弦を二つの導波路に分け、静止/滑り摩擦(履歴つき)を毎標本解く。内部で2倍標本化。
// f:音高 vb:弓速 fb:弓圧 be:弓の位置(駒からの割合) lp:駒の反射の丸さ t60:弦の余韻
void bowed(int n,int hop,double fs,const double*f,const double*vb,const double*fb,const double*be,const double*lp,const double*t60,double noise,uint64_t seed,double*out){
  const int O=2;double sr=fs*O;Delay N(1<<13),B(1<<13);Rng r{seed*7919+13};double z=0,z2=0,nz=0,nz2=0,h1=0,slip=1;bool stick=false;double tz=0;
  const double ms=.8,md=.28,dm=ms-md,v0=.12;
  for(int i=0;i<n;i++){double ff=lerp(f,i,hop),v=lerp(vb,i,hop),F=lerp(fb,i,hop),b=lerp(be,i,hop),a=lerp(lp,i,hop),T=sr/ff;double g=pow(10,-3/(ff*lerp(t60,i,hop)));double acc=0;
    double dl=a/(1-a);// 低域での一次フィルタの群遅延
    double dB=std::max(1.2,b*T-dl*.0-.5),dN=std::max(1.2,T-dB-dl-1.0);
    for(int o=0;o<O;o++){double w=r.u();nz+=.35*(w-nz);nz2+=.02*(w-nz2);
      double x=B.read(dB);z=(1-a)*x+a*z;double vB=-g*z;double y=N.read(dN);z2=.93*y+.07*z2;double vN=-.998*z2;
      double vh=vB+vN,D0=vh-v;double Fe=std::max(0.,F*(1+noise*(2.2*nz2+(stick?.15:1.)*nz)));double D=fabs(D0),fr;
      if(Fe<=1e-9){fr=0;stick=false;}
      else{bool st;double q=0;double bb=v0-D+Fe*md,cc=v0*(Fe*ms-D);double disc=bb*bb-4*cc;bool sl=disc>=0&&(q=(-bb+sqrt(disc))/2)>0;
        if(stick)st=D<=Fe*ms;else st=!sl; if(!st&&!sl)st=true;
        if(st)fr=-D0;else fr=-(D0>0?1:-1)*(D-q);stick=st;}
      N.push(vB+fr);B.push(vN+fr);acc+=z;} // 駒が受ける力 ∝ 到来波
    out[i]=acc/O;(void)h1;(void)slip;(void)tz;}}
// フルート: 息のジェット(遅延+3次の非線形)が管(導波路)を駆動する
void flute(int n,int hop,double fs,const double*f,const double*br,const double*nzamp,const double*jr,const double*lpv,double er,double jrf,double off,uint64_t seed,double*out){
  const int O=2;double sr=fs*O;Delay bore(1<<12),jet(1<<12);Rng r{seed*104729+7};double lp=0,dx=0,dy=0,ns=0,ns2=0,last=0;
  for(int i=0;i<n;i++){double T=sr/lerp(f,i,hop),p=lerp(br,i,hop),na=lerp(nzamp,i,hop),j=lerp(jr,i,hop),a=lerp(lpv,i,hop),acc=0;
    double L=std::max(4.,T-a/(1-a)-1.);
    for(int o=0;o<O;o++){double w=r.u();ns+=.25*(w-ns);ns2+=.02*(w-ns2);double pp=p*(1+na*(1.5*ns+1.2*ns2));
      lp=(1-a)*last+a*lp;double t=lp;double y=t-dx+.9985*dy;dx=t;dy=y;t=y; // 反射・低域通過・直流除去
      double q=pp+jrf*t;jet.push(q);q=jet.read(std::max(1.2,j*L));q+=off;q=q*(q*q-1);q=std::clamp(q,-1.,1.);
      bore.push(q+er*t);last=bore.read(L);acc+=.5*(last+bore.read(std::max(2.,L*.855)))+.12*pp*ns*na;}
    out[i]=acc/O;}}
// 打弦・打鍵棒: 弾性のある槌(力=K*つぶれ^p, 履歴つき)と、振動様式の集まりとしての弦/棒を同時に解く。
// w:角振動数 s:減衰 ph:打点での形 gm:打点の感度(1/様式質量) → 接触後の各様式の状態 q,qd と接触力を返す
int strike(int M,const double*w,const double*s,const double*ph,double minv,double mh,double K,double p,double v0,double hys,double fs,int maxn,double*q,double*qd,double*force){
  vector<double> C(M),S(M),E(M);double dt=1/fs;for(int m=0;m<M;m++){q[m]=qd[m]=0;}
  double y=0,v=v0,pc=0;int n=0,off=0;
  for(;n<maxn;n++){double u=0;for(int m=0;m<M;m++)u+=ph[m]*q[m];double c=y-u;double F=0;if(c>0){double dc=(c-pc)/dt;F=K*pow(c,p)*std::max(0.,1+hys*dc/v0);off=0;}else off++;pc=std::max(c,0.);force[n]=F;
    for(int m=0;m<M;m++){qd[m]+=dt*(ph[m]*minv*F-w[m]*w[m]*q[m]-2*s[m]*qd[m]);q[m]+=dt*qd[m];}
    v-=dt*F/mh;y+=dt*v;if(off>64&&v<=0)break;}
  return n;}
// 様式の自由振動を加算。rel 以降は減衰率 sd を足す(止音)
void ring(int M,const double*w,const double*s,const double*ac,const double*as,double fs,int n,int rel,double sd,int start,double*out){
  for(int m=0;m<M;m++){if(w[m]>=M_PI*fs*.98)continue;double e=exp(-s[m]/fs),e2=exp(-(s[m]+sd)/fs),c=cos(w[m]/fs),d=sin(w[m]/fs),x=ac[m],y=as[m]; // x cos + y sin
    for(int i=start;i<n;i++){out[i]+=x;double k=(i-start)<rel?e:e2;double a=k*(x*c+y*d),b=k*(y*c-x*d);x=a;y=b;if((i&255)==0&&x*x+y*y<1e-16)break;}}}
}
