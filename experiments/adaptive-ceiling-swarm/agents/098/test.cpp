#include <cstdlib>
#include <new>
#include <cstdio>
#include <cassert>
#include <dsp_lab/allocation_tracker.hpp>
static dsp_lab::diagnostics::RequestedAllocationTracker<16384> ledger;
void* operator new(std::size_t n){void* p=std::malloc(n?n:1);if(!p)throw std::bad_alloc();if(!ledger.allocate(p,n))std::abort();return p;}
void operator delete(void* p)noexcept{if(p){ledger.release(p);std::free(p);}}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete[](void* p)noexcept{::operator delete(p);}
#include "/private/tmp/fatstack-swarm-050/src/Fatstack.cpp"
int main(){
 auto before=ledger.allocationCount();void* (*volatile allocate)(std::size_t)=::operator new;void* positive=allocate(17);assert(ledger.allocationCount()==before+1);::operator delete(positive);
 size_t callbacks=0,frames=0,allocations=0;
 float l[511]={},r[511]={},ol[511]={},orr[511]={};float* in[]={l,r};float* out[]={ol,orr};
 for(double rate:{8000.,48000.,192000.})for(bool adaptive:{false,true}){
 auto* fx=mpc::detail::createEffect(new FatstackSkin(),nullptr);auto* s=static_cast<FatstackSkin*>(mpc::detail::self(fx));s->prepare(rate,128);s->pendingAdaptive=adaptive;s->reset();assert(s->adaptiveGraph==adaptive);
 for(int k=0;k<64;++k){s->set(4,k%4);s->set(1,float(k%11)/10);s->set(2,float(k%7)/6);
 for(int n:{1,37,128,511}){for(int i=0;i<n;++i){l[i]=k<16?0.f:float(.9*std::sin((k*511+i)*.731));r[i]=-l[i];}
 auto count=ledger.allocationCount();fx->processReplacing(fx,in,out,n);allocations+=ledger.allocationCount()-count;++callbacks;frames+=n;}}
 fx->dispatcher(fx,effClose,0,0,nullptr,0);
 }
 printf("{\"graphs\":2,\"rates\":3,\"callbacks\":%zu,\"frames\":%zu,\"processing_cpp_allocations\":%zu,\"positive_control_allocations\":1}\n",callbacks,frames,allocations);assert(allocations==0);
}
