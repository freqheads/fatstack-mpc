#include "/private/tmp/fatstack-swarm-057/src/Fatstack.cpp"
#include <cassert>
#include <iostream>
int main(){uint64_t words=0,unequal=0,requests=0;int cases=0;
for(int rate:{44100,48000})for(int block:{37,128})for(int graph:{0,1})for(int ceiling=0;ceiling<4;++ceiling){
 AEffect* fx[2];FatstackSkin* s[2];
 for(int j=0;j<2;++j){fx[j]=mpc::detail::createEffect(new FatstackSkin(),nullptr);fx[j]->dispatcher=&fatstackSkinDispatcher;s[j]=static_cast<FatstackSkin*>(mpc::detail::self(fx[j]));
 fx[j]->dispatcher(fx[j],effSetSampleRate,0,0,nullptr,float(rate));fx[j]->dispatcher(fx[j],effSetBlockSize,0,block,nullptr,0);
 fx[j]->setParameter(fx[j],4,float(ceiling)/3);s[j]->prepare(rate,block);s[j]->reset();
 if(!graph){auto old=s[j]->internalSaveState();old.resize(old.size()-6);for(size_t i=old.size()-4;i<old.size();++i)old[i]=0;assert(fx[j]->dispatcher(fx[j],effSetChunk,0,old.size(),old.data(),0));s[j]->reset();}
 assert(s[j]->adaptiveGraph==bool(graph));}
 float il[128],ir[128],al[128],ar[128],bl[128],br[128];float* in[]={il,ir};float* a[]={al,ar};float* b[]={bl,br};
 for(int n=0;n<48;++n){
 if(n%6==0){auto e=fx[1];e->dispatcher(e,effMainsChanged,0,0,nullptr,0);assert(s[1]->adaptiveGraph==bool(graph)&&s[1]->get(4)==ceiling);assert(e->dispatcher(e,effSetBypass,0,1,nullptr,0)==0);e->dispatcher(e,effMainsChanged,0,1,nullptr,0);e->dispatcher(e,effMainsChanged,0,1,nullptr,0);assert(e->dispatcher(e,effSetBypass,0,0,nullptr,0)==0);requests+=5;}
 for(int i=0;i<block;++i){il[i]=float(.6*std::sin((n*block+i)*.131));ir[i]=-il[i];}
 fx[0]->processReplacing(fx[0],in,a,block);fx[1]->processReplacing(fx[1],in,b,block);
 for(int i=0;i<block;++i){words+=2;unequal+=std::memcmp(al+i,bl+i,4)!=0;unequal+=std::memcmp(ar+i,br+i,4)!=0;assert(std::isfinite(bl[i])&&std::isfinite(br[i]));}
 assert(s[1]->adaptiveGraph==bool(graph)&&s[1]->pendingAdaptive==bool(graph)&&s[1]->get(4)==ceiling);
 }
 auto saved=s[1]->internalSaveState();assert(saved.back()==graph);
 if(graph){uint64_t c[7]={};s[1]->copyIslandCounters(c);for(int i=ceiling+1;i<4;++i)assert(c[i]==0);assert(c[0]+c[1]+c[2]+c[3]==uint64_t(block*48));}
 for(auto* e:fx)e->dispatcher(e,effClose,0,0,nullptr,0);++cases;
}
 std::cout<<"{\"cases\":"<<cases<<",\"compared_words\":"<<words<<",\"unequal_words\":"<<unequal<<",\"lifecycle_bypass_requests\":"<<requests<<",\"bypass_supported\":false,\"passed\":"<<(unequal==0?"true":"false")<<"}\n";return unequal?1:0;
}
