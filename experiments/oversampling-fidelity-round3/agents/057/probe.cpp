#include <cstdlib>
#include <new>
static size_t allocations=0;static bool track=false;
void* operator new(size_t n){if(track)++allocations;if(auto*p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void* operator new[](size_t n){return ::operator new(n);}void operator delete(void*p)noexcept{std::free(p);}void operator delete[](void*p)noexcept{std::free(p);}
#include "SOURCE"
#include <iostream>
#include <fstream>
struct Buffer{float x[4098];};
int main(int argc,char**argv){double rate=std::atof(argv[1]);int initial=std::atoi(argv[2]);bool notify=std::atoi(argv[3]);auto cb=+[](AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float)->VstIntPtr{return op==audioMasterVersion?2400:0;};auto*fx=mpc::detail::createEffect(new FatstackSkin(),cb);fx->dispatcher=&fatstackSkinDispatcher;auto*p=static_cast<FatstackSkin*>(mpc::detail::self(fx));fx->dispatcher(fx,effSetSampleRate,0,0,nullptr,rate);fx->dispatcher(fx,effSetBlockSize,0,initial,nullptr,0);fx->dispatcher(fx,effMainsChanged,0,1,nullptr,0);fx->setParameter(fx,1,.77f);fx->setParameter(fx,2,.5f);fx->setParameter(fx,4,1.f);fx->setParameter(fx,5,0.f);fx->setParameter(fx,6,1.f);
std::ofstream raw(argv[4],std::ios::binary);size_t totalAlloc=0,guards=0,nonfinite=0,checks=0;double resetDifference=0;float first[2][8192]{};size_t words=0;const int seq[]={1,37,128,511,4096,37,1,511,128,13};
for(int pass=0;pass<2;++pass){p->reset();int frame=0;size_t at=0;for(int n:seq){if(notify)fx->dispatcher(fx,effSetBlockSize,0,n,nullptr,0);Buffer il,ir,ol,orr;for(auto*b:{&il,&ir,&ol,&orr})for(auto&v:b->x)v=12345.25f;for(int j=0;j<n;++j){int t=frame+j;il.x[j+1]=t<5000?float((t%137==0?3.:.2)*std::sin(.713*t)):0;ir.x[j+1]=t<5000?float(-.37*std::cos(.137*t)):0;}float*in[]={il.x+1,ir.x+1};float*out[]={ol.x+1,orr.x+1};allocations=0;track=true;fx->processReplacing(fx,in,out,n);track=false;totalAlloc+=allocations;for(auto*b:{&il,&ir,&ol,&orr})guards+=(b->x[0]!=12345.25f)+(b->x[n+1]!=12345.25f);for(int j=0;j<n;++j)for(int c=0;c<2;++c){float v=out[c][j];nonfinite+=!std::isfinite(v);if(pass==0)first[c][at+j]=v;else resetDifference=std::max(resetDifference,std::abs(double(v)-first[c][at+j]));raw.write((char*)&v,4);++words;}frame+=n;at+=n;++checks;}}
std::cout<<"{\"callbacks\":"<<checks<<",\"allocation_calls\":"<<totalAlloc<<",\"guard_failures\":"<<guards<<",\"nonfinite\":"<<nonfinite<<",\"reset_max_abs\":"<<resetDifference<<",\"parameters\":"<<p->numParams()<<",\"reported_delay\":"<<fx->initialDelay<<",\"output_words\":"<<words<<"}";fx->dispatcher(fx,effClose,0,0,nullptr,0);}
