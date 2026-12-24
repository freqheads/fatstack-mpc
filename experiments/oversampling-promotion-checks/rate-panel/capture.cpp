// Fatstack-specific observer policy matching the frozen prospective host controls/calendar.
#define FATSTACK_LIMITER_ISLAND 1
#include "FatstackCore.h"
#include <algorithm>
#include <vector>
struct Capture {double* rows;int position=0;};
static void observe(void*opaque,const double*l,const double*r,const float*k,const float*yl,const float*yr,const double*g,bool active,bool post,int n){
 auto& s=*static_cast<Capture*>(opaque);
 for(int j=0;j<n;++j){double* p=s.rows+8*(s.position++);p[0]=l[j];p[1]=r[j];p[2]=k[j];p[3]=g[j];p[4]=yl[j];p[5]=yr[j];p[6]=active;p[7]=post;}
}
extern "C" void capture(const float* interleaved,int frames,int rate,int block,int events,double* rows){
 FatstackCore core;core.set(0,0);core.set(1,65);core.set(2,60);core.setNormalised(3,.5f);core.prepare(rate,block);Capture s{rows};core.setLimiterObserver(observe,&s);
 std::vector<float> a[2],b[2];for(auto&v:a)v.resize(block);for(auto&v:b)v.resize(block);const float* in[]={a[0].data(),a[1].data()};float* out[]={b[0].data(),b[1].data()};
 const int times[]={0,37,1023,8191,14349};const float colors[]={0,100,0,100,60};int event=0,pos=0;
 while(pos<frames){
  if(events&&event<5&&pos==times[event]){core.set(2,colors[event]);++event;}
  int count=std::min(block-pos%block,frames-pos);if(events&&event<5)count=std::min(count,times[event]-pos);
  for(int n=0;n<count;++n)for(int c=0;c<2;++c)a[c][n]=interleaved[2*(pos+n)+c];
  mpc::ProcessContext ctx;ctx.inputs=in;ctx.outputs=out;ctx.numInputs=ctx.numOutputs=2;ctx.numFrames=count;core.process(ctx);pos+=count;
 }
}
