#include <cstdint>
static bool audit=false;
static uint64_t work[4]={},legacyFrames=0,commonFrames=0;
#include "/private/tmp/fatstack-swarm-083/src/Fatstack.cpp"
#include <iostream>
int main(){int cases=0,fail=0;uint64_t frames=0;
for(int rate:{44100,48000,96000,192000})for(int block:{1,37,128,511}){
 audit=false;auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;
 auto* s=static_cast<FatstackSkin*>(mpc::detail::self(e));
 e->dispatcher(e,effSetSampleRate,0,0,nullptr,float(rate));e->dispatcher(e,effSetBlockSize,0,block,nullptr,0);s->prepare(rate,block);s->reset();e->setParameter(e,4,1.f);
 float x[511]={},l[511],r[511];for(int n=0;n<block;++n)x[n]=(n&1)?-.0001f:.0001f;float* in[]={x,x};float* out[]={l,r};
 for(int b=0;b<rate/block/3+1024;++b)e->processReplacing(e,in,out,block);
 audit=true;for(int b=0;b<32;++b){e->processReplacing(e,in,out,block);frames+=block;}audit=false;e->dispatcher(e,effClose,0,0,nullptr,0);++cases;
}
bool pass=work[2]==0&&work[3]==0&&work[0]+work[1]==frames&&commonFrames==frames&&legacyFrames==0;
std::cout<<"{\"cases\":"<<cases<<",\"audited_host_frames\":"<<frames<<",\"render_base_frames_fused_2x_4x_8x\":["<<work[0]<<","<<work[1]<<","<<work[2]<<","<<work[3]<<"],\"legacy_core_frames\":"<<legacyFrames<<",\"common_core_frames\":"<<commonFrames<<",\"passed\":"<<(pass?"true":"false")<<"}\n";return 0;}
