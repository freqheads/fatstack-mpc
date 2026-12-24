#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <iostream>
#include <cstdlib>
#include <new>
static size_t allocations=0;
void* operator new(size_t n){++allocations;if(void*p=std::malloc(n))return p;throw std::bad_alloc();}
void operator delete(void*p) noexcept{std::free(p);}
#include <cmath>
#include <cstring>
using K=dsp_lab::runtime::CmsisFirF32;
using P=dsp_lab::runtime::PolyphaseFirF32<K>;
int checks=0,fail=0;void check(bool v){++checks;if(!v){++fail;std::cerr<<"failure "<<checks<<"\n";}}
bool eq(float*a,float*b,int n){return !std::memcmp(a,b,n*sizeof(float));}
int main(){
 K empty,also;float x[128]{},a[128]{},b[128]{};check(!empty.zeroHistoryKnown());check(!empty.copySignalStateFrom(also));check(!empty.primeHistory(nullptr,0));check(!empty.projectSignalHistory(nullptr,0));check(!empty.process(nullptr,nullptr,0));
 int continued=0;
 for(unsigned m:{1,2,4,8})for(int taps:{1,3,33,65})for(int prefix:{0,1,3}){
  std::vector<float> c(taps);for(int j=0;j<taps;++j)c[j]=((j*3%11)-5)*.03125f;
  K ref,project,prime,copied,negative;for(auto*k:{&ref,&project,&prime,&copied,&negative})k->configure(c,64,m);
  check(ref.zeroHistoryKnown());
  float hist[192]{};for(int j=0;j<prefix*64;++j)hist[j]=((j*17%31)-15)*.125f;
  for(int j=0;j<prefix;++j)check(ref.process(hist+j*64,a,64));
  check(prime.primeHistory(hist,prefix*64));
  std::vector<float> suffix(taps-1,0.f);int n=std::min(taps-1,prefix*64);if(n)std::copy_n(hist+prefix*64-n,n,suffix.data()+taps-1-n);
  check(project.projectSignalHistory(suffix.data(),suffix.size()));
  check(copied.copySignalStateFrom(ref));check(copied.zeroHistoryKnown()==ref.zeroHistoryKnown());
  // Invalid calls must preserve both signal history and metadata.
  check(!copied.projectSignalHistory(nullptr,1));check(!copied.primeHistory(nullptr,1));check(!copied.process(x,b,65));
  for(int j=0;j<64;++j)x[j]=((j*13%37)-18)*.0625f;
  check(ref.process(x,a,64));for(auto*k:{&project,&prime,&copied}){check(k->process(x,b,64));check(eq(a,b,64/m));continued+=64/m;}
  for(auto*k:{&ref,&copied})k->reset();check(ref.zeroHistoryKnown());check(copied.zeroHistoryKnown());
  check(ref.process(x,a,64));check(copied.process(x,b,64));check(eq(a,b,64/m));
  // Signed-zero imports are copied, never canonicalized into shortcut output.
  std::fill(suffix.begin(),suffix.end(),-0.f);check(project.projectSignalHistory(suffix.data(),suffix.size()));check(project.zeroHistoryKnown());
  check(copied.copySignalStateFrom(project));std::fill_n(x,64,-0.f);check(project.process(x,a,64));check(copied.process(x,b,64));check(eq(a,b,64/m));
  if(taps>1){suffix[0]=NAN;check(project.projectSignalHistory(suffix.data(),suffix.size()));check(!project.zeroHistoryKnown());std::fill_n(x,64,0.f);check(project.process(x,a,64));if(taps-1<=64)check(project.zeroHistoryKnown());}
 }
 // Mismatched coefficient copy must reject without modifying active state.
 K k,l,control;k.configure({1,.5f,.25f},16);control.configure({1,.5f,.25f},16);l.configure({1,.5f,.5f},16);float h[]={.5f,-.5f};k.primeHistory(h,2);control.primeHistory(h,2);check(!k.copySignalStateFrom(l));std::fill_n(x,16,0.f);k.process(x,a,16);control.process(x,b,16);check(eq(a,b,16));
 // Allocation and zero-certificate composition after import/copy/reset/process.
 size_t before=allocations;
 k.primeHistory(h,2);control.copySignalStateFrom(k);k.reset();k.process(x,a,16);
 check(allocations==before);check(k.zeroHistoryKnown());check(!control.zeroHistoryKnown());
 // Infinity disables finite coefficient certificate even after reset.
 l.configure({INFINITY,1.f},16);check(!l.finiteCoefficients());check(l.zeroHistoryKnown());
 // A later phase coefficient differs; preflight must protect earlier phases.
 P p,q,r;p.configure({1,2,3,4,5},2,16);r.configure({1,2,3,4,5},2,16);q.configure({1,9,3,4,5},2,16);
 check(p.primeHistory(h,2));check(r.primeHistory(h,2));check(!p.copySignalStateFrom(q));check(!p.projectSignalHistory(nullptr,2));check(!p.primeHistory(nullptr,2));p.process(x,a,16);r.process(x,b,16);check(eq(a,b,32));
 P one;one.configure({1,2},2,16);check(one.projectSignalHistory(nullptr,0));
 std::cout<<"{\"contract_checks\":"<<checks<<",\"failures\":"<<fail<<",\"continuation_samples\":"<<continued<<"}\n";return fail?1:0;
}
