// Fatstack-specific actual island source regression probe; no clocks.
#include "DynamicsMath.h"
#include "LimiterIsland.h"
#include <iostream>
int main(int argc,char**argv){
 if(argc!=4)return 2;int cb=std::stoi(argv[1]),factor=std::stoi(argv[2]);bool post=std::stoi(argv[3]);
 constexpr int N=2049;std::array<double,N>l{},r{},g{};std::array<float,N>k{},z{},a{},b{};
 std::array<float,N*2>input{};std::cin.read((char*)input.data(),sizeof(input));if(std::cin.gcount()!=sizeof(input))return 3;
 for(int n=0;n<N;++n){l[n]=input[2*n];r[n]=input[2*n+1];k[n]=.9f;g[n]=n<777?1.:n<1301?.73123456789:1.123456789;}
 FatstackLimiterIsland p;p.prepare(511,48000);p.reset(factor);
 for(int pos=0;pos<N;){if(pos==1536)p.reset(factor);int count=std::min(cb,N-pos);if(pos<1536)count=std::min(count,1536-pos);p.begin(factor);p.capture(l.data()+pos,r.data()+pos,k.data()+pos,z.data()+pos,z.data()+pos,g.data()+pos,false,post,count);float*dst[]={a.data()+pos,b.data()+pos};p.copy(dst,count);pos+=count;}
 for(int n=0;n<N;++n){input[2*n]=a[n];input[2*n+1]=b[n];}std::cout.write((char*)input.data(),sizeof(input));
}
