#include "src/Fatstack.cpp"
#include <fstream>
#include <iostream>
#include <iomanip>
int main(int argc,char**argv){
 std::ifstream in(argv[1],std::ios::binary); std::ofstream out(argv[2],std::ios::binary),trace(argv[3]);
 trace<<std::setprecision(17);
 const int N=18037;std::vector<double> l(N),r(N);std::vector<float> k(N);in.read((char*)l.data(),N*8);in.read((char*)r.data(),N*8);in.read((char*)k.data(),N*4);
 trace<<"factor,frame,linear,left_only,mid_only,left_abs,right_abs,knee,route,remaining,bound,request\n";
 for(int factor:{2,4,8}){
  FatstackLimiterIsland a,b,det,ld,md;a.prepare(1,48000);b.prepare(1,48000);det.prepare(1,48000);ld.prepare(1,48000);md.prepare(1,48000);int route=factor==2?1:factor==4?2:3;
  a.reset(route);b.reset(route);det.reset(route);ld.reset(route);md.reset(route);
  auto taps=fatstackGuardband::taps(factor);for(auto&t:taps)t=double(float(t*factor));std::vector<float> tf(taps.begin(),taps.end());
  dsp_lab::runtime::PolyphaseFirF32<dsp_lab::runtime::CmsisFirF32> up[2];for(auto&u:up)u.configure(tf,factor,1);
  for(int n=0;n<N;++n){
   auto d=det.observeFrame(l[n],r[n],k[n]);auto dl=ld.observeFrame(l[n],l[n],k[n]);double mid=(l[n]+r[n])*.5;auto dm=md.observeFrame(mid,mid,k[n]);
   float hi[2][8]{};for(int c=0;c<2;++c){float x=float(c?r[n]:l[n]);up[c].process(&x,hi[c],1);}
   double rat[2]{};for(int p=0;p<factor;++p){float ka=n>=16?k[n-16]:.9f,kb=n>=15?k[n-15]:.9f;float knee=float(double(ka)+(double(kb)-ka)*double(p)/factor);for(int c=0;c<2;++c)rat[c]=std::max(rat[c],double(std::abs(hi[c][p]))/knee);}
   float legacy=0;double gain=1;a.begin(route);b.begin(route);b.safeFrames=0;
   a.capture(&l[n],&r[n],&k[n],&legacy,&legacy,&gain,true,false,1);b.capture(&l[n],&r[n],&k[n],&legacy,&legacy,&gain,true,false,1);
   for(auto*q:{&a,&b})for(int c=0;c<2;++c)out.write((char*)&q->output[c][0],4);
   trace<<factor<<','<<n<<','<<d.linear<<','<<dl.linear<<','<<dm.linear<<','<<rat[0]<<','<<rat[1]<<','<<k[n]<<','<<a.mode<<','<<a.remaining<<','<<det.interpolationBound<<','<<d.request<<'\n';
  }
 }
}
