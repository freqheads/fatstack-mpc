#include "/private/tmp/fatstack-r4-067/src/Fatstack.cpp"
#include <cassert>
#include <iostream>
#include <set>
static uint32_t u32(const std::vector<uint8_t>&v,size_t p){uint32_t n=0;for(int i=0;i<4;++i)n|=uint32_t(v.at(p+i))<<(8*i);return n;}
static float f32(const std::vector<uint8_t>&v,size_t p){auto n=u32(v,p);float x;std::memcpy(&x,&n,4);return x;}
static void put(std::vector<uint8_t>&v,uint32_t n){for(int i=0;i<4;++i)v.push_back(uint8_t(n>>(8*i)));}
static std::vector<uint8_t> legacy(const std::vector<uint8_t>&v){std::vector<uint8_t> o={'M','P','C','P'};put(o,1);auto n=u32(v,8);put(o,n);size_t p=12;for(uint32_t i=0;i<n;++i){auto len=v.at(p);o.insert(o.end(),v.begin()+p,v.begin()+p+1+len+4);p+=1+len+8;}put(o,0);return o;}
static void restore(AEffect*e,FatstackSkin*s,std::vector<uint8_t> v){assert(e->dispatcher(e,effSetChunk,0,v.size(),v.data(),0));s->reset();}
int main(){
 auto*e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;auto*s=static_cast<FatstackSkin*>(mpc::detail::self(e));s->prepare(48000,128);
 assert(e->numParams==17&&e->initialDelay==32&&s->numPrograms()==7);
 assert(s->param(0).id=="output");std::set<std::string>names;int checks=0,trips=0,identities=0,negative=0;
 auto fresh=s->internalSaveState();auto old=legacy(fresh);
 for(int line=0;line<2;++line){restore(e,s,line?fresh:old);assert(s->adaptiveGraph==bool(line));
 for(float db:{-24.f,-9.5f,0.f,3.25f,10.f,12.f}){
 float norm=(db+24.f)/36.f;e->setParameter(e,0,norm);float physical=s->get(0);assert(std::abs(physical-db)<2e-6f);assert(e->getParameter(e,0)==norm);
 for(int p=0;p<s->numPrograms();++p)for(int repeat=0;repeat<2;++repeat){e->dispatcher(e,effSetProgram,0,p,nullptr,0);s->reset();assert(s->get(0)==physical&&e->getParameter(e,0)==norm);assert(s->adaptiveGraph==bool(line));assert(s->currentProgram()==p);assert(s->get(4)==0);++checks;
 auto state=s->internalSaveState();assert(u32(state,4)==2&&u32(state,8)==17);assert(state[12]==6&&std::memcmp(state.data()+13,"output",6)==0);assert(f32(state,19)==physical&&f32(state,23)==norm);assert(state.back()==line);++identities;
 e->setParameter(e,0,0);restore(e,s,state);assert(s->get(0)==physical&&e->getParameter(e,0)==norm&&s->adaptiveGraph==bool(line));++trips;
 if(line==0){auto v1=legacy(state);e->setParameter(e,0,1);restore(e,s,v1);assert(s->get(0)==physical&&!s->adaptiveGraph);++trips;}
 if(line==0&&db==0&&repeat==0){names.insert(s->programName(p));}
 }
 }
 }
 assert(names.size()==7);
 // Negative: normalized 0.5 is -6 dB, not neutral Output.
 e->setParameter(e,0,.5f);assert(s->get(0)==-6.f);assert(s->get(0)!=0.f);++negative;
 // Valid framing but inconsistent modern norm: physical value must win.
 s->set(0,3.25f);auto mismatch=s->internalSaveState();float wrong=.5f;std::memcpy(mismatch.data()+23,&wrong,4);e->setParameter(e,0,0);restore(e,s,mismatch);assert(s->get(0)==3.25f);assert(e->getParameter(e,0)!=.5f);++negative;
 std::cout<<"{\"factory_programs\":7,\"lineages\":2,\"trim_levels\":6,\"preset_reselection_checks\":"<<checks<<",\"serialization_identity_checks\":"<<identities<<",\"valid_roundtrips\":"<<trips<<",\"mapping_negative_controls\":"<<negative<<"}\n";
 e->dispatcher(e,effClose,0,0,nullptr,0);
}
