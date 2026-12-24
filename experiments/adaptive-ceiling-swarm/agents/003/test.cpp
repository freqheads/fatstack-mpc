#define FATSTACK_FIR_BACKEND 0
#define FATSTACK_ISLAND_AUTO 1
#include "DynamicsMath.h"
#include "LimiterIsland.h"
#include <iostream>
#include <cassert>
// Private semantic adapter; not a serializer or production migration.
enum class Origin { NewInstance, LoadedChunk };
enum class Graph { LegacyFullCoreFixed, LimiterIslandAdaptive, RejectUnknown };
Graph graph(Origin o,int marker) {
 if(o==Origin::NewInstance)return Graph::LimiterIslandAdaptive;
 if(marker==-1 || marker==0)return Graph::LegacyFullCoreFixed;
 if(marker==1)return Graph::LimiterIslandAdaptive;
 return Graph::RejectUnknown;
}
int main(){
 assert(graph(Origin::NewInstance,-1)==Graph::LimiterIslandAdaptive);
 assert(graph(Origin::LoadedChunk,-1)==Graph::LegacyFullCoreFixed);
 assert(graph(Origin::LoadedChunk,0)==Graph::LegacyFullCoreFixed);
 assert(graph(Origin::LoadedChunk,1)==Graph::LimiterIslandAdaptive);
 assert(graph(Origin::LoadedChunk,2)==Graph::RejectUnknown);
 std::uint64_t checks=0, violations=0, finiteFailures=0;
 std::cout<<"{\"cases\":[";bool first=true;
 for(double rate:{8000.,44100.,48000.,96000.,192000.})for(int ceiling=0;ceiling<=3;++ceiling){
  FatstackLimiterIsland island; island.prepare(64,rate);island.reset(ceiling);
  double l[64]{},r[64]{},gain[64];float k[64],legacy[64]{},outL[64],outR[64];float* out[]={outL,outR};
  std::fill(gain,gain+64,1.);std::fill(k,k+64,.9f);
  int cold=island.selectedMode(),low=-1,wake=-1,peak=-1;float maxAbs=0;
  int total=int(rate*.3)+256;
  for(int start=0;start<total;start+=64){
   std::fill(l,l+64,0);std::fill(r,r+64,0);if(start==0)l[0]=r[0]=.1;
   island.begin(ceiling);island.capture(l,r,k,legacy,legacy,gain,true,false,64);island.copy(out,64);
   checks++;if(island.selectedMode()>ceiling||island.livePrevious()>ceiling)violations++;
   for(int n=0;n<64;++n){if(!std::isfinite(outL[n]))finiteFailures++;if(std::abs(outL[n])>maxAbs){maxAbs=std::abs(outL[n]);peak=start+n;}}
  }
  low=island.selectedMode();std::fill(l,l+64,2);std::fill(r,r+64,-2);
  island.begin(ceiling);island.capture(l,r,k,legacy,legacy,gain,true,false,64);wake=island.selectedMode();
  assert(wake==ceiling);if(ceiling)assert(peak==32);assert(cold==ceiling);
  // Rapid selected-factor automation; verify both live branches obey each cap.
  for(int target:{3,1,2,0,3,2,1,3,0}){island.begin(target);island.capture(l,r,k,legacy,legacy,gain,true,false,64);checks++;if(island.selectedMode()>target||island.livePrevious()>target)violations++;}
  std::uint64_t counts[7];island.counters(counts);assert(counts[5]<=64*counts[4]);
  if(!first)std::cout<<",";first=false;
  std::cout<<"{\"rate\":"<<rate<<",\"ceiling_index\":"<<ceiling<<",\"cold_index\":"<<cold<<",\"silence_index\":"<<low<<",\"wake_index\":"<<wake<<",\"impulse_peak_frame\":"<<peak<<",\"replay_frames\":"<<counts[5]<<",\"switches\":"<<counts[4]<<"}";
 }
 std::cout<<"],\"checked_chunks\":"<<checks<<",\"ceiling_violations\":"<<violations<<",\"nonfinite_samples\":"<<finiteFailures<<",\"state_semantic_assertions\":5}";
 assert(!violations&&!finiteFailures);
}
