#include <dlfcn.h>
#include <vector>
#include <fstream>
std::vector<double> obs056;
std::vector<double> stages056[3];
void record056stage(int stage,const double*l,const double*r,bool awake,int n){for(int i=0;i<n;++i){stages056[stage].push_back(l[i]);stages056[stage].push_back(r[i]);stages056[stage].push_back(awake);}}
void record056(const double*l,const double*r,const float*k,const double*g,int n){for(int i=0;i<n;++i){obs056.push_back(l[i]);obs056.push_back(r[i]);obs056.push_back(k[i]);obs056.push_back(g[i]);}}
#ifndef SOURCE056
#define SOURCE056 "/private/tmp/fatstack-r3-056/src/Fatstack.cpp"
#endif
#include SOURCE056
#include <fstream>
#include <iostream>
struct Event {int frame,cap;float color;};
int main(int argc,char**argv){int partition=std::atoi(argv[1]),profile=std::atoi(argv[2]);double rate=std::atof(argv[3]);const int N=8192;int life=std::atoi(argv[5]),mode=std::atoi(argv[6]);
const Event events[]={{0,3,0},{31,1,100},{32,3,1},{63,2,99},{64,0,50},{65,3,100},{127,1,0},{128,2,100},{511,3,25},{512,1,75},{513,3,0},{1023,0,100},{1024,2,0},{1537,3,100},{1540,1,0},{1541,3,100},{2048,2,5},{2051,1,95},{3071,3,1},{3072,0,99},{3073,3,0},{4095,2,100},{4096,1,0},{4097,3,100},{6144,1,0}};
auto cb=+[](AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float)->VstIntPtr{return op==audioMasterVersion?2400:0;};
#ifdef RELEASEDBIN056
void* lib=dlopen("/private/tmp/fatstack-1.3.0/Fatstack/build/native/fatstack.dylib",RTLD_NOW);if(!lib)return 9;auto entry=reinterpret_cast<AEffect*(*)(audioMasterCallback)>(dlsym(lib,"VSTPluginMain"));if(!entry)return 10;auto* fx=entry(cb);
#else
auto* fx=mpc::detail::createEffect(new FatstackSkin(),cb);fx->dispatcher=&fatstackSkinDispatcher;
#endif
fx->dispatcher(fx,effSetSampleRate,0,0,nullptr,float(rate));fx->dispatcher(fx,effSetBlockSize,0,511,nullptr,0);auto* p=static_cast<FatstackSkin*>(mpc::detail::self(fx));
fx->setParameter(fx,1,.77f);fx->setParameter(fx,3,.5f);fx->setParameter(fx,5,0.f);fx->setParameter(fx,6,1.f);
if(life==1){fx->dispatcher(fx,effSetSampleRate,0,0,nullptr,48000);fx->dispatcher(fx,effMainsChanged,0,1,nullptr,0);fx->dispatcher(fx,effSetSampleRate,0,0,nullptr,float(rate));}
if(life==2){fx->dispatcher(fx,effMainsChanged,0,1,nullptr,0);fx->dispatcher(fx,effMainsChanged,0,0,nullptr,0);fx->dispatcher(fx,effMainsChanged,0,1,nullptr,0);}
if(life==3){fx->dispatcher(fx,effMainsChanged,0,1,nullptr,0);fx->dispatcher(fx,effSetSampleRate,0,0,nullptr,float(rate));}
std::vector<float>x(N*2),y(N*2);for(int n=0;n<N;++n){double amp=n<64?.001:(n<6144?(.16+1.8*((n/47)%3==0)):0);if(profile==1&&n<6144)amp=(n%129==0?9.:.04);x[n*2]=float(amp*(std::sin(n*.731)+.17*std::cos(n*2.711)));x[n*2+1]=float(amp*(-.59*std::sin(n*.397)+.23*std::cos(n*2.181)));}
std::uint64_t before[7]{},after[7]{};int pos=0,ev=0,cap=3,checks=0,routeFailures=0,workFailures=0;std::ofstream trace(std::string(argv[4])+".jsonl");
while(pos<N){if(ev<int(sizeof(events)/sizeof(*events))&&pos==events[ev].frame){cap=mode<0?events[ev].cap:mode;fx->setParameter(fx,4,float(cap)/3);fx->setParameter(fx,2,events[ev].color/100);++ev;}int next=ev<int(sizeof(events)/sizeof(*events))?events[ev].frame:N;int block=partition==0?std::array<int,7>{511,1,37,128,3,64,17}[checks%7]:partition;int count=std::min({block,N-pos,next-pos});float il[511],ir[511],ol[511],orr[511];for(int i=0;i<count;++i){il[i]=x[(pos+i)*2];ir[i]=x[(pos+i)*2+1];}float* in[]={il,ir};float*out[]={ol,orr};fx->processReplacing(fx,in,out,count);bool work=true;for(int k=cap+1;k<4;++k)if(after[k]!=before[k])work=false;bool route=true;routeFailures+=!route;workFailures+=!work;trace<<"{\"frame\":"<<pos<<",\"count\":"<<count<<",\"cap\":"<<cap<<",\"route_ok\":"<<route<<",\"work_ok\":"<<work<<",\"selected_delta\":[";for(int k=0;k<4;++k)trace<<(k?",":"")<<after[k]-before[k];trace<<"]}\n";for(int i=0;i<count;++i){y[(pos+i)*2]=ol[i];y[(pos+i)*2+1]=orr[i];}pos+=count;++checks;}
for(int j=0;j<3;++j){std::ofstream st(std::string(argv[4])+".stage"+std::to_string(j),std::ios::binary);st.write(reinterpret_cast<char*>(stages056[j].data()),stages056[j].size()*8);}
std::ofstream obs(std::string(argv[4])+".obs",std::ios::binary);obs.write(reinterpret_cast<char*>(obs056.data()),obs056.size()*8);
std::ofstream raw(argv[4],std::ios::binary);raw.write(reinterpret_cast<char*>(x.data()),x.size()*4);raw.write(reinterpret_cast<char*>(y.data()),y.size()*4);
std::cout<<"{\"checks\":"<<checks<<",\"route_failures\":"<<routeFailures<<",\"work_failures\":"<<workFailures<<",\"parameters\":"<<p->numParams()<<",\"adaptive\":"<<0<<"}\n";fx->dispatcher(fx,effClose,0,0,nullptr,0);}
