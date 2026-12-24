#include <cstdint>
#include <cmath>
static uint64_t snapSafe=0,rateBefore=0,rateAfter=0;
static int snapRemaining=0,snapPrevious=0,snapMode=0;
#include "/private/tmp/fatstack-swarm-047/src/Fatstack.cpp"
#include <iostream>
#include <cstdio>
int main(int argc,char**argv){FILE*f=fopen(argv[1],"wb");int cases=0,found=0,stale=0,lost=0,nonfinite=0;uint64_t words=0;
for(int oldRate:{8000,44100,48000,96000,192000})for(int block:{1,37,128,511})for(int direction:{0,1}){
 int newRate=direction?8000:192000;if(newRate==oldRate)newRate=48000;
 auto*e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;auto*s=static_cast<FatstackSkin*>(mpc::detail::self(e));
 e->dispatcher(e,effSetSampleRate,0,0,nullptr,float(oldRate));e->dispatcher(e,effSetBlockSize,0,block,nullptr,0);s->prepare(oldRate,block);e->setParameter(e,4,1);s->reset();
 float x[511],l[511],r[511];float*in[]={x,x};float*out[]={l,r};int n=0;bool active=false;
 for(int b=0;b<oldRate/4/block+30;++b){for(int i=0;i<block;++i)x[i]=float(.0001*std::sin(.137*(n++)));e->processReplacing(e,in,out,block);if(snapRemaining>0&&snapPrevious==3&&snapMode==1){active=true;break;}}
 if(active)++found;int fade=snapRemaining;
 e->dispatcher(e,effSetSampleRate,0,0,nullptr,float(newRate));
 if(rateBefore==0||rateAfter!=0)++stale;
 // Wrapper must notify the existing island, retaining both aligned histories.
 if(snapRemaining!=fade)++lost;
 for(int b=0;b<8;++b){for(int i=0;i<block;++i)x[i]=float((b==3?.7:.0001)*std::sin(.137*(n++)));e->processReplacing(e,in,out,block);for(int i=0;i<block;++i)if(!std::isfinite(l[i])||!std::isfinite(r[i]))++nonfinite;fwrite(l,4,block,f);fwrite(r,4,block,f);words+=2*block;}
 e->dispatcher(e,effClose,0,0,nullptr,0);++cases;
}fclose(f);std::cout<<"{\"cases\":"<<cases<<",\"active_fades\":"<<found<<",\"stale_bound_failures\":"<<stale<<",\"lost_fades\":"<<lost<<",\"nonfinite\":"<<nonfinite<<",\"words\":"<<words<<"}\n";return found!=cases||stale||lost||nonfinite;}
