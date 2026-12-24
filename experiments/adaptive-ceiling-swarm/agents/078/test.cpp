#define FATSTACK_FIR_BACKEND 0
#include "DynamicsMath.h"
#include "/private/tmp/fatstack-swarm-003/LimiterIsland.h"
#include <iostream>
#include <array>
#include <cmath>
#include <cstring>
using Record=std::array<float,1536>;
Record render(int a,int b,int block,int rate,int offset){
 FatstackLimiterIsland x;x.prepare(64,rate);x.reset(a);Record result{};
 for(int at=0;at<1536;){int n=std::min(block,1536-at);if(at<512)n=std::min(n,512-at);double l[64]{},r[64]{},g[64];float k[64],legacy[64]{},ol[64],orr[64];float* out[]={ol,orr};
 for(int j=0;j<n;++j){g[j]=1;k[j]=.9f;if(at+j==512+offset)l[j]=r[j]=legacy[j]=.01f;}
 x.begin(at<512?a:b);x.capture(l,r,k,legacy,legacy,g,false,false,n);x.copy(out,n);for(int j=0;j<n;++j)result[at+j]=ol[j];at+=n;
 }return result;
}
int main(){int cases=0,peakFailures=0,blockUnequal=0;std::cout<<"{\"cases\":[";bool first=true;
 for(int rate:{8000,44100,48000,96000,192000})for(int a=0;a<4;++a)for(int b=0;b<4;++b)for(int off:{-16,0,16,600}){
 auto base=render(a,b,1,rate,off);
 for(int block:{1,37,64}){auto y=render(a,b,block,rate,off);int onset=-1,peak=0,unequal=0;for(int i=0;i<1536;++i){if(y[i]!=0&&onset<0)onset=i;if(std::abs(y[i])>std::abs(y[peak]))peak=i;unequal+=std::memcmp(&y[i],&base[i],4)!=0;}int po=peak-512-off;peakFailures+=po!=32;blockUnequal+=unequal;++cases;if(!first)std::cout<<",";first=false;std::cout<<"{\"rate\":"<<rate<<",\"from\":"<<(1<<a)<<",\"to\":"<<(1<<b)<<",\"block\":"<<block<<",\"impulse_relative_switch\":"<<off<<",\"peak_offset\":"<<po<<",\"first_nonzero_offset\":"<<onset-512-off<<",\"unequal_vs_block1\":"<<unequal<<"}";}}
 std::cout<<"],\"count\":"<<cases<<",\"peak_failures\":"<<peakFailures<<",\"unequal_words_vs_block1\":"<<blockUnequal<<"}\n";return peakFailures?1:0;
}
