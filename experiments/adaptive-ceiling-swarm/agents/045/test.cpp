#define FATSTACK_FIR_BACKEND 0
#define FATSTACK_ISLAND_AUTO 1
#include "DynamicsMath.h"
#include "LimiterIsland.h"
#include <cstdio>
#include <iostream>
int main(){int cases=0,fail=0;std::uint64_t frames=0,up=0,replay=0;
for(int ceiling:{2,3})for(int block:{1,37,64})for(int paused:{0,1}){
 FatstackLimiterIsland island;island.prepare(64,48000);island.reset(ceiling);
 double l[64]{},r[64]{},gain[64];float knee[64],legacy[64]{},ol[64],orr[64];float* out[]={ol,orr};
 std::fill(gain,gain+64,1.);std::fill(knee,knee+64,.9f);
 auto capture=[&](int n){island.begin(ceiling);island.capture(l,r,knee,legacy,legacy,gain,true,false,n);island.copy(out,n);std::fwrite(ol,sizeof(float),n,stdout);std::fwrite(orr,sizeof(float),n,stdout);frames+=n;};
 for(int at=0;at<96000;at+=block)capture(std::min(block,96000-at));
 if(island.selectedMode()!=1)++fail;
 if(paused){ // Host suspension: no process/capture calls; controls change at wake.
  for(int n=0;n<64;++n)knee[n]=.025f;
 }
 for(int n=0;n<64;++n){l[n]=(n&1)?-8.:8.;r[n]=-l[n];}
 capture(block);if(island.selectedMode()!=ceiling)++fail;
 for(int b=0;b<8;++b)capture(block);
 // A second stop occurs after fresh hot history; silence resumes without reset.
 std::fill(l,l+64,0.);std::fill(r,r+64,0.);
 for(int b=0;b<10;++b)capture(block);
 uint64_t counts[7];island.counters(counts);up+=counts[6];replay+=counts[5];++cases;
}
std::cerr<<"{\"cases\":"<<cases<<",\"host_frames\":"<<frames<<",\"state_failures\":"<<fail<<",\"safety_upshifts\":"<<up<<",\"replay_frames\":"<<replay<<"}\n";return fail?1:0;
}
