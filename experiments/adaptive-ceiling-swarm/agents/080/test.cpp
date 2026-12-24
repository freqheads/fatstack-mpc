#define FATSTACK_FIR_BACKEND 0
#define FATSTACK_ISLAND_AUTO 1
#include "DynamicsMath.h"
#include "Baseline.h"
#include "Replay.h"
#include "Cached.h"
#include <iostream>
#include <cstring>
#include <cassert>
int main(){
 unsigned long long words=0,mismatch=0,routeMismatch=0,cachedWords=0,cachedRoutes=0,hist=0,cur=0,rhist=0,rcur=0,chist=0,ccur=0,calls=0;
 for(int block:{1,16,37,64}){
 Baseline a;Replay b;Cached c;for(auto* dummy:{&a}){(void)dummy;}a.prepare(block,8000);b.prepare(block,8000);c.prepare(block,8000);a.reset(3);b.reset(3);c.reset(3);
 for(int pos=0;pos<8192;pos+=block){int n=std::min(block,8192-pos);double l[64]{},r[64]{},g[64];float k[64],legacy[64]{},al[64],ar[64],bl[64],br[64],cl[64],cr[64];
 for(int i=0;i<n;++i){int t=pos+i;l[i]=(t>3800&&t<4000)?2.:.01*std::sin(.1*t);r[i]=-.37*l[i];g[i]=1;k[i]=.9f;}
 a.begin(3);b.begin(3);c.begin(3);a.capture(l,r,k,legacy,legacy,g,true,false,n);b.suppliedLinear=a.lastLinear;b.capture(l,r,k,legacy,legacy,g,true,false,n);c.capture(l,r,k,legacy,legacy,g,true,false,n);
 float* ao[]={al,ar};float* bo[]={bl,br};float* co[]={cl,cr};a.copy(ao,n);b.copy(bo,n);c.copy(co,n);
 for(int ch=0;ch<2;++ch)for(int i=0;i<n;++i){++words;mismatch+=std::memcmp(&ao[ch][i],&bo[ch][i],4)!=0;cachedWords+=std::memcmp(&ao[ch][i],&co[ch][i],4)!=0;}
 std::uint64_t ac[7],bc[7],cc[7];a.counters(ac);b.counters(bc);c.counters(cc);routeMismatch+=std::memcmp(ac,bc,sizeof ac)!=0;cachedRoutes+=std::memcmp(ac,cc,sizeof ac)!=0;++calls;
 }hist+=a.historyVisits;cur+=a.currentVisits;rhist+=b.historyVisits;rcur+=b.currentVisits;chist+=c.historyVisits;ccur+=c.currentVisits;
 }
 std::cout<<"{\"captures\":"<<calls<<",\"float_words\":"<<words<<",\"replay_output_word_mismatches\":"<<mismatch<<",\"replay_route_counter_mismatches\":"<<routeMismatch<<",\"cached_output_word_mismatches\":"<<cachedWords<<",\"cached_route_counter_mismatches\":"<<cachedRoutes<<",\"baseline_history_visits\":"<<hist<<",\"baseline_current_visits\":"<<cur<<",\"replay_history_visits\":"<<rhist<<",\"replay_current_visits\":"<<rcur<<",\"cached_history_visits\":"<<chist<<",\"cached_current_visits\":"<<ccur<<",\"timings_run\":false}\n";
 assert(!mismatch&&!routeMismatch&&!rhist&&!rcur);
}
