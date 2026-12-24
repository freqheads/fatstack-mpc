#include <dsp_lab/runtime_lti_variation_guard.hpp>
#include <dsp_lab/runtime_causal_eligibility_hold.hpp>
#include "GuardbandCoefficients.h"
#include <iostream>
#include <iomanip>
#include <vector>
#include <cassert>
using namespace dsp_lab::runtime;
struct Row{VariationSummary s;bool eligible,permit;std::size_t count;};
std::vector<Row> run(const LtiSecondDifferenceModel&m,int length,bool hot,double floor,std::size_t hold){
 VariationWindow<2,81>w;CausalEligibilityHold h(hold);std::vector<Row> out;
 for(int n=0;n<length;++n){double a=1e-4,b=7.9e-5;if(hot&&n>=28001){a=(n%2?1.2:-1.2);b=-a*.79;}
 auto s=w.push({double(float(a)),double(float(b))});bool e=m.allows(s,2.5e-4,2e-5,floor);out.push_back({s,e,h.push(e),h.count()});}return out;
}
int main(){std::cout<<std::setprecision(17);auto taps=fatstackGuardband::taps(8);std::vector<float>up,down;for(double x:taps){up.push_back(float(x*8));down.push_back(float(x));}auto m=makeLtiSecondDifferenceModel(up,down,8,32);
 for(double floor:{0.,1e-6})for(std::size_t hold:{81ul,12000ul}){
 auto prefix=run(m,28001,false,floor,hold),quiet=run(m,28200,false,floor,hold),hot=run(m,28200,true,floor,hold);int mismatches=0;for(int n=0;n<28001;++n)for(const auto* other:{&quiet,&hot}){auto&a=prefix[n];auto&b=(*other)[n];mismatches+=a.s.peak!=b.s.peak||a.s.slope!=b.s.slope||a.s.curvature!=b.s.curvature||a.eligible!=b.eligible||a.permit!=b.permit||a.count!=b.count;}
 int hotPermits=0;for(int n=28001;n<28200;++n)hotPermits+=hot[n].permit;
 assert(mismatches==0&&prefix.back().permit&&quiet[28001].permit&&!hot[28001].permit&&hotPermits==0);
 std::cout<<"{\"kind\":\"late_hot\",\"floor\":"<<floor<<",\"hold\":"<<hold<<",\"prefix_frames\":28001,\"prefix_mismatches\":"<<mismatches<<",\"prior_permit\":"<<prefix.back().permit<<",\"postevent_quiet_permit\":"<<quiet[28001].permit<<",\"postevent_hot_permit\":"<<hot[28001].permit<<",\"hot_permits_199\":"<<hotPermits<<",\"event_bound\":"<<m.errorBound(hot[28001].s)<<"}\n";
 }
 // Independent negative control: deliberately pooled future peak repairs an earlier rejection.
 auto frame=[](int n){double v=.0001*std::exp(.025*n);if(n==0)v+=.0001*.0004;return std::array<double,2>{double(float(v)),double(float(v*.79))};};
 VariationWindow<2,81>w;CausalEligibilityHold h(81);int priorBad=0;for(int n=-2400;n<0;++n){bool e=m.allows(w.push(frame(n)),2.5e-4,2e-5);h.push(e);if(n>=-2000&&!e)++priorBad;}bool prior=h.count()==81;auto now=w.push(frame(0));VariationAccumulator<2>pool;for(int n=-80;n<64;++n)pool.push(frame(n));bool own=m.allows(now,2.5e-4,2e-5),pooled=m.allows(pool.value(),2.5e-4,2e-5);assert(prior&&priorBad==0&&!own&&pooled);
 std::cout<<"{\"kind\":\"future_peak_negative\",\"prior_2000_rejections\":"<<priorBad<<",\"prior_hold_eligible\":"<<prior<<",\"causal_event_allows\":"<<own<<",\"pooled_future_allows\":"<<pooled<<",\"causal_bound\":"<<m.errorBound(now)<<",\"pooled_bound\":"<<m.errorBound(pool.value())<<"}\n";
 CausalEligibilityHold zero(0),two(2);assert(zero.push(true)&&!zero.push(false));assert(!two.push(true)&&two.push(true)&&!two.push(false));two.reset();assert(two.count()==0);
}
