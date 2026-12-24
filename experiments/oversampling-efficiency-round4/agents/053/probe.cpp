
#include "src/Fatstack.cpp"
#include <cassert>
#include <cstdio>
int main(){
 FatstackSkin p;p.prepare(48000,37);assert(p.numParams()==17);
 p.setNormalised(0,2.f/3.f);assert(p.get(0)==0.f);
 auto fresh=p.internalSaveState();auto old=fresh;old.resize(old.size()-6);for(size_t i=old.size()-4;i<old.size();++i)old[i]=0;
 float l[37],r[37],ol[37],orr[37];const float* in[]={l,r};float* out[]={ol,orr};mpc::ProcessContext c;c.inputs=in;c.outputs=out;c.numInputs=c.numOutputs=2;c.numFrames=37;
 for(int b=0;b<96;++b){
  if(b==8)p.setNormalised(0,0.f);
  if(b==16)p.setNormalised(0,1.f);
  if(b==24){p.selectFactoryProgram(1);assert(p.get(0)==12.f);}
  if(b==32){assert(p.stageChunk(old.data(),old.size()));assert(p.internalLoadState(old.data(),old.size()));p.reset();assert(p.get(0)==0.f);}
  if(b==40)p.set(0,-6.f);
  if(b==48){assert(p.stageChunk(fresh.data(),fresh.size()));assert(p.internalLoadState(fresh.data(),fresh.size()));p.reset();}
  if(b==56){p.set(0,-24.f);p.reset();}
  if(b==64)p.setNormalised(0,2.f/3.f);
  for(int n=0;n<37;++n){l[n]=b>=72?0.f:float(.13*std::sin((37*b+n)*.137));r[n]=b>=72?0.f:float(.11*std::cos((37*b+n)*.113));}
  p.process(c);fwrite(ol,sizeof(float),37,stdout);fwrite(orr,sizeof(float),37,stdout);
 }
}
