#include <dsp_lab/runtime_bounded_sparse_composition.hpp>
#include <cassert>
#include <iostream>
#include <limits>
using namespace dsp_lab::runtime;
unsigned checks=0;
void ck(bool b){assert(b);++checks;}
template<class F>void rejects(F f){bool caught=false;try{f();}catch(const std::invalid_argument&){caught=true;}ck(caught);}
int main(){
for(auto taps:{size_t(0),size_t(65536)})rejects([&]{fir32_detail::stateSize(taps,64,1);});
for(auto count:{size_t(0),size_t(UINT32_MAX)+1})rejects([&]{fir32_detail::stateSize(3,count,1);});
for(auto stride:{0u,256u,3u})rejects([&]{fir32_detail::stateSize(3,64,stride);});
ck(fir32_detail::stateSize(65535,UINT32_MAX,1)==size_t(UINT32_MAX)+65534);
for(unsigned factor:{1u,2u,4u,8u})for(unsigned taps:{1u,3u,7u,17u,67u}){
 CmsisFirF32 a,b;std::vector<float> c(taps,.125f),in(128,.5f),out(128,-19);
 ck(!a.process(nullptr,nullptr,0));a.configure(c,64,factor);b.configure(c,64,factor);
 ck(a.process(nullptr,nullptr,0));ck(!a.process(nullptr,out.data(),factor));ck(!a.process(in.data(),nullptr,factor));ck(!a.process(in.data(),out.data(),64+factor));
 if(factor>1)ck(!a.process(in.data(),out.data(),factor-1));
 ck(out[0]==-19);ck(a.process(in.data(),out.data(),64));ck(b.copySignalStateFrom(a));
 a.reserve(128);ck(!a.copySignalStateFrom(b));b.reserve(128);ck(b.copySignalStateFrom(a));
 ck(a.process(in.data(),out.data(),128));a.reset();ck(a.process(in.data(),out.data(),factor));
}
SparseEventDecimator s,t;s.configure({1,2,3},4);t.configure({1,2,3},2);ck(!s.copySignalStateFrom(t));rejects([&]{s.configure({1},0);});
BoundedSparseComposition a,b;rejects([&]{a.configure({1},{1},0,1);});rejects([&]{a.configure({1},{1},2,2);});a.configure({1},{1},4,1);b.configure({1},{1},2,1);ck(!a.copySignalStateFrom(b));
std::cout<<"checks="<<checks<<" passed\n";
}
