#define FATSTACK_FIR_BACKEND 0
#define FATSTACK_ISLAND_AUTO 1
#include "DynamicsMath.h"
#include "Baseline.h"
#include "NoActive.h"
#include "SkipOffHistory.h"
#include <cstring>
#include <iostream>
int main(){
unsigned long long words=0,sameErrors=0,skipErrors=0,offFrames=0,replay=0;int cases=0;
for(double rate:{8000.,44100.,48000.,96000.,192000.})for(int block:{1,37,64})for(int target:{1,2,3}){
 Baseline a;NoActive b;SkipOffHistory c;
 a.prepare(64,rate);b.prepare(64,rate);c.prepare(64,rate);
 double l[64],r[64],g[64];float knee[64],legacyL[64],legacyR[64];
 float al[64],ar[64],bl[64],br[64],cl[64],cr[64];float* ao[]={al,ar};float* bo[]={bl,br};float* co[]={cl,cr};
 int cursor=0;
 for(int chunk=0;chunk<320;++chunk){
  int cap=chunk<160?0:target;
  for(int n=0;n<block;++n){double t=cursor+n;l[n]=1.8*std::sin(t*.187)+.1;r[n]=-l[n]*.83;g[n]=1.;knee[n]=float(.55+.1*std::sin(t*.013));legacyL[n]=fatstackDynamics::softClip(float(l[n]),knee[n]);legacyR[n]=fatstackDynamics::softClip(float(r[n]),knee[n]);}
  a.begin(cap);b.begin(cap);c.begin(cap);
  a.capture(l,r,knee,legacyL,legacyR,g,true,false,block);b.capture(l,r,knee,legacyL,legacyR,g,true,false,block);c.capture(l,r,knee,legacyL,legacyR,g,true,false,block);
  a.copy(ao,block);b.copy(bo,block);c.copy(co,block);
  for(int n=0;n<block;++n)for(int ch=0;ch<2;++ch){++words;sameErrors+=std::memcmp(ao[ch]+n,bo[ch]+n,4)!=0;if(cap)skipErrors+=std::memcmp(ao[ch]+n,co[ch]+n,4)!=0;}
  if(!cap)offFrames+=block;cursor+=block;
 }
 uint64_t stats[7];a.counters(stats);replay+=stats[5];++cases;
}
std::cout<<"{\"cases\":"<<cases<<",\"compared_words\":"<<words<<",\"off_history_frame_writes\":"<<offFrames<<",\"logical_off_scalar_assignments_per_frame\":8,\"no_active_unequal_words\":"<<sameErrors<<",\"skip_off_post_switch_unequal_words\":"<<skipErrors<<",\"baseline_replay_frames\":"<<replay<<"}\n";
return sameErrors||!skipErrors;
}
