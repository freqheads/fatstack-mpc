#include "/private/tmp/fatstack-swarm-055/src/Fatstack.cpp"
#include <cassert>
#include <iostream>
int main(){
 auto make=[](){auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;return e;};
 auto skin=[](AEffect* e){return static_cast<FatstackSkin*>(mpc::detail::self(e));};
 auto save=[](AEffect* e){void* p=nullptr;auto n=e->dispatcher(e,effGetChunk,0,0,&p,0);assert(n>6);return std::vector<uint8_t>((uint8_t*)p,(uint8_t*)p+n);};
 auto* seed=make();auto fresh=save(seed);auto old=fresh;old.resize(old.size()-6);for(size_t i=old.size()-4;i<old.size();++i)old[i]=0;
 int cases=0,graphMismatch=0,markerMismatch=0,defaultMismatch=0,trimMismatch=0,programReturnZero=0;
 for(int mode=0;mode<2;++mode)for(int p=0;p<seed->numPrograms;++p)for(int f=0;f<4;++f){
 auto* e=make();auto* s=skin(e);s->prepare(48000,128);
 if(!mode)assert(e->dispatcher(e,effSetChunk,0,old.size(),old.data(),0));s->reset();
 e->setParameter(e,0,.75f);float trim=e->getParameter(e,0);e->setParameter(e,4,1.f);
 auto ret=e->dispatcher(e,effSetProgram,0,p,nullptr,0);programReturnZero+=ret==0;
 defaultMismatch+=s->get(4)!=0;trimMismatch+=e->getParameter(e,0)!=trim;
 s->reset();graphMismatch+=s->adaptiveGraph!=bool(mode)||s->pendingAdaptive!=bool(mode);
 e->setParameter(e,4,float(f)/3);s->reset();graphMismatch+=s->adaptiveGraph!=bool(mode);
 auto data=save(e);markerMismatch+=data.back()!=mode;
 auto* restored=make();assert(restored->dispatcher(restored,effSetChunk,0,data.size(),data.data(),0));skin(restored)->prepare(48000,128);skin(restored)->reset();graphMismatch+=skin(restored)->adaptiveGraph!=bool(mode);
 ++cases;for(auto* x:{e,restored})x->dispatcher(x,effClose,0,0,nullptr,0);
 }
 seed->dispatcher(seed,effClose,0,0,nullptr,0);
 std::cout<<"{\"cases\":"<<cases<<",\"graph_mismatches\":"<<graphMismatch<<",\"marker_mismatches\":"<<markerMismatch<<",\"preset_1x_mismatches\":"<<defaultMismatch<<",\"trim_mismatches\":"<<trimMismatch<<",\"effSetProgram_zero_returns\":"<<programReturnZero<<"}\n";
 return graphMismatch||markerMismatch||defaultMismatch||trimMismatch;
}
