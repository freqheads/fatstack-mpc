#include <dsp_lab/runtime_exact_handover.hpp>
#include <dsp_lab/runtime_delay.hpp>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
using namespace dsp_lab::runtime;
int main(){
 std::uint64_t checks=0,failures=0,accepted=0,rejected=0,hiddenEqual=0,hiddenLater=0;
 auto check=[&](bool b){++checks;if(!b)++failures;};
 ExactHandoverSentinel gate;
 for(std::uint64_t n=0;n<2000;++n){
  std::array<float,16>a{},b{};std::array<float,2>x{},y{};
  for(int j=0;j<16;++j)a[j]=b[j]=float(int((n*37+j*19)%1001)-500)*.001f;
  x={a[3],a[9]};y=x;
  HandoverStamp s{n/127+1,n,77,88,48000,8,std::uint32_t(n%8)},t=s;
  auto observe=[&](bool complete=true){bool r=gate.observe(s,t,a.data(),b.data(),a.size(),x.data(),y.data(),x.size(),complete);if(r)++accepted;else++rejected;return r;};
  check(observe());check(gate.consume(s));check(!gate.consume(s));
  check(observe());auto future=s;++future.frame;check(!gate.consume(future));check(!gate.consume(s));
  check(observe());gate.reset();check(!gate.consume(s));
  t.phase=(s.phase+1)%8;check(!observe());t=s;
  ++t.epoch;check(!observe());t=s;
  ++t.plan;check(!observe());t=s;
  ++t.layout;check(!observe());t=s;
  t.factor=4;t.phase%=4;check(!observe());t=s;
  t.sampleRate=44100;check(!observe());t=s;
  check(!observe(false));
  b[7]=std::nextafter(a[7],std::numeric_limits<float>::infinity());check(!observe());b=a;
  y[1]=std::nextafter(x[1],std::numeric_limits<float>::infinity());check(!observe());y=x;
  a[0]=0.f;b[0]=-0.f;check(!observe());b[0]=a[0];
  a[2]=b[2]=std::numeric_limits<float>::quiet_NaN();check(!observe());a[2]=b[2]=0;
  x[0]=y[0]=std::numeric_limits<float>::infinity();check(!observe());x[0]=y[0]=0;
  check(!gate.observe(s,t,nullptr,b.data(),b.size(),x.data(),y.data(),2,true));
 }
 // Existing shared delay: equal current outputs do not expose later divergence.
 std::array<float,8> da{},db{};da[3]=1.f;
 HandoverStamp s{1,0,12,8,48000,1,0};std::array<float,2>o{};
 check(!gate.observe(s,s,da.data(),db.data(),8,o.data(),o.data(),2,true));
 for(std::size_t i=0;i<8;++i){float a=exchangeDelay(da,i,0.f),b=exchangeDelay(db,i,0.f);if(a==b)++hiddenEqual;else++hiddenLater;}
 check(hiddenEqual==7);check(hiddenLater==1);
 HandoverStamp bad=s;bad.epoch=0;check(!gate.observe(bad,bad,da.data(),db.data(),8,o.data(),o.data(),2,true));
 check(!gate.observe(s,s,da.data(),db.data(),0,o.data(),o.data(),2,true));
 std::printf("{\"checks\":%llu,\"failures\":%llu,\"accepted\":%llu,\"rejected\":%llu,\"hidden_equal_outputs\":%llu,\"hidden_later_divergence\":%llu}\n",(unsigned long long)checks,(unsigned long long)failures,(unsigned long long)accepted,(unsigned long long)rejected,(unsigned long long)hiddenEqual,(unsigned long long)hiddenLater);
 std::fprintf(stderr,"checks=%llu failures=%llu accepted=%llu rejected=%llu hidden_equal=%llu hidden_later=%llu\n",(unsigned long long)checks,(unsigned long long)failures,(unsigned long long)accepted,(unsigned long long)rejected,(unsigned long long)hiddenEqual,(unsigned long long)hiddenLater);
 return failures?1:0;
}
