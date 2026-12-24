#define FATSTACK_FIR_BACKEND 0
#define FATSTACK_ISLAND_AUTO 1
#include "/private/tmp/fatstack-swarm-003/DynamicsMath.h"
#include "/private/tmp/fatstack-swarm-003/LimiterIsland.h"
#include <iostream>
int main(){
 FatstackLimiterIsland s;s.prepare(64,48000);s.reset(3);
 double l[64],r[64],gain[64];float k[64],legacyL[64],legacyR[64],oL[64],oR[64];float* out[]={oL,oR};
 for(int b=0;b<1024;++b){int n=b%3==0?1:(b%3==1?37:64);float in[128];std::cin.read((char*)in,n*2*4);if(!std::cin)return 2;
 for(int i=0;i<n;++i){l[i]=in[2*i];r[i]=in[2*i+1];k[i]=.55f+.4f*float((b+i)%53)/53;gain[i]=.7+double((b+i)%17)/30;legacyL[i]=float(l[i]);legacyR[i]=float(r[i]);}
 int cap=(b/17)%4;s.begin(cap);s.capture(l,r,k,legacyL,legacyR,gain,b%7!=0,b%3==0,n);s.copy(out,n);
 for(int i=0;i<n;++i){float v[]={oL[i],oR[i]};std::cout.write((char*)v,8);}
 }std::uint64_t c[7];s.counters(c);std::cerr<<c[4]<<" "<<c[5]<<" "<<c[6]<<"\n";
}
