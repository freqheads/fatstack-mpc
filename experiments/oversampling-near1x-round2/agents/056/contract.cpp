#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <cstdio>
#include <cstring>
#include <cassert>
using K=dsp_lab::runtime::CmsisFirF32;
int main(){int checks=0,bad=0,tail=0;for(int stride:{1,2,4,8})for(int taps:{33,65,257}){std::vector<float>b(taps);for(int n=0;n<taps;n++)b[n]=float(n%9-4)/64;K a,z;a.configure(b,128,stride);z.configure(b,128,stride);for(int q=0;q<100;q++){int count=(q%3+1)*stride;float x[128]={},p[128],r[128];if(q==10||q==60)x[0]=.75f;if(q==30)x[count-1]=0x1p-140f;if(q%7==0)for(int n=0;n<count;n++)x[n]=-0.f;a.processOrdinary(x,p,count);z.process(x,r,count);bad+=memcmp(p,r,count/stride*4)!=0;bool current=true;for(int n=0;n<count;n++)if(x[n]!=0)current=false;if(current)for(int n=0;n<count/stride;n++)if(p[n]!=0){tail++;break;}checks++;if(q==49){a.reset();z.reset();}}}printf("{\"checks\":%d,\"unequal_blocks\":%d,\"elision_hits\":%zu,\"current_only_tail_counterexamples\":%d}\n",checks,bad,K::zeroHits,tail);assert(!bad);assert(K::zeroHits>0);assert(tail>0);}
