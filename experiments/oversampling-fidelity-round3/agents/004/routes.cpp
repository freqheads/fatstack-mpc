// Plugin-specific route qualification; generic kernels come from private DSP Lab.
#include "/private/tmp/fatstack-r3-004/src/Fatstack.cpp"
#include <cstdio>
int main(){
 std::printf("{\"cases\":[");bool first=true;unsigned failures=0;
 for(int factor=0;factor<4;++factor){
  FatstackLimiterIsland island;island.prepare(32,48000);island.reset(factor);
  double l[32],r[32],gain[32];float knee[32],legacyL[32]{},legacyR[32]{};
  for(int n=0;n<32;++n){gain[n]=1;knee[n]=.95f;}
  int quietRoute=-1,hotRoute=-1;bool within=true,finite=true;
  // Complete .375s quiet phase then abrupt nonlinear onset and 640-frame tail.
  for(int callback=0;callback<584;++callback){
   const double level=callback<563?.001:(callback==563?1.2:0.0);
   for(int n=0;n<32;++n){l[n]=level;r[n]=-level*.417;}
   island.begin(factor);island.capture(l,r,knee,legacyL,legacyR,gain,true,false,32);
   within=within&&island.routeWithinCeiling();if(callback==562)quietRoute=island.currentRoute();if(callback==563)hotRoute=island.currentRoute();
   float a[32],b[32];float*out[]={a,b};island.copy(out,32);for(int n=0;n<32;++n)finite=finite&&std::isfinite(a[n])&&std::isfinite(b[n]);
  }
#ifdef FATSTACK_ISLAND_AUTO
  int expectedQuiet=factor?factor+3:0;
#else
  int expectedQuiet=factor;
#endif
  bool pass=within&&finite&&quietRoute==expectedQuiet&&hotRoute==factor;failures+=!pass;
  uint64_t counters[7];island.counters(counters);
  if(!first)std::printf(",");first=false;
  std::printf("{\"factor_index\":%d,\"quiet_route\":%d,\"expected_quiet_route\":%d,\"hot_route\":%d,\"within_ceiling\":%s,\"finite\":%s,\"selected_frames\":[%llu,%llu,%llu,%llu],\"switches\":%llu,\"replay_frames\":%llu,\"safety_upshifts\":%llu,\"pass\":%s}",factor,quietRoute,expectedQuiet,hotRoute,within?"true":"false",finite?"true":"false",counters[0],counters[1],counters[2],counters[3],counters[4],counters[5],counters[6],pass?"true":"false");
 }
 std::printf("],\"failures\":%u}\n",failures);return failures?1:0;
}
