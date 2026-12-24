#define FATSTACK_LIMITER_ISLAND 1
#include "FatstackCore.h"
#include <cmath>
struct Capture {double* rows;int position=0;};
void observe(void*opaque,const double*l,const double*r,const float*k,const float*yl,const float*yr,const double*g,bool active,bool post,int n){auto& s=*static_cast<Capture*>(opaque);for(int j=0;j<n;++j){double* p=s.rows+8*(s.position++);p[0]=l[j];p[1]=r[j];p[2]=k[j];p[3]=g[j];p[4]=yl[j];p[5]=yr[j];p[6]=active;p[7]=post;}}
extern "C" void capture(const float* interleaved,int frames,float fatness,float color,float gain,double* rows,int automate){FatstackCore core;core.set(0,0);core.set(1,fatness);core.set(2,color);core.setNormalised(3,(gain+36.f)/72.f);core.prepare(48000,128);Capture s{rows};core.setLimiterObserver(observe,&s);float a[2][128],b[2][128];const float* in[]={a[0],a[1]};float* out[]={b[0],b[1]};for(int start=0;start<frames;start+=128){int count=std::min(128,frames-start);if(automate){if(start==128*200){core.set(1,95);core.set(2,95);core.setNormalised(3,.7);}if(start==128*400){core.set(1,0);core.set(2,0);core.setNormalised(3,.5);}}for(int n=0;n<count;++n)for(int c=0;c<2;++c)a[c][n]=interleaved[2*(start+n)+c];mpc::ProcessContext ctx;ctx.inputs=in;ctx.outputs=out;ctx.numInputs=ctx.numOutputs=2;ctx.numFrames=count;core.process(ctx);}}
extern "C" float clip(float x,float k){return fatstackDynamics::softClip(x,k);}
extern "C" float multiply(float x,float y){return fatstackDynamics::multiply(x,y);}
extern "C" float postgain(){return fatstackMath::decibels(-.1f);}
