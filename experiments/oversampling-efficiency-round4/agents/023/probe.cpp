#include <dsp_lab/runtime_finite_triplet_mask.hpp>
#include <dsp_lab/runtime_monotonic_window.hpp>
#include <array>
#include <cstdio>
#include <cmath>
#include <limits>
#include <algorithm>
#include <cstdint>
struct Detector{
 dsp_lab::runtime::MonotonicWindow<double,81> p;
 dsp_lab::runtime::MonotonicWindow<float,81,std::less_equal<float>> k;
 bool step(double l,double r,float knee,bool finite){
  double peak=p.push(std::max(std::abs(l),std::abs(r)));
  float low=std::min(1.f,k.push(knee));
  return finite&&peak*2.3046439200825262<double(low)*.98;
 }
};
int main(){
 dsp_lab::runtime::FiniteTripletMask<64> mask;Detector a,b;
 std::array<double,64> l{},r{};std::array<float,64> k{};
 std::uint64_t frames=0,errors=0,maskChecks=0,decisions=0,rejections=0,negative=0,pendingMax=0,resets=0,nonfinite=0,checks=0;
 while(frames<131072){
  const int schedule[3]={1,37,64};std::size_t count=std::min<std::uint64_t>(schedule[(frames/37)%3],131072-frames);auto token=frames+1;
  for(std::size_t i=0;i<count;++i){auto n=frames+i;l[i]=(int(n%17)-8)*.0003;r[i]=(int(n%23)-11)*.0002;k[i]=.9f;
   if(n%4096>=3600){l[i]*=900;r[i]*=800;k[i]=.2f;}
   if(n%257==7)r[i]=std::numeric_limits<double>::quiet_NaN();
   if(n%991==9)l[i]=std::numeric_limits<double>::infinity();
   if(n%1237==11)k[i]=std::numeric_limits<float>::quiet_NaN();
   if(n%1291==13)k[i]=-std::numeric_limits<float>::infinity();
   if(n%199==17){l[i]=-0.;r[i]=std::numeric_limits<double>::denorm_min();k[i]=std::numeric_limits<float>::denorm_min();}
   if(n%512==0){l[i]=r[i]=0.;k[i]=.9f;}
  }
  if(frames%8192<64){a={};b={};mask.reset();++resets;}
  if(!mask.classify(l.data(),r.data(),k.data(),count,token))++errors;
  bool out=true;if(!mask.lookup(count,token,out)&&out)++rejections;else ++errors;
  if(!mask.lookup(0,token+1,out)&&out)++rejections;else ++errors;
  // Observe ahead of history commitment, never rebuild queues from committed history.
  pendingMax=std::max(pendingMax,std::uint64_t(count));
  for(std::size_t i=0;i<count;++i){
   bool finite=false;bool direct=std::isfinite(l[i])&&std::isfinite(r[i])&&std::isfinite(k[i]);
   if(!mask.lookup(i,token,finite)||finite!=direct)++errors;++maskChecks;
   bool second=false;if(!mask.lookup(i,token,second)||second!=direct)++errors;++maskChecks;
   if(!direct)++nonfinite;
   bool ra=a.step(l[i],r[i],k[i],direct),rb=b.step(l[i],r[i],k[i],finite);if(ra!=rb)++errors;++decisions;
   if(!std::isfinite(r[i])&&std::isfinite(l[i])&&std::isfinite(k[i]))++negative;
   ++checks;
  }
  frames+=count;
 }
 bool sentinel=true;mask.reset();if(!mask.lookup(0,131073,sentinel)&&sentinel)++rejections;else++errors;
 if(!mask.classify(l.data(),r.data(),k.data(),65,0))++rejections;else++errors;
 if(!mask.classify(nullptr,r.data(),k.data(),1,0))++rejections;else++errors;
 char text[1024];std::snprintf(text,sizeof(text),"{\"frames\":%llu,\"decision_checks\":%llu,\"mask_lookups\":%llu,\"errors\":%llu,\"stale_bounds_rejections\":%llu,\"ignore_right_finite_negative_differences\":%llu,\"max_pending\":%llu,\"resets\":%llu,\"nonfinite_triplets\":%llu,\"classification_calls\":%llu,\"two_consumer_direct_calls\":%llu}\n",(unsigned long long)frames,(unsigned long long)decisions,(unsigned long long)maskChecks,(unsigned long long)errors,(unsigned long long)rejections,(unsigned long long)negative,(unsigned long long)pendingMax,(unsigned long long)resets,(unsigned long long)nonfinite,(unsigned long long)(frames*3),(unsigned long long)(frames*6));
 std::fputs(text,stdout);std::fputs(text,stderr);return errors||negative==0;
}
