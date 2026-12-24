#include <cstdint>
static bool forceFixed=false; static bool audit=false; static int cap=8; static uint64_t work[4]{},violations=0;
static uint64_t unsafeLower=0,lower=0,unsafe=0;
#include "/private/tmp/fatstack-swarm-074/src/Fatstack.cpp"
#include <fstream>
#include <iostream>
int main(int argc,char**argv){int rate=std::stoi(argv[1]),block=std::stoi(argv[2]),ceiling=std::stoi(argv[3]);
std::ifstream f(argv[4],std::ios::binary);std::vector<float>x;
f.clear();f.seekg(0,std::ios::end);size_t n=f.tellg()/sizeof(float);f.seekg(0);x.resize(n);f.read((char*)x.data(),n*sizeof(float));
std::vector<float>y(n*2);uint64_t counters[7]{};
for(int fixed=0;fixed<2;++fixed){forceFixed=fixed;
auto* e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;auto*s=static_cast<FatstackSkin*>(mpc::detail::self(e));s->prepare(rate,block);s->set(0,-24);s->set(1,0);s->set(2,0);s->set(3,-36);s->set(4,ceiling);s->reset();
for(size_t pos=0;pos<n;pos+=block){audit=!fixed; int stage=pos<size_t(rate*.30)?0:std::min(3,int((pos-size_t(rate*.30))/block)+1); int selected=std::max(0,ceiling-stage); cap=1<<selected;s->set(4,selected);int count=std::min(size_t(block),n-pos);if(pos>=size_t(rate*.30)&&pos<size_t(rate*.42)){bool hot=(pos/block)%2;s->set(0,hot?12:-24);s->set(1,hot?100:0);s->set(2,hot?100:0);s->set(3,hot?36:-36);}float*in[]={x.data()+pos,x.data()+pos};float*out[]={y.data()+pos,y.data()+pos+n};e->processReplacing(e,in,out,count);}
audit=false;if(!fixed)s->copyIslandCounters(counters);
std::ofstream o(std::string(argv[5])+(fixed?".fixed":".auto"),std::ios::binary);o.write((char*)y.data(),y.size()*sizeof(float));e->dispatcher(e,effClose,0,0,nullptr,0);}
std::cout<<"{\"above_ceiling_render_calls\":"<<violations<<",\"render_frames\":["<<work[0]<<","<<work[1]<<","<<work[2]<<","<<work[3]<<"],\"unsafe_lower_chunks\":"<<unsafeLower<<",\"unsafe_chunks\":"<<unsafe<<",\"lower_chunks\":"<<lower<<",\"mode_frames\":["<<counters[0]<<","<<counters[1]<<","<<counters[2]<<","<<counters[3]<<"],\"safety_upshifts\":"<<counters[6]<<"}";
}
