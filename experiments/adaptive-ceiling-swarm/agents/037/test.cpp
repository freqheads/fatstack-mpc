#define FATSTACK_FIR_BACKEND 0
#define FATSTACK_ISLAND_AUTO 1
#include "DynamicsMath.h"
#include "Baseline.h"
#include "Candidate.h"
#include <iostream>
#include <cassert>
template<class T> void run(const char* name,int block,double rate,int ceiling){
 T x;x.prepare(64,rate);x.reset(ceiling);double l[64]{},r[64]{},g[64];float k[64],z[64]{};std::fill(g,g+64,1.);std::fill(k,k+64,.9f);
 unsigned missed=0,violations=0,hot=0;int firstLow=-1,frame=0;
 auto step=[&](int duration,bool unsafe){for(int done=0;done<duration;){int n=std::min(block,duration-done);std::fill(l,l+64,0.);std::fill(r,r+64,0.);if(unsafe){l[n-1]=2;r[n-1]=-2;}x.begin(ceiling);x.capture(l,r,k,z,z,g,true,false,n);if(unsafe){hot++;if(x.selectedMode()!=ceiling)missed++;}if(x.selectedMode()>ceiling||x.livePrevious()>ceiling)violations++;if(x.selectedMode()==1&&firstLow<0)firstLow=frame+n;frame+=n;done+=n;}};
 for(int i=0;i<5;i++){step(int(rate*.30),false);step(int(rate*.01),true);}std::uint64_t chatter[7];x.counters(chatter);
 step(int(rate*.70),false);int sustained=x.selectedMode();step(1,true);std::uint64_t all[7];x.counters(all);
 assert(!missed&&!violations&&sustained==1&&x.selectedMode()==ceiling);
 std::cout<<"{\"variant\":\""<<name<<"\",\"block\":"<<block<<",\"rate\":"<<rate<<",\"ceiling\":"<<(1<<ceiling)<<",\"chatter_switches\":"<<chatter[4]<<",\"total_switches\":"<<all[4]<<",\"replay_frames\":"<<all[5]<<",\"safety_upshifts\":"<<all[6]<<",\"missed_unsafe_promotions\":"<<missed<<",\"ceiling_violations\":"<<violations<<",\"hot_chunks\":"<<hot<<",\"first_low_frame\":"<<firstLow<<",\"sustained_quiet_mode\":"<<sustained<<"}";
}
int main(){std::cout<<"[";bool first=true;for(double rate:{8000.,48000.})for(int block:{1,37,64})for(int ceiling:{2,3}){if(!first)std::cout<<",";first=false;run<Baseline>("baseline250ms",block,rate,ceiling);std::cout<<",";run<Candidate>("candidate500ms",block,rate,ceiling);}std::cout<<"]\n";}
