#include <dsp_lab/runtime_lived_unsafe_extrema.hpp>
#include <array>
#include <algorithm>
#include <cstdio>
int main(){
 using Q=dsp_lab::runtime::LivedUnsafeExtrema<double,float,81>;
 Q q;q.reset();std::array<double,81>a{};std::array<float,81>b{};b.fill(1.f);
 int mismatches=0,shortcutFalseSafe=0,expirationFalseSafe=0,first=-1;
 for(int i=0;i<245;++i){
  // Isolated unsafe peak; knee falls during suspension, then peak expires first.
  double p=i==81?1.0:(i>=163?.02:0.0);
  float k=i==122?.001f:1.f;
  a[i%81]=p;b[i%81]=k;
  double hi=0;float lo=1;for(int j=0;j<81;++j){hi=std::max(hi,a[j]);lo=std::min(lo,b[j]);}
  bool expected=hi<double(std::min(1.f,lo))*.98;
  auto r=q.push(p,k,p>=double(std::min(1.f,k))*.98,true);
  bool actual=!r.forcedNegative&&r.high<double(std::min(1.f,r.low))*.98;
  mismatches+=actual!=expected;
  bool shortcut=p<double(std::min(1.f,k))*.98;
  if(shortcut&&!expected){++shortcutFalseSafe;if(first<0)first=i;}
  if(i>=162&&shortcut&&!expected)++expirationFalseSafe;
 }
 std::printf("{\"frames\":245,\"mismatches\":%d,\"current_only_false_safe\":%d,\"post_peak_expiration_false_safe\":%d,\"first_false_safe\":%d,\"elisions\":%llu,\"rebuilds\":%llu,\"queue_pair_pushes\":%llu}\n",mismatches,shortcutFalseSafe,expirationFalseSafe,first,(unsigned long long)q.elisions,(unsigned long long)q.rebuilds,(unsigned long long)q.queuePushes);
 return mismatches||!expirationFalseSafe||!q.elisions||!q.rebuilds;
}
