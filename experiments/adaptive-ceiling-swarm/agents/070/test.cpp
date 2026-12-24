#include <cstdint>
static bool audit=false; static uint64_t entries=0,scans=0,renders=0;
#include "/private/tmp/fatstack-swarm-070/src/Fatstack.cpp"
#include <dlfcn.h>
#include <iostream>
#include <cassert>
int main(){
void* lib=dlopen("/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib",RTLD_NOW|RTLD_LOCAL);assert(lib);
auto entry=reinterpret_cast<AEffect*(*)(audioMasterCallback)>(dlsym(lib,"VSTPluginMain"));assert(entry);
auto cb=+[](AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float)->VstIntPtr{return op==audioMasterVersion?2400:0;};
uint64_t words=0,unequal=0;int cases=0;
for(int rate:{44100,48000,96000,192000})for(int block:{1,37,128,511}){
audit=false;auto* ref=entry(cb);auto* cand=mpc::detail::createEffect(new FatstackSkin(),cb);cand->dispatcher=&fatstackSkinDispatcher;
for(auto* f:{ref,cand}){f->dispatcher(f,effSetSampleRate,0,0,nullptr,float(rate));f->dispatcher(f,effSetBlockSize,0,block,nullptr,0);f->setParameter(f,4,0);f->setParameter(f,1,.55);f->setParameter(f,2,.48);}
float x[511],y[511],al[511],ar[511],bl[511],br[511];float* in[]={x,y};float* a[]={al,ar};float* b[]={bl,br};
audit=true;
for(int k=0;k<64;++k){for(int n=0;n<block;++n){x[n]=k<8||k>56?0:float((k<32?.01:2)*std::sin((k*block+n)*.131));y[n]=-x[n];}
if(k==24||k==48)for(auto* f:{ref,cand})f->setParameter(f,2,k==24?.9f:.1f);
ref->processReplacing(ref,in,a,block);cand->processReplacing(cand,in,b,block);
for(int n=0;n<block;++n){words+=2;unequal+=std::memcmp(al+n,bl+n,4)!=0;unequal+=std::memcmp(ar+n,br+n,4)!=0;}}
audit=false;
// Exercise explicit1x immediately after an adaptive8x interval, without resetting.
cand->setParameter(cand,4,1);for(int k=0;k<4;++k)cand->processReplacing(cand,in,b,block);cand->setParameter(cand,4,0);audit=true;for(int k=0;k<4;++k)cand->processReplacing(cand,in,b,block);audit=false;
for(auto* f:{ref,cand})f->dispatcher(f,effClose,0,0,nullptr,0);++cases;}
std::cout<<"{\"cases\":"<<cases<<",\"compared_float_words\":"<<words<<",\"unequal_words\":"<<unequal<<",\"automatic_function_entries\":"<<entries<<",\"detector_scans\":"<<scans<<",\"fir_render_calls\":"<<renders<<",\"passed\":"<<((!unequal&&!scans&&!renders)?"true":"false")<<"}\n";
return unequal||scans||renders?1:0;}
