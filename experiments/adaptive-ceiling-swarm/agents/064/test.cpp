#include "/private/tmp/fatstack-swarm-064/src/Fatstack.cpp"
#include <cfenv>
#include <cstring>
#include <fstream>
#include <iostream>
static uint64_t fpcr(){uint64_t v;asm volatile("mrs %0, fpcr":"=r"(v));return v;}
static void fpcr(uint64_t v){asm volatile("msr fpcr, %0"::"r"(v));asm volatile("isb");}
int main(int argc,char**argv){
int c=atoi(argv[1]),mode=atoi(argv[2]),factor=atoi(argv[3]);uint64_t initial=fpcr();int rounds[]={FE_TONEAREST,FE_DOWNWARD,FE_UPWARD,FE_TOWARDZERO};fesetround(rounds[mode/2]);fpcr((fpcr()&~(1ull<<24))|((uint64_t(mode%2))<<24));uint64_t before=fpcr();feclearexcept(FE_ALL_EXCEPT);
size_t n=16384;std::vector<float>x(n,0),y(n*2);for(size_t i=0;i<n;++i){uint32_t bits=0;if(c==0)bits=(i%2)?0x80000000:0;if(c==1)bits=(i%2)?0x80000001:1;if(c==2)bits=(i%2)?0x807fffff:0x007fffff;if(c==3)bits=(i%2)?0x80800000:0x00800000;memcpy(&x[i],&bits,4);}if(c==4){x[0]=1;x[1]=-1;}
auto*e=mpc::detail::createEffect(new FatstackSkin(),nullptr);e->dispatcher=&fatstackSkinDispatcher;auto*s=static_cast<FatstackSkin*>(mpc::detail::self(e));s->prepare(48000,37);s->set(1,100);s->set(2,100);s->set(3,36);s->set(4,factor);s->reset();for(size_t p=0;p<n;p+=37){int z=std::min(size_t(37),n-p);float*in[]={x.data()+p,x.data()+p};float*out[]={y.data()+p,y.data()+p+n};e->processReplacing(e,in,out,z);}uint64_t after=fpcr();int flags=fetestexcept(FE_ALL_EXCEPT);uint64_t counters[7]{};s->copyIslandCounters(counters);e->dispatcher(e,effClose,0,0,nullptr,0);std::ofstream f(argv[4],std::ios::binary);f.write((char*)y.data(),y.size()*4);fpcr(initial);std::cout<<"{\"fpcr_before\":"<<before<<",\"fpcr_after\":"<<after<<",\"exception_flags\":"<<flags<<",\"mode_frames\":["<<counters[0]<<","<<counters[1]<<","<<counters[2]<<","<<counters[3]<<"]}";
}
