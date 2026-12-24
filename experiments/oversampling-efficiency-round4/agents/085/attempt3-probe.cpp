#include "DynamicsMath.h"
#include "LimiterIsland.h"
#include <cstdio>
#include <cassert>
int main(){FatstackLimiterIsland x;x.prepare(64,48000);x.reset(3);
assert(x.currentRoute()==6&&x.routeWithinCeiling());
// The public route code6 is native, not physical6x or an above-ceiling factor.
double z[64]{},g[64];float k[64],f[64]{};for(int i=0;i<64;++i){g[i]=1;k[i]=.9f;}
x.begin(3);x.capture(z,z,k,f,f,g,false,false,64);
auto nativeWork=auditRendered[8];assert(nativeWork==0);
std::uint64_t counters[7];x.counters(counters);assert(counters[3]==64);
// Failing any conjunct of the compound guard requests the selected8x route.
x.applyObservation({false,3});assert(x.mode==3&&x.previous==3&&x.remaining==0);
assert(x.safetyUpshifts==1&&x.replayFrames==64&&auditRendered[8]==64);
// An eligible native request starts a fade. Physical8x runs the previous branch.
x.applyObservation({true,6});x.change();assert(x.mode==6&&x.previous==3&&x.remaining==512);
FatstackLimiterIsland::Observation observations[1]{{true,6}};
x.writeOffset=0;x.renderSpan(z,z,k,f,f,g,false,false,1,observations);
x.counters(counters);assert(counters[3]==65&&auditRendered[8]==65&&x.remaining==511);
// Counter corruption would imply more selected8 frames than total frames.
auto valid=counters[3]<=x.cursor;auto corrupted=counters[3]+1<=x.cursor;
assert(valid&&!corrupted);assert(x.routeWithinCeiling());
FatstackLimiterIsland q;q.prepare(64,48000);q.reset(3);
auto quiet=q.observeFrame(0,0,.9f);assert(quiet.linear&&quiet.request==6);
auto hot=q.observeFrame(2,-2,.9f);assert(!hot.linear&&hot.request==3);
q.reset(3);int variationRejected=0;for(int n=0;n<100;++n){auto o=q.observeFrame(n%2?.01:-.01,n%2?-.01:.01,.9f);if(!o.linear){assert(o.request==3);++variationRejected;}}assert(variationRejected>0);
q.reset(3);auto invalid=q.observeFrame(INFINITY,0,.9f);assert(!invalid.linear&&invalid.request==3);
std::printf("{\"quiet_native_request\":%d,\"hot_fir_request\":%d,\"subknee_variation_rejections\":%d,\"nonfinite_fir_request\":%d}\n",quiet.request,hot.request,variationRejected,invalid.request);
std::printf("{\"native_route\":6,\"ceiling_factor\":8,\"native64_physical_fir_frames\":%llu,\"selected_bucket3\":%llu,\"total_frames\":%llu,\"physical8_frames\":%llu,\"replay_frames\":%llu,\"fade_remaining\":%d,\"safety_upshifts\":%llu,\"corrupt_counter_rejected\":true}\n",nativeWork,counters[3],x.cursor,auditRendered[8],x.replayFrames,x.remaining,x.safetyUpshifts);
}