#include <dsp_lab/runtime_route_ledger.hpp>
#include <iostream>
#include <cstdint>
#include <cstdlib>
#include <sstream>
using Ledger=dsp_lab::runtime::RouteLedger<7,2>;
std::uint64_t checks=0, failures=0, partial=0, stale=0, pending=0, safetyLive=0,safetyCold=0,resets=0,frames=0,negativePending=0,negativeStereo=0;
void check(bool b){++checks;if(!b)++failures;}
// Independent declarative FSM oracle: explicit idle/fading from/to state.
struct Oracle {
 unsigned from=4,to=4,want=4;int left=0;
 void reset(){from=to=want=4;left=0;}
};
int main(){
 for(int block:{1,37,128,511}) {
 Ledger d;Oracle o;std::uint64_t epoch=1;check(d.reset(4,epoch));
 for(int base=0;base<20011;base+=block)for(int f=base;f<base+block && f<20011;++f){
   if(f && f%541==0){++epoch;check(d.reset(4,epoch));o.reset();++resets;}
   unsigned request=unsigned((f/13)%7);bool unsafe=(f%97)==19;unsigned safety=1+unsigned((f/313)%3);
   bool fade=o.left>0;unsigned warm=0;bool start=false,cancel=false;
   o.want=request;
   if(unsafe){bool live=(o.to==safety)||(fade && o.from==safety);live?++safetyLive:++safetyCold;warm=live?0:1u<<safety;o.from=o.to=o.want=safety;o.left=0;cancel=true;}
   else if(!fade && o.to!=request){o.from=o.to;o.to=request;o.left=7;warm=1u<<request;start=true;}
   const unsigned required=(1u<<o.to)|(o.left?1u<<o.from:0);
   auto a=d.begin(request,fade,unsafe,safety,epoch,f);
   check(a.valid && a.current==o.to && a.previous==o.from && a.pending==o.want && a.warm==warm && a.startFade==start && a.cancelFade==cancel && a.required==required);
   check(!d.begin(request,fade,false,safety,epoch,f).valid);
   check(!d.finish());
   if(fade && !unsafe && request!=o.to){++pending;if(!(required&(1u<<request)))++negativePending;}
   check(!d.submit(o.to,0,epoch-1,f));check(!d.submit(o.to,0,epoch,f+1));stale+=2;
   for(unsigned r=0;r<7;++r)if(required&(1u<<r))check(d.submit(r,0,epoch,f));
   check(!d.finish());++partial;++negativeStereo;
   for(unsigned r=0;r<7;++r)if(required&(1u<<r))check(d.submit(r,1,epoch,f));
   check(!d.submit(7,1,epoch,f));check(!d.submit(o.to,2,epoch,f));
   check(d.finish());check(!d.finish());check(!d.submit(o.to,1,epoch,f));
   if(o.left)--o.left;++frames;
 }
 }
 // Reset aborts an unfinished stereo frame and rejects its epoch proof.
 Ledger r;check(r.reset(4,100));auto a=r.begin(1,false,false,3,100,77);check(a.valid);check(r.submit(1,0,100,77));check(r.reset(4,101));check(!r.submit(1,1,100,77));check(!r.finish());check(!r.begin(1,false,false,3,100,77).valid);check(!r.reset(7,102));check(r.begin(4,false,false,3,101,0).valid);check(r.submit(4,0,101,0));check(r.submit(4,1,101,0));check(r.finish());
 std::ostringstream os; os<<"{\"checks\":"<<checks<<",\"failures\":"<<failures<<",\"frames\":"<<frames<<",\"partial_channel_rejections\":"<<partial<<",\"stale_proof_rejections\":"<<stale<<",\"pending_requests\":"<<pending<<",\"safety_live\":"<<safetyLive<<",\"safety_cold\":"<<safetyCold<<",\"resets\":"<<resets<<",\"pending_lane_negative_witnesses\":"<<negativePending<<",\"left_only_negative_witnesses\":"<<negativeStereo<<"}\n";
 std::cout<<os.str();std::cerr<<os.str();
 return failures?1:0;
}
