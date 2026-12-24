#define FATSTACK_FIR_BACKEND 0
#define FATSTACK_ISLAND_AUTO 1
#include "/private/tmp/fatstack-swarm-003/DynamicsMath.h"
#include "/private/tmp/fatstack-swarm-003/LimiterIsland.h"
#include <iostream>
int main(int argc,char**argv){
 const int cap=std::atoi(argv[1]),offset=std::atoi(argv[2]);
 FatstackLimiterIsland s;s.prepare(64,48000);s.reset(cap);
 double l[64],r[64],g[64];float k[64],ll[64],rr[64],ol[64],orr[64];float*out[]={ol,orr};int frames=0;
 auto render=[&](int n,bool hot){float in[128];std::cin.read((char*)in,n*8);if(!std::cin)std::exit(2);for(int i=0;i<n;++i){l[i]=in[2*i]*(hot?3.:.00001);r[i]=in[2*i+1]*(hot?3.:.00001);k[i]=.55f+.35f*float((frames+i)%29)/29;g[i]=.7+double((frames+i)%17)/30;ll[i]=float(l[i]);rr[i]=float(r[i]);}s.begin(cap);s.capture(l,r,k,ll,rr,g,true,true,n);s.copy(out,n);for(int i=0;i<n;++i){float v[]={ol[i],orr[i]};std::cout.write((char*)v,8);}frames+=n;};
 // Trigger the certified lower fade at an exactly known sample (12000).
 while(frames<11999)render(std::min(64,11999-frames),false);
 render(1,false);
 if(s.selectedMode()!=1||s.livePrevious()!=cap)return 3;
 for(int left=offset;left;){int n=std::min(left,64);render(n,false);left-=n;}
 std::uint64_t before[7],after[7];s.counters(before);int prev=s.livePrevious();
 render(37,true);s.counters(after);
 const int selected=s.selectedMode();
 for(int i=0;i<16;++i)render(64,i<4);
 std::cerr<<"{\"frames\":"<<frames<<",\"previous_before\":"<<prev<<",\"selected_after\":"<<selected<<",\"replay_delta\":"<<after[5]-before[5]<<",\"upshift_delta\":"<<after[6]-before[6]<<"}";
 return selected==cap&&after[6]-before[6]==1?0:4;
}
