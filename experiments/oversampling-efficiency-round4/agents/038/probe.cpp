#include <dsp_lab/runtime_detector_permit_cache.hpp>
#include <dsp_lab/runtime_monotonic_window.hpp>
#include <cassert>
#include <cmath>
#include <iostream>
using C=dsp_lab::runtime::DetectorPermitCache;
int main(){unsigned checks=0,invalidations=0,hits=0,negativeHits=0; bool p=false;
 auto check=[&](bool v){++checks;assert(v);};
 C c; auto k=c.key(1,0,64);check(!c.lookup(k,p));check(c.store(k,true));check(c.lookup(k,p)&&p);++hits;
 for(unsigned e=0;e<4;++e){auto old=c.key(1,0,64);check(c.store(old,true));c.invalidate(C::Event(e));++invalidations;check(!c.lookup(old,p)&&!p);check(!c.store(old,true));auto fresh=c.key(1,0,64);check(c.store(fresh,true));check(c.lookup(fresh,p)&&p);++hits;}
 auto old=c.key(2,64,37);check(c.store(old,true));c.setPending(true);check(!c.lookup(old,p));check(!c.store(c.key(2,64,37),true));c.setPending(false);check(!c.store(old,true));check(!c.lookup(old,p));
 auto negative=c.key(3,101,1);check(c.store(negative,false));check(c.lookup(negative,p)&&!p);++negativeHits;
 check(!c.lookup(c.key(4,101,1),p));check(!c.lookup(c.key(3,102,1),p));check(!c.lookup(c.key(3,101,2),p));check(!c.store(c.key(3,0,0),true));check(!c.store(c.key(3,UINT64_MAX,2),true));
 // Actual baseline shared detector window: observations include quiet, hot,
 // silence and opposite-channel transients; compare direct and cached permits.
 dsp_lab::runtime::MonotonicWindow<double,81> peak;
 unsigned directCalls=0,cacheReuses=0,permits=0,denials=0,mismatches=0;
 for(unsigned n=0;n<2048;++n){double l=n%257==0?2.0:0.01;double r=n%509==0?-3.0:0.02;double m=peak.push(std::max(std::abs(l),std::abs(r)));bool direct=m*1.8<0.9*0.98;++directCalls;
  if(n%211==0){c.invalidate(C::Event::control);++invalidations;}
  auto q=c.key(100+n,n,1);check(c.store(q,direct));for(int repeat=0;repeat<3;++repeat){check(c.lookup(q,p));++cacheReuses;if(p!=direct)++mismatches;}if(direct)++permits;else ++denials;
 }
 // Negative control: generation-free cache would accept each stale permit.
 unsigned naiveStaleAccepts=0,guardedStaleAccepts=0;
 for(unsigned e=0;e<4;++e){auto q=c.key(9000+e,0,37);check(c.store(q,true));bool naive=true;c.invalidate(C::Event(e));++invalidations;naiveStaleAccepts+=naive;guardedStaleAccepts+=c.lookup(q,p)&&p;}
 check(naiveStaleAccepts==4);check(guardedStaleAccepts==0);check(mismatches==0);
 std::cout<<"{\"checks\":"<<checks<<",\"event_invalidations\":"<<invalidations<<",\"initial_hits\":"<<hits<<",\"negative_hits\":"<<negativeHits<<",\"direct_observations\":"<<directCalls<<",\"reuses\":"<<cacheReuses<<",\"permits\":"<<permits<<",\"denials\":"<<denials<<",\"mismatches\":"<<mismatches<<",\"naive_stale_accepts\":"<<naiveStaleAccepts<<",\"guarded_stale_accepts\":"<<guardedStaleAccepts<<"}\n";
}
