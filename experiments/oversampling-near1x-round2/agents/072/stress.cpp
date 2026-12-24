#include "/private/tmp/fatstack-r2-059/src/Fatstack.cpp"
#include <dlfcn.h>
#include <cstdio>
#include <cassert>
#include <cmath>
#include <cstring>
int main(){
 auto cb=+[](AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float)->VstIntPtr{return op==audioMasterVersion?2400:0;};
 uint64_t words=0,unequal[2]={},nonfinite=0,ceilingbad=0,legacybad=0,latencybad=0,blocks=0;
 FILE* input=fopen("/private/tmp/fatstack-r2-072/input.bin","wb");assert(input);
 for(int legacy:{0,1}){
 const char* path=legacy?"/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib":"/private/tmp/fatstack-r2-041/auto.dylib";
 void*lib=dlopen(path,RTLD_NOW|RTLD_LOCAL);assert(lib);auto entry=reinterpret_cast<AEffect*(*)(audioMasterCallback)>(dlsym(lib,"VSTPluginMain"));assert(entry);
 auto*ref=entry(cb);auto*cand=mpc::detail::createEffect(new FatstackSkin(),cb);cand->dispatcher=&fatstackSkinDispatcher;
 auto*p=static_cast<FatstackSkin*>(mpc::detail::self(cand));
 if(legacy){void*chunk=nullptr;auto n=ref->dispatcher(ref,effGetChunk,0,0,&chunk,0);assert(n>0);std::vector<unsigned char> state((unsigned char*)chunk,(unsigned char*)chunk+n);for(auto*f:{ref,cand})assert(f->dispatcher(f,effSetChunk,0,n,state.data(),0));}
 float l[511],r[511],al[511],ar[511],bl[511],br[511];float*in[]={l,r};float*a[]={al,ar};float*b[]={bl,br};
 int phase=0;
 for(double rate:{8000.,44100.,48000.,96000.,192000.,48000.})for(int cap:{1,37,128,511}){
 for(auto*f:{ref,cand}){f->dispatcher(f,effSetSampleRate,0,0,nullptr,float(rate));f->dispatcher(f,effSetBlockSize,0,cap,nullptr,0);}
 for(int j=0;j<20;++j){int factor=(j/2)%4;for(auto*f:{ref,cand}){f->setParameter(f,4,float(factor)/3);f->setParameter(f,1,float((j*7)%19)/18);f->setParameter(f,2,float((j*3)%13)/12);f->setParameter(f,3,float((j*5)%11)/10);f->setParameter(f,5,float(j%2));f->setParameter(f,6,float(j%5)/4);}
 int n=j%3==0?1:cap;
 for(int k=0;k<n;++k,++phase){double amp=j<3||j>17?0.:j<8?.001:.8;l[k]=float(amp*std::sin(phase*.131));r[k]=j%3==0?l[k]:j%3==1?-l[k]:float(amp*std::sin(phase*.173));}fwrite(l,4,n,input);fwrite(r,4,n,input);
 ref->processReplacing(ref,in,a,n);cand->processReplacing(cand,in,b,n);++blocks;
 for(int k=0;k<n;++k){words+=2;unequal[legacy]+=std::memcmp(al+k,bl+k,4)!=0;unequal[legacy]+=std::memcmp(ar+k,br+k,4)!=0;nonfinite+=!std::isfinite(bl[k]);nonfinite+=!std::isfinite(br[k]);}
 ceilingbad+=!legacy&&!p->routeWithinCeiling();legacybad+=p->adaptiveGraph==bool(legacy);latencybad+=cand->initialDelay!=32;
 }
 }
 for(auto*f:{ref,cand})f->dispatcher(f,effClose,0,0,nullptr,0);dlclose(lib);
 }
 fclose(input);
 printf("{\"blocks\":%llu,\"float_words\":%llu,\"adaptive_vs041_unequal\":%llu,\"legacy_vsReleased_unequal\":%llu,\"nonfinite\":%llu,\"ceiling_violations\":%llu,\"dispatch_violations\":%llu,\"latency_violations\":%llu}\n",blocks,words,unequal[0],unequal[1],nonfinite,ceilingbad,legacybad,latencybad);
 return unequal[0]||unequal[1]||nonfinite||ceilingbad||legacybad||latencybad;
}
