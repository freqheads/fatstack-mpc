#include <cstdint>
static uint64_t safeCalls=0,unsafeCalls=0,kneeChanges=0;
static float lastKnee=-1,minKnee=1,maxKnee=0;
#include "/private/tmp/fatstack-swarm-034/src/Fatstack.cpp"
#include <cstdio>
#include <iostream>
int main(int argc,char**argv){FILE*f=fopen(argv[1],"wb");uint64_t total[7]={};int cases=0;
for(int rate:{44100,48000,96000,192000})for(int block:{1,37,128,511}){
 auto*e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;
 e->dispatcher(e,effSetSampleRate,0,0,nullptr,float(rate));e->dispatcher(e,effSetBlockSize,0,block,nullptr,0);
 auto*s=static_cast<FatstackSkin*>(mpc::detail::self(e));s->prepare(rate,block);s->reset();e->setParameter(e,4,1);e->setParameter(e,1,.7f);
 float x[511],l[511],r[511];float*in[]={x,x};float*out[]={l,r};
 for(int start=0;start<rate/2;start+=block){
  if(start>rate*3/10)e->setParameter(e,2,((start/block)&1)?1.f:0.f);
  for(int i=0;i<block;++i){int n=start+i;double amp=n<rate*3/10?.0001:(n<rate*4/10?.7:.0001);x[i]=float(amp*std::sin(6.283185307179586*997*n/rate));}
  e->processReplacing(e,in,out,block);fwrite(l,4,block,f);fwrite(r,4,block,f);
 }
 uint64_t c[7];s->copyIslandCounters(c);for(int k=0;k<7;++k)total[k]+=c[k];e->dispatcher(e,effClose,0,0,nullptr,0);++cases;
}fclose(f);std::cout<<"{\"cases\":"<<cases<<",\"safe_calls\":"<<safeCalls<<",\"unsafe_calls\":"<<unsafeCalls<<",\"knee_changes\":"<<kneeChanges<<",\"min_knee\":"<<minKnee<<",\"max_knee\":"<<maxKnee<<",\"selected_2x_frames\":"<<total[1]<<",\"selected_8x_frames\":"<<total[3]<<",\"safety_upshifts\":"<<total[6]<<"}\n";
}
