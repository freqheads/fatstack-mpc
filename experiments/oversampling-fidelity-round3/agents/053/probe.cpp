#include "/private/tmp/fatstack-r3-053/src/Fatstack.cpp"
#include <fstream>
#include <iostream>
int main(int argc,char**argv){
 const int old=std::atoi(argv[1]),cap=std::atoi(argv[2]),block=std::atoi(argv[3]),event=std::atoi(argv[4]);
 FatstackLimiterIsland actual;actual.prepare(511,48000);actual.reset(old);
 FatstackLimiterIsland::Path source,target;source.configure(1<<old);target.configure(1<<cap);source.reset();target.reset();
 std::array<FatstackLimiterIsland::Frame,128> h{};
 std::ofstream raw(argv[5],std::ios::binary);int capfail=0,remainingMax=0;
 for(int n=0;n<4096;++n){
  if(n%block==0||n==event)actual.begin(n<event?old:cap);
  double l=(n<128||n>=3584)?0.:((n*17%23)-11)*.231;
  double r=(n<128||n>=3584)?0.:((n*29%31)-15)*.173;
  if(n==event-1||n==event) {l=n%2?11.:-9.;r=n%2?-8.:12.;}
  float k=.901f+.098f*float((n/19)%7)/6;double gain=.25+double((n/13)%5)*.21;
  float z=0;auto&f=h[n&127];f.input[0]=l;f.input[1]=r;f.knee=k;f.gain=gain;f.active=true;f.post=false;
  source.render(h,n,1);target.render(h,n,1);
  actual.capture(&l,&r,&k,&z,&z,&gain,true,false,1);
  // begin() normally resets callback write offset. Our sample capture is
  // deliberately scalar while callback-boundary begin() exercises selection.
  const auto& delayed=h[(n-32)&127];float rec[6]={float(l),float(r),actual.output[0][actual.writeOffset-1],actual.output[1][actual.writeOffset-1],0,0};
  for(int c=0;c<2;++c)rec[4+c]=float((n<event?source.output[c][0]:target.output[c][0])*delayed.gain);
  raw.write(reinterpret_cast<char*>(rec),sizeof(rec));
  if(!actual.routeWithinCeiling())++capfail;
  if(n>=event)remainingMax=std::max(remainingMax,actual.remaining);
 }
 std::cout<<"{\"cap_failures\":"<<capfail<<",\"post_drop_max_remaining\":"<<remainingMax<<"}";
}
