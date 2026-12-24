#include SRC
#include <iostream>
#include <limits>
#include <set>
#include <vector>
int main(){
 std::cout<<"[";bool comma=false;
 for(int block:{1,37,64})for(int initial:{0,1,2,3}){
  FatstackLimiterIsland s;s.prepare(block,48000);s.reset(initial);
  const int frames=31000;std::vector<float> y(frames);std::set<int> routes;int bad=0;
  for(int start=0;start<frames;){int count=std::min(block,frames-start);int selected=initial;
   // Exercise explicit ceiling changes only after three isolated impulse events.
   if(start>=28000)selected=(initial+1)%4;
   if(start<28000)count=std::min(count,28000-start);
   s.begin(selected);double l[64]{},r[64]{},g[64];float k[64],a[64],b[64];
   for(int n=0;n<count;++n){int t=start+n;double x=t==256||t==20000?0.0001:t==26000?2.:t==28000?.0001:0.;l[n]=x;r[n]=-x;g[n]=1.;k[n]=.9f;a[n]=float(x);b[n]=-float(x);}
   s.capture(l,r,k,a,b,g,false,false,count);float ol[64],orr[64];float* out[]={ol,orr};s.copy(out,count);for(int n=0;n<count;++n)y[start+n]=ol[n];routes.insert(s.currentRoute());bad+=!s.routeWithinCeiling();start+=count;
  }
  if(comma)std::cout<<",";comma=true;std::cout<<"{\"block\":"<<block<<",\"initial_ceiling\":"<<initial<<",\"routes\":[";bool rc=false;for(int r:routes){if(rc)std::cout<<",";rc=true;std::cout<<r;}std::cout<<"],\"ceiling_violations\":"<<bad<<",\"impulses\":[";
  bool ic=false;for(int event:{256,20000,26000,28000}){int peak=event;double amp=0;for(int n=event;n<std::min(frames,event+128);++n)if(std::abs(y[n])>amp){amp=std::abs(y[n]);peak=n;}int onset=-1;for(int n=event;n<event+128;++n)if(y[n]!=0){onset=n-event;break;}if(ic)std::cout<<",";ic=true;std::cout<<"{\"event\":"<<event<<",\"peak_delay\":"<<peak-event<<",\"first_nonzero_delay\":"<<onset<<",\"peak\":"<<amp<<"}";}
  std::cout<<"]}";
 }
 std::cout<<"]\n";
}
