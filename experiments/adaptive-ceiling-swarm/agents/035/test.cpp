#define FATSTACK_FIR_BACKEND 0
#include "DynamicsMath.h"
#include "LimiterIsland.h"
#include <iostream>
#include <cassert>
#include <cstring>
using Record=std::array<float,256>;
Record render(int mode,int block){
 FatstackLimiterIsland x;x.prepare(64,48000);x.reset(mode);Record result{};
 for(int at=0;at<256;at+=block){int n=std::min(block,256-at);double l[64]{},r[64]{},g[64];float k[64],legacy[64]{},ol[64],orr[64];float* out[]={ol,orr};
  for(int j=0;j<n;++j){g[j]=1;k[j]=.9f;if(at+j==96){l[j]=r[j]=.01;legacy[j]=.01f;}}
  x.begin(mode);x.capture(l,r,k,legacy,legacy,g,false,false,n);x.copy(out,n);for(int j=0;j<n;++j)result[at+j]=ol[j];
 }return result;
}
int main(){std::cout<<"{\"cases\":[";bool first=true;
 for(int mode=0;mode<4;++mode){auto baseline=render(mode,1);int onset=-1,peak=0;for(int i=0;i<256;++i){if(baseline[i]!=0&&onset<0)onset=i;if(std::abs(baseline[i])>std::abs(baseline[peak]))peak=i;}assert(peak-96==32);
 for(int block:{1,37,64}){auto out=render(mode,block);int unequal=0;for(int i=0;i<256;++i)unequal+=std::memcmp(&out[i],&baseline[i],4)!=0;assert(!unequal);if(!first)std::cout<<",";first=false;std::cout<<"{\"mode\":"<<mode<<",\"block\":"<<block<<",\"first_nonzero_offset\":"<<onset-96<<",\"peak_offset\":"<<peak-96<<",\"unequal_words_vs_block1\":"<<unequal<<"}";}}
 std::cout<<"]}";
}
