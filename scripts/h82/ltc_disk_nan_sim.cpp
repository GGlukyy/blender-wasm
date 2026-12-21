#include <cmath>
#include <cstdio>
#include <cfloat>
#include <cstdint>
#include <cstring>
#include <algorithm>
template<class T> struct v3{T x,y,z;};
template<class T> v3<T> operator+(v3<T>a,v3<T>b){return{a.x+b.x,a.y+b.y,a.z+b.z};}
template<class T> v3<T> operator-(v3<T>a,v3<T>b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
template<class T> v3<T> operator*(v3<T>a,T s){return{a.x*s,a.y*s,a.z*s};}
template<class T> T dot(v3<T>a,v3<T>b){return a.x*b.x+a.y*b.y+a.z*b.z;}
template<class T> v3<T> cross(v3<T>a,v3<T>b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
template<class T> T isq(T x){return T(1)/std::sqrt(x);}
template<class T> v3<T> norm(v3<T>a){return a*isq(dot(a,a));}
template<class T> struct M{v3<T> r0,r1,r2; v3<T> mul(v3<T>v)const{return{dot(r0,v),dot(r1,v),dot(r2,v)};}};
// stage flags
struct Dbg{int neg_u=0,neg_det=0,neg_ca=0,neg_cd=0,neg_L1=0,neg_L2=0;};
template<class T> T disk(v3<T>*v,const M<T>&Mi,T*azo,Dbg&g){
  v3<T>C=(v[0]+v[2])*T(.5),V1=(v[1]-v[2])*T(.5),V2=(v[1]-v[0])*T(.5);
  C=Mi.mul(C);V1=Mi.mul(V1);V2=Mi.mul(V2);
  T d11=dot(V1,V1),d22=dot(V2,V2),d12=dot(V1,V2),a,ib;
  if(std::fabs(d12)/std::sqrt(d11*d22)>T(0.0007)){
    T tr=d11+d22,det=-d12*d12+d11*d22; if(det<0)g.neg_det++;
    det=std::sqrt(det); T q=tr-T(2)*det; if(q<0)g.neg_u++;
    T u=T(.5)*std::sqrt(q),w=T(.5)*std::sqrt(tr+T(2)*det);
    T mx=u+w,mn=u-w;mx*=mx;mn*=mn; v3<T>A,B;
    if(d11>d22){A=V1*d12+V2*(mx-d11);B=V1*d12+V2*(mn-d11);}else{A=V2*d12+V1*(mx-d22);B=V2*d12+V1*(mn-d22);}
    a=T(1)/mx;ib=mn;V1=norm(A);V2=norm(B);
  }else{a=T(1)/d11;ib=d22;V1=V1*std::sqrt(a);V2=V2*isq(ib);}
  v3<T>V3=norm(cross(V1,V2)); if(dot(C,V3)<0)V3=V3*T(-1);
  T L=dot(V3,C),iL=T(1)/L,x0=dot(V1,C)*iL,y0=dot(V2,C)*iL,ab=a*ib; ib*=iL*iL; T t=T(1)+x0*x0;
  T c0=ab*ib,c1=ab*(t+y0*y0)-c0-ib,c2=ib-ab*t-(T(1)+y0*y0);
  // cubic: coefs=(c0,c1,c2,1)
  T D=c0,CC=c1/T(3),B=c2/T(3),A=1;
  T dx=-B*B+CC, dy=-CC*B+D, dz=B*D-CC*CC;
  T disc=T(4)*dx*dz-dy*dy; T sd=std::sqrt(std::min(std::max(disc,T(0)),T(FLT_MAX)));
  const T k=T(2.0/3.0*M_PI);
  T Da=T(-2)*B*dx+dy,th=std::atan2(sd,-Da)/T(3); if(-dx<0)g.neg_ca++; T s=T(2)*std::sqrt(-dx),x1=s*std::cos(th),x3=s*std::cos(th+k);
  T xl=(x1+x3>T(2)*B)?x1:x3; T lx=xl-B,ly=A;
  T Dd=-D*dy+T(2)*CC*dz; th=std::atan2(D*sd,-Dd)/T(3); if(-dz<0)g.neg_cd++; s=T(2)*std::sqrt(-dz);x1=s*std::cos(th);x3=s*std::cos(th+k);
  T xs=(x1+x3<T(2)*CC)?x1:x3; T sx=-D,sy=xs+CC;
  T E=ly*sy,F=-lx*sy-ly*sx,G=lx*sx; T mx=CC*F-B*G,my=-B*F+CC*E;
  T e1=sx/sy,e2=mx/my,e3=lx/ly;
  if(e1<e2&&e1<e3)std::swap(e1,e2); else if(e3<e1&&e3<e2)std::swap(e2,e3);
  if(-e3/e2<0)g.neg_L1++; if(-e1/e2<0)g.neg_L2++;
  T L1=isq(-e3/e2),L2=isq(-e1/e2);
  v3<T>av={ab*x0/(ab-e2),y0/(T(1)-e2),T(1)}; av=norm(V1*av.x+V2*av.y+V3*av.z); *azo=av.z;
  return L1*L2*isq((T(1)+L1*L1)*(T(1)+L2*L2));
}
static bool bad(float f){uint32_t u;memcpy(&u,&f,4);return (u&0x7fffffff)>=0x7f800000;}
template<class T> void setup(double px,double py,v3<double>N,v3<double>Lp,double rad,bool sun,double m11,double m22,double m13,double m31,v3<double>cam,v3<double>P,T*ff,T*az,Dbg&g){
  v3<T>Pp={(T)P.x,(T)P.y,(T)P.z},LP={(T)Lp.x,(T)Lp.y,(T)Lp.z};
  v3<T>Lv; T dist; if(sun){Lv=norm(LP);dist=1;}else{Lv=LP-Pp;dist=std::sqrt(dot(Lv,Lv));Lv=Lv*(T(1)/dist);}
  T sz; if(sun)sz=(T)rad; else {T q=(T)rad/dist; sz=(T)rad*isq(std::max(T(1e-8),T(1)-q*q));}
  // make_orthonormal_basis (Duff)
  T sg=Lv.z>=0?T(1):T(-1),aa=T(-1)/(sg+Lv.z),bb=Lv.x*Lv.y*aa; v3<T>X={T(1)+sg*Lv.x*Lv.x*aa,sg*bb,-sg*Lv.x},Y={bb,sg+Lv.y*Lv.y*aa,-Lv.y};
  v3<T>v[3]; v[0]=X*(-sz)+Y*(-sz); v[1]=X*sz+Y*(-sz); v[2]=v[0]*T(-1); for(int i=0;i<3;i++)v[i]=v[i]+Lv*dist;
  v3<T>n={(T)N.x,(T)N.y,(T)N.z}; v3<T>V=norm(v3<T>{(T)cam.x,(T)cam.y,(T)cam.z}-Pp); v3<T>T1=norm(V-n*dot(V,n)),T2=cross(n,T1);
  M<T> R; R.r0=T1*(T)m11+n*(T)m31; R.r1=T2*(T)m22; R.r2=T1*(T)m13+n;
  *ff=disk<T>(v,R,az,g);
}
int main(){
  struct Sc{const char*n;v3<double>L;double r;bool sun;} sc[]={{"point r=0.1 (default light)",{4.076,1.005,5.904},.1,false},{"sun 0.0095 (sky disc)",{.3,.2,.05},.00476,true},{"sun 0.05",{.4,-.5,.7},.05,true},{"sun 0.3 (HDRI)",{.4,-.5,.7},.3,true}};
  struct Mt{const char*n;double a,b,c,d;} mt[]={{"diffuse",1,1,0,0},{"spec r.5",2.2,2.3,-.9,.35},{"spec r.8",1.35,1.4,-.35,.2}};
  v3<double>N={1,0,0},cam={7.36,-3,3};
  const int W=1000;
  for(auto&s:sc)for(auto&m:mt){int nan=0,off=0;Dbg g,gd;
    for(int j=0;j<W;j++)for(int i=0;i<W;i++){v3<double>P={1,-1+2*(i+.5)/W,-1+2*(j+.5)/W};float f,z;double fd,zd;
      setup<float>(0,0,N,s.L,s.r,s.sun,m.a,m.b,m.c,m.d,cam,P,&f,&z,g);setup<double>(0,0,N,s.L,s.r,s.sun,m.a,m.b,m.c,m.d,cam,P,&fd,&zd,gd);
      if(bad(f)||bad(z))nan++;else if(!(std::fabs(f-fd)<=.1*std::fabs(fd)))off++;}
    printf("%-28s %-9s NaN/inf %7d ppm  >10%%off %7d ppm | neg: u %d det %d Ca %d Cd %d L1 %d L2 %d (double %d)\n",s.n,m.n,nan,off,g.neg_u,g.neg_det,g.neg_ca,g.neg_cd,g.neg_L1,g.neg_L2,gd.neg_u+gd.neg_ca+gd.neg_cd+gd.neg_L1+gd.neg_L2);}
}
