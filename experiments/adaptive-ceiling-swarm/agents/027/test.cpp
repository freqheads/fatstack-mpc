#include <cstdint>
static bool audit=false,auditUnsafe=false;
static uint64_t work[4]={},violations=0,unsafeLowCalls=0,unsafeChunks=0;
#include "/private/tmp/fatstack-swarm-027/src/Fatstack.cpp"
#include <iostream>
#include <cmath>
int main(){int cases=0,lowBefore=0,nonfinite=0;uint64_t frames=0;
for(int rate:{44100,48000,96000,192000})for(int block:{1,37,128,511})for(int extra:{0,700})for(int offset:{0,1,31}){
 audit=false;auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;auto*s=static_cast<FatstackSkin*>(mpc::detail::self(e));
 e->dispatcher(e,effSetSampleRate,0,0,nullptr,float(rate));e->dispatcher(e,effSetBlockSize,0,block,nullptr,0);e->setParameter(e,4,2.f/3);s->prepare(rate,block);s->reset();
 float x[511]={},l[511],r[511];float*in[]={x,x};float*out[]={l,r};
 // Stop shortly after downshift starts, or after its fade finishes.
 int quiet=(int(rate*.25)+block-1)/block+1+(extra+block-1)/block;
 for(int b=0;b<quiet;++b)e->processReplacing(e,in,out,block);
 uint64_t counters[7];s->copyIslandCounters(counters);if(counters[1])++lowBefore;
 audit=true;int pos=offset%block;for(int n=pos;n<block;++n)x[n]=(n&1)?-16.f:16.f;
 for(int b=0;b<8;++b){e->processReplacing(e,in,out,block);frames+=block;for(int n=0;n<block;++n){if(!std::isfinite(l[n])||!std::isfinite(r[n]))++nonfinite;x[n]=(n&1)?-16.f:16.f;}}
 audit=false;e->dispatcher(e,effClose,0,0,nullptr,0);++cases;
}
bool pass=!violations&&!unsafeLowCalls&&!nonfinite&&lowBefore==cases&&unsafeChunks>0;
std::cout<<"{\"cases\":"<<cases<<",\"cases_with_low_mode_before_onset\":"<<lowBefore<<",\"audited_frames\":"<<frames<<",\"unsafe_chunks\":"<<unsafeChunks<<",\"unsafe_lower_factor_render_calls\":"<<unsafeLowCalls<<",\"above4x_render_calls\":"<<violations<<",\"nonfinite_samples\":"<<nonfinite<<",\"render_base_frames_by_factor\":["<<work[0]<<","<<work[1]<<","<<work[2]<<","<<work[3]<<"],\"passed\":"<<(pass?"true":"false")<<"}\n";return pass?0:1;
}
