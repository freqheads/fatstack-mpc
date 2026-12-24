#include "/private/tmp/fatstack-r3-048/src/Fatstack.cpp"
#include <iostream>
#include <limits>
#include <cassert>
void step(FatstackLimiterIsland& x,double a,double b){double l[1]={a},r[1]={b},g[1]={1};float k[1]={.9f},z[1]={0};x.begin(3);x.capture(l,r,k,z,z,g,true,false,1);}
int main(){int checks=0;for(double rate:{8000.,44100.,48000.,96000.,192000.}){
FatstackLimiterIsland x;x.prepare(128,rate);x.reset(3);assert(x.currentRoute()==6);step(x,.001,-.001);assert(x.currentRoute()==6);++checks;
step(x,4.,-4.);assert(x.currentRoute()==3);++checks;
for(int n=0;n<int(rate*.25)-2;++n){step(x,0,0);assert(x.currentRoute()==3);}++checks;
for(int n=0;n<700;++n)step(x,0,0);assert(x.currentRoute()==6);++checks;
x.rateChanged(rate);assert(x.currentRoute()==3);++checks;
x.reset(3);step(x,.001,.001);x.begin(2);assert(x.currentRoute()==2);++checks;
for(double hot:{4.,std::numeric_limits<double>::max(),std::numeric_limits<double>::quiet_NaN()}){x.reset(3);step(x,0,hot);assert(x.currentRoute()==3);++checks;}
x.reset(0);step(x,.001,.001);assert(x.currentRoute()==6);++checks;
x.reset(0);x.begin(0);double l[1]={.01},g[1]={1};float k[1]={.9f},z[1]={0};x.capture(l,l,k,z,z,g,true,false,1);x.begin(3);assert(x.currentRoute()==3);++checks;
}std::cout<<"policy_checks="<<checks<<"\n";}
