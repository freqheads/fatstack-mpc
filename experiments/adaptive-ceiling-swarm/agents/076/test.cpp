#include <cstdint>
#include <cmath>
static bool audit=false,inWarm=false,inFade=false;
static int cap=8,snapshotRemaining=0,snapshotPrevious=0,snapshotMode=0;
static uint64_t work[4]{},violations=0,replayWork=0,fadeWork=0;
#include "/private/tmp/fatstack-swarm-076/src/Fatstack.cpp"
#include <iostream>
int main(){int cases=0,foundFades=0;uint64_t nonfinite=0,frames=0;
for(int rate:{8000,44100,48000,96000,192000})for(int block:{1,37,128,511}){
 audit=false;auto*e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;auto*s=static_cast<FatstackSkin*>(mpc::detail::self(e));e->dispatcher(e,effSetSampleRate,0,0,nullptr,float(rate));e->dispatcher(e,effSetBlockSize,0,block,nullptr,0);s->prepare(rate,block);s->set(4,3);s->reset();
 float x[511]{},l[511],r[511];float*in[]={x,x};float*out[]={l,r};bool found=false;
 for(int b=0;b<rate/3/block+30;++b){e->processReplacing(e,in,out,block);if(snapshotRemaining&&snapshotPrevious==3&&snapshotMode==1){found=true;break;}}foundFades+=found;
 audit=true;
 // Independent sawtooth schedule: lower during confirmed fade, then repeated promotions/drops.
 int choices[]={1,3,2,0,3,1,2,3,0,2,1,0};
 for(int cycle=0;cycle<6;++cycle)for(int j=0;j<12;++j){int choice=choices[j];cap=1<<choice;s->set(4,choice);
 for(int n=0;n<block;++n)x[n]=(cycle%2)?float(.7*std::sin((n+j*block)*.31)):0.f;
 e->processReplacing(e,in,out,block);frames+=block;for(int n=0;n<block;++n)nonfinite+=!std::isfinite(l[n])||!std::isfinite(r[n]);}
 audit=false;e->dispatcher(e,effClose,0,0,nullptr,0);++cases;
}
std::cout<<"{\"cases\":"<<cases<<",\"confirmed_initial_fades\":"<<foundFades<<",\"host_frames\":"<<frames<<",\"render_base_frames_by_factor\":["<<work[0]<<","<<work[1]<<","<<work[2]<<","<<work[3]<<"],\"replay_base_frames\":"<<replayWork<<",\"old_fade_base_frames\":"<<fadeWork<<",\"above_ceiling_render_calls\":"<<violations<<",\"nonfinite_samples\":"<<nonfinite<<"}";
return nonfinite||foundFades!=20?1:0;
}
