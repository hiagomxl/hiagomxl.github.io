// Simplified DeepRacer: Oval_track centre line, first-order speed and steering lags fitted to the training logs, clipped PPO.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
typedef float F;
static uint64_t S[2];static uint64_t sm(uint64_t*x){uint64_t z=(*x+=0x9e3779b97f4a7c15ULL);z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);}
static double U(){uint64_t a=S[0],b=S[1],r=a+b;b^=a;S[0]=((a<<24)|(a>>40))^b^(b<<16);S[1]=(b<<37)|(b>>27);return ((r>>11)+0.5)/9007199254740992.0;}
static double Z(){return sqrt(-2*log(U()))*cos(6.283185307179586*U());}
#define NW 400
static double cx[NW+1],cy[NW+1],LEN;static const double HW=0.30425,OFF=0.533,TV=0.5724,KV=0.8185,TS=0.2049,WB=0.306;
#define NI 12
#define NH 64
#define P1 ((NI+1)*NH)
#define P2 ((NH+1)*NH)
typedef struct{int no,np;F*w,*g,*m,*v;}Net;
static void ini(Net*n,int no,F ls){n->no=no;n->np=P1+P2+(NH+1)*no;n->w=calloc(n->np+8,4);n->g=calloc(n->np+8,4);n->m=calloc(n->np+8,4);n->v=calloc(n->np+8,4);
 for(int i=0;i<n->np;i++)n->w[i]=0;for(int j=0;j<NH;j++)for(int i=0;i<NI;i++)n->w[j*(NI+1)+i]=Z()*sqrt(1.0/NI);for(int j=0;j<NH;j++)for(int i=0;i<NH;i++)n->w[P1+j*(NH+1)+i]=Z()*sqrt(1.0/NH);
 for(int j=0;j<no;j++)for(int i=0;i<NH;i++)n->w[P1+P2+j*(NH+1)+i]=Z()*ls;}
static void fw(Net*n,const F*x,F*h1,F*h2,F*o){for(int j=0;j<NH;j++){F*w=n->w+j*(NI+1),s=w[NI];for(int i=0;i<NI;i++)s+=w[i]*x[i];h1[j]=tanhf(s);}
 for(int j=0;j<NH;j++){F*w=n->w+P1+j*(NH+1),s=w[NH];for(int i=0;i<NH;i++)s+=w[i]*h1[i];h2[j]=tanhf(s);}
 for(int j=0;j<n->no;j++){F*w=n->w+P1+P2+j*(NH+1),s=w[NH];for(int i=0;i<NH;i++)s+=w[i]*h2[i];o[j]=s;}}
static void bw(Net*n,const F*x,const F*h1,const F*h2,const F*d){F e2[NH]={0},e1[NH]={0};for(int j=0;j<n->no;j++){F*w=n->w+P1+P2+j*(NH+1),*g=n->g+P1+P2+j*(NH+1);for(int i=0;i<NH;i++){g[i]+=d[j]*h2[i];e2[i]+=d[j]*w[i];}g[NH]+=d[j];}
 for(int j=0;j<NH;j++){F q=e2[j]*(1-h2[j]*h2[j]);F*w=n->w+P1+j*(NH+1),*g=n->g+P1+j*(NH+1);for(int i=0;i<NH;i++){g[i]+=q*h1[i];e1[i]+=q*w[i];}g[NH]+=q;}
 for(int j=0;j<NH;j++){F q=e1[j]*(1-h1[j]*h1[j]);F*g=n->g+j*(NI+1);for(int i=0;i<NI;i++)g[i]+=q*x[i];g[NI]+=q;}}
static void adam(F*w,F*g,F*m,F*v,int n,F lr,int t){F a=lr*sqrt(1-pow(.999,t))/(1-pow(.9,t));for(int i=0;i<n;i++){m[i]=.9f*m[i]+.1f*g[i];v[i]=.999f*v[i]+.001f*g[i]*g[i];w[i]-=a*m[i]/(sqrtf(v[i])+1e-7f);g[i]=0;}}
typedef struct{double x,y,h,v,s,a0,a1,s0,prog;int seg;}Car;
static double proj(Car*c,double*lat,double*th){double best=1e9,bs=0;int k0=c->seg;for(int q=-12;q<=20;q++){int i=((k0+q)%NW+NW)%NW;double dx=cx[i+1]-cx[i],dy=cy[i+1]-cy[i],l2=dx*dx+dy*dy,u=((c->x-cx[i])*dx+(c->y-cy[i])*dy)/l2;if(u<0)u=0;if(u>1)u=1;double ex=c->x-cx[i]-u*dx,ey=c->y-cy[i]-u*dy,d=ex*ex+ey*ey;if(d<best){best=d;bs=(i+u)*LEN/NW;c->seg=i;*lat=(dx*ey-dy*ex)/sqrt(l2);*th=atan2(dy,dx);}}
 return bs;}
static void pt(double s,double*x,double*y){double f=fmod(s/LEN*NW,NW);if(f<0)f+=NW;int i=f;f-=i;*x=cx[i]+f*(cx[i+1]-cx[i]);*y=cy[i]+f*(cy[i+1]-cy[i]);}
static double wrap(double a){while(a>M_PI)a-=2*M_PI;while(a<-M_PI)a+=2*M_PI;return a;}
static void obs(Car*c,F*o){double lat,th,s=proj(c,&lat,&th),e=wrap(c->h-th);o[0]=lat*3;o[1]=sin(e)*2;o[2]=cos(e);o[3]=c->v-1.2;o[4]=c->s*3;static const double la[6]={.3,.6,1.,1.5,2.1,2.8};for(int k=0;k<6;k++){double x,y;pt(s+la[k],&x,&y);o[5+k]=2*wrap(atan2(y-c->y,x-c->x)-c->h);}o[11]=c->a1;}
static void start(Car*c,double s){memset(c,0,sizeof*c);double x,y,x2,y2;pt(s,&x,&y);pt(s+.05,&x2,&y2);c->x=x;c->y=y;c->h=atan2(y2-y,x2-x);c->seg=(int)(s/LEN*NW)%NW;c->s0=s;}
// returns 1 off track, 2 lap complete, 3 reversed
static int step(Car*c,double a0,double a1,int rm,double*r,double*dt){double b0=a0<-1?-1:a0>1?1:a0,b1=a1<-1?-1:a1>1?1:a1;double lat,th,s1=proj(c,&lat,&th);*dt=.0694+.0086*Z();if(*dt<.05)*dt=.05;if(*dt>.09)*dt=.09;double thr=2.25+1.75*b1,st=b0*M_PI/6;
 c->v+=(1-exp(-*dt/TV))*(KV*thr-c->v);c->s+=(1-exp(-*dt/TS))*(st-c->s);double w=c->v*tan(c->s)/WB;c->h+=w**dt/2;c->x+=c->v*cos(c->h)**dt;c->y+=c->v*sin(c->h)**dt;c->h+=w**dt/2;c->a0=b0;c->a1=b1;
 double s2=proj(c,&lat,&th),d=s2-s1;if(d>LEN/2)d-=LEN;if(d<-LEN/2)d+=LEN;c->prog+=d;double q=fabs(lat);*r=q<=.2*HW?1:q<=.5*HW?.5:q<=HW?.1:1e-3;if(rm==1)*r*=c->v/1.2;if(q>OFF)return 1;if(c->prog>=LEN)return 2;if(c->prog<-.6)return 3;return 0;}
#define MX 200000
static F O[MX][NI],A[MX][2],LP[MX],RW[MX],VL[MX+1],AD[MX],TG[MX];static int DN[MX],IX[MX];
int main(int c,char**v){ // track batch epochs lr beta gamma epsPerIter maxEpisodes maxSteps rewardMode vscale seed0 nseeds
 FILE*f=fopen(v[1],"r");for(int i=0;i<=NW;i++)if(fscanf(f,"%lf %lf",&cx[i],&cy[i])!=2)return 1;fclose(f);LEN=19.5498;
 int B=atoi(v[2]),K=atoi(v[3]);double lr=atof(v[4]),be=atof(v[5]),ga=atof(v[6]);int EI=atoi(v[7]);long ME=atol(v[8]),MS=atol(v[9]);int rm=atoi(v[10]);double vs=atof(v[11]);int s0=atoi(v[12]),ns=atoi(v[13]);
 for(int sd=s0;sd<s0+ns;sd++){uint64_t z=7777+sd;S[0]=sm(&z);S[1]=sm(&z);Net pi,vf;ini(&pi,2,.01);ini(&vf,1,.01);F ls[2]={-.35f,-.35f},gl[2]={0},ml[2]={0},vl[2]={0};long ep=0,tot=0;int t=0;double spos=0;
  for(int it=0;ep<ME&&tot<MS;it++){int n=0;double sth=0;int laps=0;double pg=0;int ne=0;
   for(;ne<EI&&n<MX-3000;ne++){Car q;start(&q,spos);spos=fmod(spos+.05*LEN,LEN);for(int k=0;;k++){F h1[NH],h2[NH],o[2],vv;obs(&q,O[n]);fw(&pi,O[n],h1,h2,o);fw(&vf,O[n],h1,h2,&vv);VL[n]=vv/vs;double lp=0;for(int j=0;j<2;j++){double e=Z();A[n][j]=o[j]+exp(ls[j])*e;lp+=-.5*e*e-ls[j];}LP[n]=lp;double r,dt;int d=step(&q,A[n][0],A[n][1],rm,&r,&dt);sth+=2.25+1.75*q.a1;RW[n]=r;if(k>=2500)d=4;DN[n]=d;n++;if(d){laps+=d==2;double p=q.prog/LEN;pg+=p>1?1:p<0?0:p;break;}}}
   double ad=0;for(int i=n-1;i>=0;i--){double nv=DN[i]?0:VL[i+1];if(DN[i])ad=0;double de=RW[i]+ga*nv-VL[i];ad=de+ga*.95*ad;AD[i]=ad;TG[i]=ad+VL[i];}
   double mu=0,sg=0;for(int i=0;i<n;i++)mu+=AD[i];mu/=n;for(int i=0;i<n;i++)sg+=(AD[i]-mu)*(AD[i]-mu);sg=sqrt(sg/n)+1e-8;for(int i=0;i<n;i++){AD[i]=(AD[i]-mu)/sg;IX[i]=i;}
   for(int k=0;k<K;k++){for(int i=n-1;i>0;i--){int j=U()*(i+1);int x=IX[i];IX[i]=IX[j];IX[j]=x;}
    for(int b=0;b+B<=n||b==0;b+=B){int m=n-b<B?n-b:B;t++;for(int u=0;u<m;u++){int i=IX[b+u];F h1[NH],h2[NH],o[2],vv,d[2];fw(&pi,O[i],h1,h2,o);double lp=0,e[2];for(int j=0;j<2;j++){e[j]=(A[i][j]-o[j])*exp(-ls[j]);lp+=-.5*e[j]*e[j]-ls[j];}double ra=exp(lp-LP[i]),a=AD[i];int on=!((ra>1.2&&a>0)||(ra<.8&&a<0));for(int j=0;j<2;j++){d[j]=on?-a*ra*e[j]*exp(-ls[j])/m:0;gl[j]+=(on?-a*ra*(e[j]*e[j]-1)/m:0)-be/m;}if(on)bw(&pi,O[i],h1,h2,d);
      fw(&vf,O[i],h1,h2,&vv);double q=vv-TG[i]*vs;d[0]=(q>1?1:q<-1?-1:q)/m;bw(&vf,O[i],h1,h2,d);}
     adam(pi.w,pi.g,pi.m,pi.v,pi.np,lr,t);adam(ls,gl,ml,vl,2,lr,t);adam(vf.w,vf.g,vf.m,vf.v,vf.np,lr,t);}}
   ep+=ne;tot+=n;double ec=0,et=0;int el=0;for(int k=0;k<5;k++){Car q;start(&q,0);double T=0;for(int i=0;i<2500;i++){F x[NI],h1[NH],h2[NH],o[2];obs(&q,x);fw(&pi,x,h1,h2,o);double r,dt;int d=step(&q,o[0],o[1],rm,&r,&dt);T+=dt;if(d){if(d==2){el++;et+=T;}break;}}double p=q.prog/LEN;ec+=p>1?1:p<0?0:p;}
   printf("%d %d %ld %ld %.4f %.3f %d %.3f %.3f %.3f %.3f\n",sd,it,ep,tot,pg/ne,sth/n,el,ec/5,el?et/el:-1.,exp(ls[0]),exp(ls[1]));}
  free(pi.w);free(pi.g);free(pi.m);free(pi.v);free(vf.w);free(vf.g);free(vf.m);free(vf.v);}
}