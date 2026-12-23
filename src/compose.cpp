// 一つの主題の変形だけを板に、和声と声部進行の費用が最小になる形と高さを焼きなましで選ぶ。
#include <bits/stdc++.h>
using namespace std;
static const double TD[11]={2,2,1,1,2,1.5,.5,.5,.5,1,4};static const int TP[11]={0,4,3,4,5,4,0,1,0,-1,0};
struct Opt{int f,b;};struct Slot{string v;double st,sc;int sig;vector<Opt> o;int c;bool fixed;string dbl;int dk=0;};
struct Cad{double t;int r[3];};static vector<Cad> CD;
struct N{double t,d;int m,s;int sl;int k;double pass;int pm;double rt;};
static int stepOf(const string&s){static const string L="CDEFGAB";return L.find(s[0])+7*(s[1]-'0');} // C0=0
static int midi(int st,int sig){static const int B[7]={0,2,4,5,7,9,11};int o=(int)floor(st/7.),l=st-7*o;static const int fs[7]={3,0,4,1,5,2,6};int a=0;for(int i=0;i<abs(sig);i++){if(sig>0&&fs[i]==l)a=1;if(sig<0&&fs[6-i]==l)a=-1;}return 12*(o+1)+B[l]+a;}
map<string,array<int,4>> RNG={{"vn",{57,88,62,84}},{"va",{48,79,53,74}},{"vc",{36,69,41,64}},{"cb",{31,55,33,52}},{"fl",{60,95,65,88}},{"hp",{31,79,36,74}},{"hq",{50,91,55,86}},{"pl",{29,64,36,60}},{"pr",{53,96,57,91}},{"mb",{53,93,57,91}},{"be",{60,86,65,84}}};
static double ringT(const string&v){return v=="mb"?1.0:(v=="hp"||v=="hq")?3.:(v=="pl"||v=="pr")?4.:v=="be"?6.:1e9;}
vector<Slot> S;double B0=1e9,B1=0;
static void notes(const Slot&s,int si,vector<N>&out){const Opt&o=s.o[s.c];double t=s.st;int q[11];double d[11];for(int i=0;i<11;i++){int j=(o.f&2)?10-i:i;q[i]=(o.f&1)?-TP[j]:TP[j];d[i]=TD[j]*s.sc;}
  for(int i=0;i<11;i++){int st=o.b+q[i];bool a=i&&abs(q[i]-q[i-1])==1,b=i<10&&abs(q[i+1]-q[i])==1;out.push_back({t,d[i],midi(st,s.sig),st,si,i,a&&b?.2:(a||b)?.6:1.,i?midi(o.b+q[i-1],s.sig):-1,1/ringT(s.v)});t+=d[i];}}
static double metric(double t){static double M[128];static bool in=false;if(!in){in=true;for(int i=0;i<128;i++)M[i]=i==0?1:i==64?.85:i%32==0?.65:i%16==0?.3:.12;}return M[((int)(t*32+.01))&127];}
struct Cost{double dis=0,chord=0,par=0,bass=0,mel=0,range=0,var=0;double sum()const{return dis+chord+par+bass+mel+range+var;}};
static const vector<pair<vector<int>,double>> CH={{{0,4,7},0},{{0,3,7},0},{{0,7},.12},{{0,3,7,10},.18},{{0,4,7,11},.22},{{0,4,7,10},.25},{{0,2,7},.45},{{0,3,6},.5},{{0,3,6,10},.5},{{0,5,7},.5}};
static Cost cost(double lo,double hi){Cost c;int G=8;int n0=lo*G,n1=hi*G;static vector<vector<N>> nt;nt.resize(S.size());vector<N> all;for(size_t i=0;i<S.size();i++){auto&s=S[i];if(!s.dbl.empty())continue;if(s.st+16*s.sc<=lo||s.st>=hi)continue;vector<N> x;notes(s,i,x);int mn=999,mx=0;double av=0;for(auto&n:x){mn=min(mn,n.m);mx=max(mx,n.m);av+=n.m/11.;}auto&r=RNG[s.v];if(mn<r[0])c.range+=2*(r[0]-mn);if(mx>r[1])c.range+=2*(mx-r[1]);if(mn<r[2])c.range+=.12*(r[2]-mn);if(mx>r[3])c.range+=.12*(mx-r[3]);
    for(size_t j=0;j<S.size();j++)if(j!=i&&fabs(S[j].st+16*S[j].sc-s.st)<4.1&&S[j].st<s.st&&S[j].dbl.empty()&&S[j].v==s.v){vector<N> y;notes(S[j],j,y);int d=abs(y[10].s-x[0].s);if(d>7)c.mel+=.8*(d-7);else if(d==6)c.mel+=.8;if(S[j].o[S[j].c].f==s.o[s.c].f){c.var+=.35;if(S[j].o[S[j].c].b==s.o[s.c].b)c.var+=.8;}}
    all.insert(all.end(),x.begin(),x.end());}
  sort(all.begin(),all.end(),[](auto&a,auto&b){return a.t<b.t;});
  size_t st=0;vector<const N*> cur;for(int g=n0;g<n1;g++){double t=g/(double)G;cur.erase(remove_if(cur.begin(),cur.end(),[&](const N*n){return n->t+n->d<=t+1e-9;}),cur.end());
    while(st<all.size()&&all[st].t<=t+1e-9){if(all[st].t+all[st].d>t+1e-9)cur.push_back(&all[st]);st++;}
    for(auto&q:CD)if(fabs(q.t-t)<1e-9)for(auto n:cur){int p=((n->s%7)+7)%7;if(p!=q.r[0]&&p!=q.r[1]&&p!=q.r[2])c.chord+=15;}
    if(cur.size()<2)continue;const N*bs=nullptr;for(auto n:cur)if(!bs||n->m<bs->m)bs=n;double w0=metric(t);
    for(size_t i=0;i<cur.size();i++)for(size_t j=0;j<i;j++){auto a=cur[i],b=cur[j];int iv=abs(a->m-b->m),ic=iv%12;double k=0;if(ic==1||ic==11)k=1.3;else if(ic==2||ic==10)k=ic==10?.55:.85;else if(ic==6)k=.5;else if(ic==5&&(a==bs||b==bs))k=.35;if(ic==1&&iv==1)k=1.8;if(iv==0&&S[a->sl].v!=S[b->sl].v)k=.04;
      if(k){const N*mv=a->t>=b->t?a:b,*hd=mv==a?b:a;double f;if(a->t==b->t)f=1.1;else f=mv->pass; // 後から来た音が動機
        double on=mv->t; if(f<.5&&mv->d>1)f=.5; double wm=max(w0,metric(on)*.8);
        double e_=(t-a->t)*a->rt+(t-b->t)*b->rt;double dw=e_<1e-6?1:exp(-e_);(void)hd;
        c.dis+=k*f*wm*dw/G*1.6;}}
    if(g%(G/2)==0){double w=(g%G==0?1:.4)*(w0>.8?1.3:1);double pc[12]={0};for(auto n:cur){double e_=(t-n->t)*n->rt;double x=e_<1e-6?1:exp(-e_);if(n->d<.4)x*=.4;if(n->t==t||n->d>=1)pc[n->m%12]=max(pc[n->m%12],x);}
      double best=9;int br=0;static vector<int> MK;if(MK.empty())for(auto&h:CH)for(int r=0;r<12;r++){int m=0;for(int q:h.first)m|=1<<((r+q)%12);MK.push_back(m);}int hh=0;for(auto&h:CH)for(int r=0;r<12;r++){double e=h.second;int m_=MK[hh++];for(int p=0;p<12;p++)if(!(m_>>p&1))e+=.8*pc[p];if(e>=best)continue;double inv=0;int bi=((bs->m-r)%12+12)%12;if(bi==0)inv=0;else if(bi==3||bi==4)inv=.06;else if(bi==7)inv=.2;else inv=.15;if(e+inv<best)best=e+inv,br=r;}(void)br;c.chord+=w*best*.7;}
    // 並行5度8度
    for(size_t i=0;i<cur.size();i++)for(size_t j=0;j<i;j++){auto a=cur[i],b=cur[j];if(a->t!=t||b->t!=t||a->sl==b->sl)continue;int ic=abs(a->m-b->m)%12;if(ic!=0&&ic!=7)continue;if(!a->k||!b->k)continue;// 直前まで同時に鳴っていたか
      int pi=abs(a->pm-b->pm)%12;if(pi==ic&&a->pm!=a->m&&b->pm!=b->m)c.par+=7;}
  }return c;}
int main(int ac,char**av){ifstream f(av[1]);double lo=atof(av[2]),hi=atof(av[3]),secs=atof(av[4]);int seed=atoi(av[5]);const char*sol=av[6];string l;while(getline(f,l)){if(l.empty()||l[0]=='#')continue;istringstream s(l);if(l.rfind("cad",0)==0){string z,r;Cad q;s>>z>>q.t>>r;int k=(string("CDEFGAB").find(r[0]));q.r[0]=k;q.r[1]=(k+2)%7;q.r[2]=(k+4)%7;CD.push_back(q);continue;}Slot x;string fm,b;s>>x.v>>x.st>>x.sc>>fm>>b>>x.sig;if(fm[0]=='@'){x.dbl=fm.substr(1);x.dk=stoi(b);x.o.push_back({0,0});x.c=0;x.fixed=true;S.push_back(x);continue;}int a,z;if(b[0]=='=')a=z=stepOf(b.substr(1));else{a=stepOf(b.substr(0,2));z=stepOf(b.substr(3,2));}for(char q:fm)for(int k=a;k<=z;k++)x.o.push_back({(int)string("PIRJ").find(q),k});x.c=0;x.fixed=x.o.size()==1;S.push_back(x);}
  {ifstream g(sol);string v;double st;int fo,b;while(g>>v>>st>>fo>>b)for(auto&s:S)if(s.dbl.empty()&&s.v==v&&fabs(s.st-st)<1e-6)for(size_t i=0;i<s.o.size();i++)if(s.o[i].f==fo&&s.o[i].b==b)s.c=i;}
  vector<int> fr;for(size_t i=0;i<S.size();i++)if(S[i].o.size()>1&&S[i].st>=lo-1e-6&&S[i].st<hi)fr.push_back(i);double h2=hi;for(int i:fr)h2=max(h2,S[i].st+min(16.*S[i].sc,64.));double l2=max(0.,lo-4);
  auto run=[&](int sd){mt19937 g(sd);auto t0=chrono::steady_clock::now();double cu=cost(l2,h2).sum(),be=cu;vector<int> bc;for(auto&s:S)bc.push_back(s.c);long n=0;while(1){double el=chrono::duration<double>(chrono::steady_clock::now()-t0).count()/secs;if(el>1)break;double T=3.*pow(.03,el);for(int z=0;z<20;z++){n++;int i=fr[g()%fr.size()],o=S[i].c;int i2=-1,o2=0,c1=g()%S[i].o.size(),c2=0;if(g()%4==0&&fr.size()>1){i2=fr[g()%fr.size()];if(i2==i)i2=-1;else{o2=S[i2].c;c2=g()%S[i2].o.size();}}double wa=S[i].st,wb=S[i].st+16*S[i].sc;if(i2>=0){wa=min(wa,S[i2].st);wb=max(wb,S[i2].st+16*S[i2].sc);}wa=max(l2,wa);wb=min(h2,wb+4.125);double c0=cost(wa,wb).sum();S[i].c=c1;if(i2>=0)S[i2].c=c2;double c=cu+cost(wa,wb).sum()-c0;if(c<cu||exp((cu-c)/T)>(g()%100000)/1e5){cu=c;if(c<be){be=c;for(size_t k=0;k<S.size();k++)bc[k]=S[k].c;}}else{if(i2>=0)S[i2].c=o2;S[i].c=o;}}}for(size_t k=0;k<S.size();k++)S[k].c=bc[k];fprintf(stderr,"%ld手 ",n);return be;};
  if(secs>0&&fr.size())run(seed);
  Cost c=cost(l2,h2);fprintf(stderr,"%g-%g 計%.2f 不協和%.2f 和音%.2f 並行%.0f 音程%.2f 音域%.2f 変化%.2f (拍あたり%.3f)\n",l2,h2,c.sum(),c.dis,c.chord,c.par,c.mel,c.range,c.var,c.sum()/(h2-l2));
  for(auto&s:S)if(!s.dbl.empty())for(auto&q:S)if(q.v==s.dbl&&q.dbl.empty()&&q.st==s.st&&q.sc==s.sc){s.o[0]=q.o[q.c];s.o[0].b+=s.dk;}
  ofstream o(sol);for(auto&s:S)o<<s.v<<" "<<s.st<<" "<<s.o[s.c].f<<" "<<s.o[s.c].b<<"\n";
  ofstream j(string(sol)+".json");j<<"[";for(size_t i=0;i<S.size();i++){auto&s=S[i];j<<(i?",\n":"")<<"{\"v\":\""<<s.v<<"\",\"st\":"<<s.st<<",\"sc\":"<<s.sc<<",\"f\":"<<s.o[s.c].f<<",\"b\":"<<s.o[s.c].b<<",\"sig\":"<<s.sig<<(s.dbl.empty()?"":",\"dbl\":\""+s.dbl+"\"")<<"}";}j<<"]";}
