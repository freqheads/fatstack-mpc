#include "/private/tmp/fatstack-r3-balanced/src/Fatstack.cpp"
#include <iostream>
#include <cassert>
#include <dlfcn.h>
#include <algorithm>
int fails=0, checks=0; void check(bool x,const char* msg){++checks;if(!x){++fails;std::cerr<<"FAIL "<<msg<<"\n";}}
uint32_t u32(const std::vector<uint8_t>& b,size_t p){uint32_t v=0;for(int i=0;i<4;++i)v|=uint32_t(b[p+i])<<(8*i);return v;}
void put(std::vector<uint8_t>& b,uint32_t v){for(int i=0;i<4;++i)b.push_back(uint8_t(v>>(8*i)));}
std::vector<uint8_t> version1(const std::vector<uint8_t>& b){std::vector<uint8_t> o(b.begin(),b.begin()+12);o[4]=1;size_t p=12;for(uint32_t n=0;n<u32(b,8);++n){size_t len=b[p];o.insert(o.end(),b.begin()+p,b.begin()+p+1+len+4);p+=1+len+8;}o.insert(o.end(),b.begin()+p,b.end());return o;}
struct FX{AEffect* e;FatstackSkin* s;FX(){e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;s=static_cast<FatstackSkin*>(mpc::detail::self(e));e->dispatcher(e,effSetSampleRate,0,0,nullptr,48000);e->dispatcher(e,effSetBlockSize,0,128,nullptr,0);}~FX(){e->dispatcher(e,effClose,0,0,nullptr,0);}void block(){float a[128]={},b[128]={},c[128],d[128];float* in[]={a,b};float* out[]={c,d};e->processReplacing(e,in,out,128);}bool load(std::vector<uint8_t>& b,int index=0){return e->dispatcher(e,effSetChunk,index,b.size(),b.data(),0)!=0;}};

void extras(){
 FX x; const char* ids[]={"output","fatness","color","gain","oversampling","auto_gain","mix","meter_in_l","meter_in_r","meter_out_l","meter_out_r","clip_in_l","clip_in_r","clip_out_l","clip_out_r","ui_oversampling_menu","ui_mix_popup"};
 for(int i=0;i<17;++i)check(x.s->param(i).id==ids[i],"released parameter ID");
 for(int lineage=0;lineage<2;++lineage){x.s->pendingAdaptive=lineage;auto b=x.s->internalSaveState();check(x.load(b),"explicit FSAC accepted");x.block();check(x.s->adaptiveGraph==bool(lineage),"FSAC lineage applied");for(int p=0;p<x.s->numPrograms();++p){x.s->set(0,-11.5f);x.e->dispatcher(x.e,effSetProgram,0,p,nullptr,0);x.block();check(x.s->get(0)==-11.5f,"factory Output trim retained");check(x.s->get(4)==0,"factory factor default");check(x.s->pendingAdaptive==bool(lineage)&&x.s->adaptiveGraph==bool(lineage),"factory lineage retained");}}
 auto good=x.s->internalSaveState();
 for(int mutation=0;mutation<4;++mutation){auto bad=good;if(mutation==0)bad.back()=2;if(mutation==1)bad[bad.size()-2]=2;if(mutation==2)bad.push_back(0);if(mutation==3)bad.resize(bad.size()-1);check(!x.load(bad),"invalid FSAC rejected");}
 // Semantically suspect but structurally valid named controls are observations,
 // independent of parent post-gain scheduling policies. Each fresh instance is isolated.
 for(int mutation=0;mutation<4;++mutation){FX n;auto b=n.s->internalSaveState();size_t v=13+b[12];if(mutation==0){for(int i=0;i<b[12];++i)b[13+i]='?';}if(mutation==1){uint32_t q=0x7fc00000;std::memcpy(b.data()+v,&q,4);std::memcpy(b.data()+v+4,&q,4);}if(mutation==2){float q=9;std::memcpy(b.data()+v+4,&q,4);}if(mutation==3){std::vector<uint8_t> entry(b.begin()+12,b.begin()+v+8);float q=-5;std::memcpy(entry.data()+1+entry[0],&q,4);q=n.s->param(0).toNormalised(-5);std::memcpy(entry.data()+5+entry[0],&q,4);b.insert(b.begin()+v+8,entry.begin(),entry.end());uint32_t count=u32(b,8)+1;for(int i=0;i<4;++i)b[8+i]=count>>(8*i);}
 bool accepted=n.load(b);std::cerr<<"semantic_control mutation="<<mutation<<" accepted="<<accepted<<" output_finite="<<std::isfinite(n.s->get(0))<<" output="<<n.s->get(0)<<" pending_adaptive="<<n.s->pendingAdaptive<<"\n";}
 // Parameter-only restore is deliberately ambiguous in both directions.
 FX p; p.s->pendingAdaptive=false;p.block();p.e->setParameter(p.e,4,1);p.block();check(!p.s->adaptiveGraph,"parameter-only retains existing legacy state");
 void* lib=dlopen("/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib",RTLD_NOW|RTLD_LOCAL);assert(lib);
 auto entry=reinterpret_cast<AEffect*(*)(audioMasterCallback)>(dlsym(lib,"VSTPluginMain"));assert(entry);
 auto cb=+[](AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float)->VstIntPtr{return op==audioMasterVersion?2400:0;};
 AEffect* ref=entry(cb);auto* candidate=mpc::detail::createEffect(new FatstackSkin(),cb);candidate->dispatcher=&fatstackSkinDispatcher;
 for(auto* fx:{ref,candidate}){fx->dispatcher(fx,effSetSampleRate,0,0,nullptr,48000);fx->dispatcher(fx,effSetBlockSize,0,128,nullptr,0);}
 ref->setParameter(ref,4,1);ref->setParameter(ref,1,.55);ref->setParameter(ref,2,.48);
 void* chunk=nullptr;auto bytes=ref->dispatcher(ref,effGetChunk,0,0,&chunk,0);assert(bytes>0);
 std::vector<uint8_t> released(static_cast<uint8_t*>(chunk),static_cast<uint8_t*>(chunk)+bytes);
 for(auto* fx:{ref,candidate})assert(fx->dispatcher(fx,effSetChunk,0,released.size(),released.data(),0));
 float inL[128],inR[128],aL[128],aR[128],bL[128],bR[128];float* in[]={inL,inR};float* a[]={aL,aR};float* b[]={bL,bR};uint64_t words=0,unequal=0;
 for(int block=0;block<48;++block){if(block%7==0)for(auto* fx:{ref,candidate})fx->setParameter(fx,4,float((block/7)%4)/3);
 for(int i=0;i<128;++i){inL[i]=float(.4*std::sin((block*128+i)*.131));inR[i]=-inL[i];}
 ref->processReplacing(ref,in,a,128);candidate->processReplacing(candidate,in,b,128);
 for(int i=0;i<128;++i){words+=2;unequal+=std::memcmp(aL+i,bL+i,4)!=0;unequal+=std::memcmp(aR+i,bR+i,4)!=0;}}
 assert(unequal==0);assert(!static_cast<FatstackSkin*>(mpc::detail::self(candidate))->adaptiveGraph);
 for(auto* fx:{ref,candidate})fx->dispatcher(fx,effClose,0,0,nullptr,0);dlclose(lib);
 

}

int main(){extras();int orders=0,rejections=0;std::vector<uint8_t> saved;
for(int lineage=0;lineage<2;++lineage)for(int factor=0;factor<4;++factor){FX donor;donor.s->set(0,-9);donor.s->set(4,factor);donor.s->pendingAdaptive=lineage;saved=donor.s->internalSaveState();if(!lineage){saved.resize(saved.size()-6);for(int i=0;i<4;++i)saved[saved.size()-4+i]=0;}
for(int version=1;version<=2;++version)for(int index=0;index<2;++index){auto chunk=version==1?version1(saved):saved;std::string order="ACP";do{FX x;float trim=0;int f=0;bool lin=true;x.s->set(0,trim);for(char op:order){if(op=='A'){x.e->setParameter(x.e,0,x.s->param(0).toNormalised(-5));x.e->setParameter(x.e,4,float(3-factor)/3);trim=-5;f=3-factor;}if(op=='C'){check(x.load(chunk,index),"chunk accepted");trim=-9;f=factor;lin=lineage;}if(op=='P'){x.e->dispatcher(x.e,effSetProgram,0,2,nullptr,0);f=0;}check(std::abs(x.s->get(0)-trim)<1e-5,"ordered trim");check(x.s->get(4)==f,"ordered factor");check(x.s->pendingAdaptive==lin,"ordered staged lineage");}x.block();check(x.s->adaptiveGraph==lin,"SDK deferred reset lineage");check(std::abs(x.s->get(0)-trim)<1e-5,"post process trim");check(x.s->get(4)==f,"post process factor");++orders;}while(std::next_permutation(order.begin(),order.end()));}}
FX x;x.s->set(0,-17);x.s->set(4,3);x.block();auto valid=x.s->internalSaveState();
for(size_t cut=0;cut<valid.size();++cut){auto bad=valid;bad.resize(cut);float before[17];for(int i=0;i<17;++i)before[i]=x.s->get(i);bool pending=x.s->pendingAdaptive,active=x.s->adaptiveGraph;int program=x.s->currentProgram();check(!x.load(bad),"truncation rejected");for(int i=0;i<17;++i)check(x.s->get(i)==before[i],"malformed parameter atomicity");check(pending==x.s->pendingAdaptive&&active==x.s->adaptiveGraph,"malformed lineage atomicity");check(program==x.s->currentProgram(),"malformed program atomicity");++rejections;}
// Negative control: the unwrapped SDK mutates the first parameter before noticing truncation.
auto partial=valid;size_t firstEnd=13+partial[12]+8;partial.resize(firstEnd);x.s->set(0,-3);bool raw=x.s->internalLoadState(partial.data(),partial.size());bool rawPartialMutation=!raw&&x.s->get(0)==-17;check(rawPartialMutation,"raw SDK negative control witnesses partial restore");
// Parameter-only restore has no lineage signal; confirm the known limitation explicitly.
FX parameterOnly;parameterOnly.e->setParameter(parameterOnly.e,4,1);parameterOnly.block();check(parameterOnly.s->adaptiveGraph,"parameter-only fresh remains adaptive");
check((x.e->flags&effFlagsProgramChunks)!=0,"program chunks declared");
std::cout<<"{\"orderings\":"<<orders<<",\"truncation_rejections\":"<<rejections<<",\"checks\":"<<checks<<",\"failures\":"<<fails<<",\"raw_sdk_partial_mutation\":"<<(rawPartialMutation?"true":"false")<<",\"parameter_only_lineage_inference\":false,\"program_chunk_flag\":true}\n";return fails?1:0;}
