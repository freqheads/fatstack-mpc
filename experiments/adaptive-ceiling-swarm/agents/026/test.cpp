#include <cstdint>
#include <cassert>
static bool audit=false;
static uint64_t work[4]={},violations=0;
#include "/private/tmp/fatstack-swarm-026/src/Fatstack.cpp"
#include <iostream>
int main(){int cases=0;uint64_t frames=0;
for(int rate:{44100,48000,96000,192000})for(int block:{1,37,128,511})for(int inherited:{0,1}){
 audit=false;auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;
 auto* s=static_cast<FatstackSkin*>(mpc::detail::self(e));
 e->dispatcher(e,effSetSampleRate,0,0,nullptr,float(rate));e->dispatcher(e,effSetBlockSize,0,block,nullptr,0);
 s->prepare(rate,block);s->reset();float x[511]={},l[511],r[511];float* in[]={x,x};float* out[]={l,r};
 if(inherited){e->setParameter(e,4,1.f);for(int b=0;b<8;++b)e->processReplacing(e,in,out,block);}
 e->setParameter(e,4,1.f/3);audit=true;
 const int loops=rate/4/block+12;
 for(int b=0;b<loops;++b){e->processReplacing(e,in,out,block);frames+=block;}
 for(int n=0;n<block;++n)x[n]=(n&1)?-16.f:16.f;
 for(int b=0;b<4;++b){e->processReplacing(e,in,out,block);frames+=block;}
 s->reset();for(int b=0;b<4;++b){e->processReplacing(e,in,out,block);frames+=block;}
 uint64_t c[7];s->copyIslandCounters(c);assert(c[2]==0&&c[3]==0);audit=false;
 e->dispatcher(e,effClose,0,0,nullptr,0);++cases;
}
std::cout<<"{\"cases\":"<<cases<<",\"audited_host_frames\":"<<frames<<",\"render_base_frames_by_factor\":["<<work[0]<<","<<work[1]<<","<<work[2]<<","<<work[3]<<"],\"above_2x_render_calls\":"<<violations<<",\"passed\":"<<(violations?"false":"true")<<"}\n";
return violations?1:0;
}
