#define FATSTACK_FIR_BACKEND 0
#include <cstdio>
#include <cstdint>
static int kind,block;
static void trace(std::uint64_t t,int phase,int factor,float knee){std::printf("%d,%d,%d,%llu,%d,%.17g\n",kind,block,factor,(unsigned long long)t,phase,double(knee));}
#include "/private/tmp/fatstack-swarm-003/DynamicsMath.h"
#include "/private/tmp/fatstack-swarm-043/LimiterIsland.h"
int main(){
for(kind=0;kind<2;++kind)for(int b:{1,37,64})for(int factor:{2,4,8}){
 block=b;FatstackLimiterIsland::Path path;path.configure(factor);path.reset();std::array<FatstackLimiterIsland::Frame,128> h{};
 for(int start=0;start<256;start+=block){int n=std::min(block,256-start);
 for(int i=0;i<n;++i){int t=start+i;auto& v=h[t&127];v.input[0]=1.1;v.input[1]=-.8;v.knee=kind==0?(t<80?.5f:.9375f):(t<64?.5f:t>=96?.9375f:.5f+float(t-64)*(.4375f/32));}
 // Startup metadata must match the host's default knee for negative time.
 if(start==0)for(int i=1;i<=16;++i)h[(128-i)&127].knee=.5f;
 path.render(h,start,n);
 }
}
}
