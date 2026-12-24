#include <dsp_lab/runtime_rational_safety_hold.hpp>
#include <cstdint>
#include <cstdio>
#include <limits>
#include <array>
using H=dsp_lab::runtime::RationalSafetyHold;
using U=unsigned __int128;
U gcd(U a,U b){while(b){U r=a%b;a=b;b=r;}return a;}
struct Oracle {U n=0,d=1;void reset(){n=0;d=1;}void add(std::uint64_t rn,std::uint64_t rd){U g=gcd(d,rn),a=rn/g,b=d/g; n=n*a+U(rd)*b;d=d*a;g=gcd(n,d);n/=g;d/=g;}bool ready()const{return n*4>=d;}};
struct Rate{std::uint64_t n,d;};
constexpr Rate rates[]={{8000,1},{44100,1},{48000,1},{96000,1},{88201,2},{192001,4},{49383,4}};
Rate rateAt(int c,int i){if(c<7)return rates[c];if(c==7)return i<6000?rates[2]:rates[1];if(c==8)return i<1000?rates[0]:rates[3];return i<3000?rates[4]:rates[5];}
bool safeAt(int i){return i!=17003&&i!=37001;}
int main(){std::uint64_t checks=0,errors=0,legacyDiff=0,partitionChecks=0,rejects=0,negativeFloor=0,negativeReset=0,prefix=0,prefixStates=0;
 for(int c=0;c<10;++c){H h;Oracle oracle;std::uint64_t oldFrames=0;Rate prev{0,0}; std::uint64_t pn=0,pd=0;
  for(int i=0;i<50000;++i){auto rate=rateAt(c,i);if(rate.n!=prev.n||rate.d!=prev.d){h.setRate(rate.n,rate.d);oldFrames=0;prev=rate;}
   bool safe=safeAt(i);if(safe){oracle.add(rate.n,rate.d);++oldFrames;}else{oracle.reset();oldFrames=0;}
   bool ok=h.observe(safe);++checks;if(!ok||h.eligible()!=oracle.ready())++errors;
   bool old=oldFrames>=std::uint64_t(double(rate.n)/double(rate.d)*.25);if(old!=h.eligible()){++legacyDiff;if(c>=7)++negativeReset;else ++negativeFloor;}
   if(i<20011)++prefix; if(i==20010){pn=h.remainingNumerator();pd=h.remainingDenominator();}
  }
  H truncated; for(int i=0;i<20011;++i){auto r=rateAt(c,i);truncated.setRate(r.n,r.d);if(!truncated.observe(safeAt(i)))++errors;} ++prefixStates;if(pn!=truncated.remainingNumerator()||pd!=truncated.remainingDenominator())++errors;
  for(int block:{1,37,128,511}){H bulk;Oracle o;int i=0;while(i<50000){Rate r=rateAt(c,i);bulk.setRate(r.n,r.d);int end=std::min(50000,i+block);int j=i;for(;j<end;++j){Rate rr=rateAt(c,j);if(rr.n!=r.n||rr.d!=r.d||!safeAt(j))break;}
    if(j==i){bulk.observe(false);o.reset();++i;}else{bool ok=bulk.appendSafe(std::uint64_t(j-i));for(int k=i;k<j;++k)o.add(r.n,r.d);if(!ok)++errors;i=j;}
    ++partitionChecks;if(bulk.eligible()!=o.ready())++errors;
   }}
 }
 H h;auto n=h.remainingNumerator(),d=h.remainingDenominator();if(!h.setRate(0))++rejects;if(!h.setRate(1,0))++rejects;if(!h.configure(1,0))++rejects;if(n!=h.remainingNumerator()||d!=h.remainingDenominator())++errors;
 h.setRate(1,std::numeric_limits<std::uint64_t>::max());if(!h.appendSafe(2)&&h.remainingNumerator()==n&&h.remainingDenominator()==d)++rejects;
 h.configure(0,1);if(!h.eligible()||!h.appendSafe(std::numeric_limits<std::uint64_t>::max()))++errors;
 char s[1024];std::snprintf(s,sizeof s,"{\"per_frame_checks\":%llu,\"partition_checks\":%llu,\"prefix_observations\":%llu,\"truncated_prefix_state_checks\":%llu,\"errors\":%llu,\"legacy_differences\":%llu,\"fractional_floor_negative\":%llu,\"reset_on_rate_negative\":%llu,\"invalid_overflow_rejections\":%llu}\n",(unsigned long long)checks,(unsigned long long)partitionChecks,(unsigned long long)prefix,(unsigned long long)prefixStates,(unsigned long long)errors,(unsigned long long)legacyDiff,(unsigned long long)negativeFloor,(unsigned long long)negativeReset,(unsigned long long)rejects);std::fputs(s,stdout);std::fputs(s,stderr);return errors||rejects!=4||!negativeFloor||!negativeReset;
}
