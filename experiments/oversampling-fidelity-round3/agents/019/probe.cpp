#include "/private/tmp/fatstack-r3-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp"
extern "C" void process(const float* h,int taps,const float* x,int n,int block,float* y){
 dsp_lab::runtime::FirF32 f;f.configure(std::vector<float>(h,h+taps),block);
 for(int i=0;i<n;i+=block)f.process(x+i,y+i,std::min(block,n-i));
}
