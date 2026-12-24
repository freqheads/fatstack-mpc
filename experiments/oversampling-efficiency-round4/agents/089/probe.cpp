#include <dsp_lab/runtime_cmsis_fir_f32.hpp>
#include <dsp_lab/runtime_prepared_ceiling_bank.hpp>
#include <cstdio>
#include <cstdlib>
#include <new>
#include <cstring>
#include <memory>
static long failAfter=-1; static unsigned calls=0;static bool tracking=false;
void* operator new(std::size_t n){if(tracking)++calls;if(failAfter==0)throw std::bad_alloc();if(failAfter>0)--failAfter;if(void*p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void operator delete(void*p)noexcept{std::free(p);}void operator delete(void*p,std::size_t)noexcept{std::free(p);}
static unsigned checks=0, failures=0,rejections=0,witness=0;
void check(bool b){++checks;if(!b)++failures;}
using K=dsp_lab::runtime::CmsisFirF32;
void seed(K&k,K&r,unsigned stride){std::vector<float> c{.25f,.5f,.25f,.125f};k.configure(c,16,stride);r.configure(c,16,stride);float x[16]{1,-.5f,.25f},a[16]{},b[16]{};check(k.process(x,a,8));check(r.process(x,b,8));check(!std::memcmp(a,b,8/stride*sizeof(float)));}
void compare(K&k,K&r,unsigned stride){float x[16]{.1f,.2f,.3f,.4f},a[16]{},b[16]{};check(k.process(x,a,16));check(r.process(x,b,16));check(!std::memcmp(a,b,16/stride*sizeof(float)));}
struct Path { K k; Path(){k.configure(std::vector<float>{.25f,.5f,.25f,.125f},16);}void reset()noexcept{k.reset();}};
int main(){
 for(unsigned stride:{1u,2u,4u}){K k,r;seed(k,r,stride);float x[32]{},y[32];for(auto&v:y)v=123.f;
 tracking=true;calls=0;check(k.process(nullptr,nullptr,0));check(!k.process(x,y,17));check(!k.process(nullptr,y,16));check(!k.process(x,nullptr,16));rejections+=3;if(stride>1){check(!k.process(x,y,3));++rejections;}tracking=false;check(calls==0);for(float v:y)check(v==123.f);compare(k,r,stride);
 // Failed capacity growth must retain active state.
 failAfter=0;bool caught=false;try{k.reserve(1024);}catch(const std::bad_alloc&){caught=true;}failAfter=-1;check(caught);compare(k,r,stride);
 bool invalid=false;try{k.configure({},16,stride);}catch(const std::invalid_argument&){invalid=true;}check(invalid);compare(k,r,stride);
 invalid=false;try{k.configure(std::vector<float>{1.f},0,stride);}catch(const std::invalid_argument&){invalid=true;}check(invalid);compare(k,r,stride);
 k.reserve(0);k.reserve(16);compare(k,r,stride);
 }
 // Existing same-length coefficient capacity is reused before later state allocation fails.
 {K k,r;seed(k,r,1);std::vector<float> changed{.5f,.25f,.125f,.0625f};failAfter=0;bool caught=false;try{k.configure(changed,1024);}catch(const std::bad_alloc&){caught=true;}failAfter=-1;check(caught);float x[16]{1.f},a[16]{},b[16]{};check(k.process(x,a,16));check(r.process(x,b,16));witness=std::memcmp(a,b,sizeof(a))!=0;check(witness==1);}
 // Prepared path bank guarantees retained selection, permits partial additions.
 {using B=dsp_lab::runtime::PreparedCeilingBank<Path,3>;B bank;auto build=[](std::size_t){return std::make_unique<Path>();};check(bank.prepareThrough(0,build));check(bank.readyCount()==0);check(!bank.select(0));check(bank.prepareThrough(1,build));check(bank.select(0));auto selected=bank.selected();check(!bank.prepareThrough(4,build));check(bank.selected()==selected);check(!bank.select(3));check(bank.selected()==selected);
 failAfter=0;bool caught=false;try{bank.prepareThrough(3,build);}catch(const std::bad_alloc&){caught=true;}failAfter=-1;check(caught);check(bank.readyCount()==1);check(bank.selected()==selected);
 bool nullFailed=!bank.prepareThrough(3,[](std::size_t i){return i==2?std::unique_ptr<Path>{}:std::make_unique<Path>();});check(nullFailed);check(bank.readyCount()==2);check(bank.selected()==selected);check(!bank.get(3));K ref;ref.configure(std::vector<float>{.25f,.5f,.25f,.125f},16);compare(selected->k,ref,1);
 }
 std::fprintf(stderr,"{\"checks\":%u,\"failures\":%u,\"invalid_process_rejections\":%u,\"failed_reconfigure_changes_output\":%u,\"tracked_process_allocations\":%u}\n",checks,failures,rejections,witness,calls);return failures?1:0;
}
