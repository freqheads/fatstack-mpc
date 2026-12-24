#include <cstdint>
#include <cmath>
static bool audit=false;
static int cap=8,snapshotRemaining=0,snapshotPrevious=0,snapshotMode=0;
static uint64_t work[4]={},violations=0;
#include "/private/tmp/fatstack-swarm-090/src/Fatstack.cpp"
#include <iostream>
int main(){int cases=0,activeFadeCases=0,failedFadeSetup=0;uint64_t frames=0,nonfinite=0;
for(int rate:{22050,88200})for(int block:{13,257}){
 audit=false;auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;
 auto* s=static_cast<FatstackSkin*>(mpc::detail::self(e));
 e->dispatcher(e,effSetSampleRate,0,0,nullptr,float(rate));e->dispatcher(e,effSetBlockSize,0,block,nullptr,0);
 s->prepare(rate,block);e->setParameter(e,4,1.f);s->reset();
 float x[511]={},l[511],r[511];float* in[]={x,x};float* out[]={l,r};
 bool found=false;
 // Actual automatic8->2 fade: callback stops before the512-frame fade finishes.
 for(int b=0;b<rate/4/block+20;++b){e->processReplacing(e,in,out,block);if(snapshotRemaining>0&&snapshotPrevious==3&&snapshotMode==1){found=true;break;}}
 if(found)++activeFadeCases;else ++failedFadeSetup;
 for(int n=0;n<block;++n)x[n]=n%17==0?0.5f:(n%2?0.003f:-0.003f);
 audit=true;
 for(int target:{2,1,0}){
  cap=1<<target;e->setParameter(e,4,float(target)/3.f);
  // Rapid downward4->2->1 callbacks while inherited8->2 fade was active.
  e->processReplacing(e,in,out,block);frames+=block;
  for(int n=0;n<block;++n)if(!std::isfinite(l[n])||!std::isfinite(r[n]))++nonfinite;
 }
 audit=false;e->dispatcher(e,effClose,0,0,nullptr,0);++cases;
}
std::cout<<"{\"cases\":"<<cases<<",\"confirmed_active_fade_cases\":"<<activeFadeCases<<",\"failed_fade_setup\":"<<failedFadeSetup<<",\"audited_host_frames\":"<<frames<<",\"render_base_frames_by_factor\":["<<work[0]<<","<<work[1]<<","<<work[2]<<","<<work[3]<<"],\"above_ceiling_render_calls\":"<<violations<<",\"nonfinite_output_samples\":"<<nonfinite<<",\"passed\":"<<((!violations&&!nonfinite&&!failedFadeSetup)?"true":"false")<<"}\n";
return violations||nonfinite||failedFadeSetup?1:0;
}
