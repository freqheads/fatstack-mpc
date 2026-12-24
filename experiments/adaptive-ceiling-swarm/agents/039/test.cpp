#define FATSTACK_FIR_BACKEND 0
#include "DynamicsMath.h"
#include "LimiterIsland.h"
#include <iostream>
#include <iomanip>
#include <cstring>
int main(){
 std::cout<<std::setprecision(17)<<"[";bool first=true;int bad64=0,fail63=0;
 for(int f:{2,4,8}) for(int fixture=0;fixture<3;++fixture){
  using I=FatstackLimiterIsland;
  I::Path live,p63,p64;live.configure(f);p63.configure(f);p64.configure(f);
  std::array<I::Frame,128> h{};
  auto set=[&](int t){auto& x=h[t&127];x={};x.knee=fixture==2? .15f:.9f;x.input[0]=x.input[1]=fixture==0?(t==64?.1:0.):fixture==1?(t==64?10.:0.):(.7*std::sin(.731*t)+.25*std::cos(.311*t));};
  for(int t=0;t<128;++t){set(t);live.render(h,t,1);}
  p63.render(h,65,63);p64.render(h,64,64);
  int d63=0,d64=0,float63=0,float64=0;double peak63=0,peak64=0,firstLive=0,first63=0;
  for(int t=128;t<256;++t){set(t);live.render(h,t,1);p63.render(h,t,1);p64.render(h,t,1);
   double a=live.output[0][0],b=p63.output[0][0],c=p64.output[0][0];
   if(t==128){firstLive=a;first63=b;}
   d63+=std::memcmp(&a,&b,sizeof a)!=0;d64+=std::memcmp(&a,&c,sizeof a)!=0;
   float af=float(a),bf=float(b),cf=float(c);float63+=std::memcmp(&af,&bf,sizeof af)!=0;float64+=std::memcmp(&af,&cf,sizeof af)!=0;
   peak63=std::max(peak63,std::abs(a-b));peak64=std::max(peak64,std::abs(a-c));
  }
  fail63+=d63>0;bad64+=d64>0;
  if(!first)std::cout<<",";first=false;
  std::cout<<"{\"factor\":"<<f<<",\"fixture\":"<<fixture<<",\"double_unequal63\":"<<d63<<",\"double_unequal64\":"<<d64<<",\"float_unequal63\":"<<float63<<",\"float_unequal64\":"<<float64<<",\"peak63\":"<<peak63<<",\"peak64\":"<<peak64<<",\"first_live\":"<<firstLive<<",\"first_replay63\":"<<first63<<"}";
 }
 std::cout<<"]\n";return bad64||!fail63;
}
