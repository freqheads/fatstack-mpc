#define FATSTACK_FIR_BACKEND 0
#define FATSTACK_ISLAND_AUTO 1
#include "DynamicsMath.h"
#include "Baseline.h"
#include "Candidate.h"
#include "Unsafe.h"
#include <iostream>
#include <cassert>
struct Result {int misses=0,cases=0;};
template<class T> Result run(){Result result;
 for(int phase=0;phase<8;++phase)for(int at=0;at<16;++at)for(int channel=0;channel<2;++channel){
  T island;island.prepare(16,8000);island.reset(3); double l[16]{},r[16]{},gain[16];float k[16],legacy[16]{};
  std::fill(gain,gain+16,1);std::fill(k,k+16,.9f);
  for(int i=0;i<192+phase;++i){island.begin(3);island.capture(l,r,k,legacy,legacy,gain,true,false,16);}
  assert(island.selectedMode()==1);
  (channel?r:l)[at]=2.;island.begin(3);island.capture(l,r,k,legacy,legacy,gain,true,false,16);
  result.cases++;if(island.selectedMode()!=3)result.misses++;
 }return result;
}
int main(){auto a=run<Baseline>(),b=run<Candidate>(),c=run<Unsafe>();std::cout<<"{\"cases_per_variant\":"<<a.cases<<",\"baseline_missed_immediate_upshifts\":"<<a.misses<<",\"cached_history_missed_immediate_upshifts\":"<<b.misses<<",\"unsafe_sparse_current_missed_immediate_upshifts\":"<<c.misses<<",\"history_scan_period_captures\":8,\"history_scans_avoided_fraction\":0.875}"; assert(a.misses==0&&b.misses==0&&c.misses>0);}
