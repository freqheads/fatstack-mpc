#include "src/DynamicsMath.h"
#include "src/LimiterIsland.h"
#include <iostream>
#include <map>
#include <cassert>
int main(){FatstackLimiterIsland x;x.prepare(1,48000);x.reset(2);std::map<int,int> routes;int violations=0;auto run=[&](int count,double a){for(int i=0;i<count;++i){double l[1]={a},r[1]={-a},g[1]={1};float k[1]={.9f},z[1]={0};x.begin(2);x.capture(l,r,k,z,z,g,true,false,1);routes[x.currentRoute()]++;if(!x.routeWithinCeiling())violations++;}};run(100,.001);run(100,4.);run(13000,0.);std::uint64_t counters[7];x.counters(counters);std::cout<<"{\"routes\":{";bool first=true;for(auto p:routes){if(!first)std::cout<<",";first=false;std::cout<<"\""<<p.first<<"\":"<<p.second;}std::cout<<"},\"ceiling_violations\":"<<violations<<",\"counters\":[";for(int i=0;i<7;i++){if(i)std::cout<<",";std::cout<<counters[i];}std::cout<<"]}\n";assert(routes[1]==0&&routes[2]>0&&routes[5]>0&&violations==0);}
