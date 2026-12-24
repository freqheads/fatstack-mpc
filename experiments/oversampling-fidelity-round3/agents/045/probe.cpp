#include <cstdio>
#include <deque>
#include <vector>
#include <algorithm>
#include <cmath>
#include "DynamicsMath.h"
struct Expected {int requested,mode,remaining;};
std::vector<Expected> expected;int position=0, mismatches=0,first=-1;int firstActual=0,firstExpected=0;
void trace(int requested,int mode,int remaining){auto e=expected[position];if(requested!=e.requested||mode!=e.mode||remaining!=e.remaining){++mismatches;if(first<0){first=position;firstActual=mode;firstExpected=e.mode;}}++position;}
#include "Instrumented.h"
int main(int argc,char**argv){
 int block=std::atoi(argv[1]),scenario=std::atoi(argv[2]);double rate=std::atof(argv[3]);int ceiling=std::atoi(argv[4]);
 FatstackLimiterIsland island;island.prepare(64,rate);island.reset(ceiling);double bound=island.interpolationBound;
 int hold=int(rate*.25),N=hold+1600;std::vector<double>L(N,.015),R(N,-.004),g(N,1);std::vector<float>K(N,.9f),z(N,0);
 // Independently placed hazard near eligibility, followed by recovery and wake.
 if(scenario==1){L[hold-3]=2.;K[hold+81]=.001f;N=hold*2+1200;L.resize(N,.015);R.resize(N,-.004);g.resize(N,1);K.resize(N,.9f);z.resize(N,0);}
 if(scenario==0)L[hold+517]=2.;
 if(scenario>=5&&scenario<=7){int at=hold+512+(scenario==5?0:scenario==6?63:64);L[at]=2.;K[at+81]=.001f;}

 int resetAt=scenario==2?hold-1:scenario==8?hold+700:-1,rateAt=scenario==3?hold-1:scenario==9?hold+700:-1,ceilingAt=scenario==4?hold-1:scenario==10?hold+700:-1;
 std::deque<double> peaks;std::deque<float> knees;unsigned long long safe=0;int m=ceiling,req=ceiling,rem=0,prev=ceiling;double oracleRate=rate;int c=ceiling;
 for(int i=0;i<N;++i){
  if(i==resetAt){peaks.clear();knees.clear();safe=0;m=req=prev=c;rem=0;}
  if(i==rateAt){oracleRate=rate*2;safe=0;}
  if(i==ceilingAt){c=ceiling==3?1:3;safe=0;m=req=prev=c;rem=0;}
  peaks.push_back(std::max(std::abs(L[i]),std::abs(R[i])));knees.push_back(K[i]);if(peaks.size()>81){peaks.pop_front();knees.pop_front();}
  bool linear=*std::max_element(peaks.begin(),peaks.end())*bound<double(std::min(1.f,*std::min_element(knees.begin(),knees.end())))*.98;
  safe=linear?safe+1:0;req=linear&&safe>=static_cast<unsigned long long>(oracleRate*.25)?c+3:c;
  if(!linear&&m>=4){m=prev=c;rem=0;}
  if(!rem&&m!=req){prev=m;m=req;rem=512;}
  expected.push_back({req,m,rem});if(rem)--rem;
 }
 int cursor=0,part=0;while(cursor<N){if(cursor==resetAt)island.reset(ceiling);if(cursor==rateAt)island.rateChanged(rate*2);if(cursor==ceilingAt)ceiling=ceiling==3?1:3;
  int n=block?block:1+(part*17+11)%64;n=std::min({n,64,N-cursor});for(int event:{resetAt,rateAt,ceilingAt})if(event>cursor)n=std::min(n,event-cursor);
  island.begin(ceiling);island.capture(L.data()+cursor,R.data()+cursor,K.data()+cursor,z.data()+cursor,z.data()+cursor,g.data()+cursor,false,false,n);cursor+=n;++part;
 }
 // Explicit 32-frame base-route latency witness, with untouched ring history.
 auto fast=island.certifiedFrames;auto rebuilds=island.rebuilds;island.reset(0);double ll[64]={},rr[64]={},gg[64];float kk[64],zz[64]={},ol[64],orr[64];std::fill(gg,gg+64,1);std::fill(kk,kk+64,.9f);ll[0]=.25;rr[0]=-.125;
 // Stop controller trace for separate base-route witness.
 position=0;expected.assign(64,{0,0,0});island.begin(0);island.capture(ll,rr,kk,zz,zz,gg,false,false,64);float* outs[]={ol,orr};island.copy(outs,64);int latencyBad=0;for(int i=0;i<64;++i)if(ol[i]!=(i==32?.25f:0.f)||orr[i]!=(i==32?-.125f:0.f))++latencyBad;
 std::printf("{\"fast_frames\":%llu,\"rebuilds\":%llu,\"rate\":%.0f,\"scenario\":%d,\"block\":%d,\"ceiling\":%d,\"frames\":%d,\"mismatches\":%d,\"first\":%d,\"first_actual_mode\":%d,\"first_expected_mode\":%d,\"latency_bad\":%d,\"bound\":%.17g}\n",(unsigned long long)fast,(unsigned long long)rebuilds,rate,scenario,block,c,N,mismatches,first,firstActual,firstExpected,latencyBad,bound);
}
