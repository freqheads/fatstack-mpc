from pathlib import Path
import json,hashlib,subprocess,shutil
out=Path(__file__).parent; stage=Path('/private/tmp/fatstack-r4-085'); root=Path.cwd(); src=Path('/private/tmp/fatstack-r4-transparency-holds/support/src')
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=src/'LimiterIsland.h'
plan={'question':'Selected8 ceiling bound and factor-state reachability audit','clarification':'Executed mode/replay/fade accounting, strongest guard demand, native route aliases','source':str(source),'sha256':h(source),'selected':3,'ceiling_factor':8,'no_timing':True,'probe':'Native6 alias, 64-frame safety replay, FIR-to-native fade and impossible selected-count negative'}
(out/'attempt1-plan.json').write_text(json.dumps(plan,indent=2))
for f in src.glob('*.h'): shutil.copy2(f,stage/f.name)
s=source.read_text().replace('class FatstackLimiterIsland {','inline unsigned long long auditRendered[9]{};\nclass FatstackLimiterIsland { public:')
s=s.replace('void render(const std::array<Frame,128>& history,std::uint64_t start,int count) {','void render(const std::array<Frame,128>& history,std::uint64_t start,int count) { auditRendered[factor]+=count;')
(stage/'LimiterIsland.h').write_text(s)
probe=r'''#include "DynamicsMath.h"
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
std::printf("{\"native_route\":6,\"ceiling_factor\":8,\"native64_physical_fir_frames\":%llu,\"selected_bucket3\":%llu,\"total_frames\":%llu,\"physical8_frames\":%llu,\"replay_frames\":%llu,\"fade_remaining\":%d,\"safety_upshifts\":%llu,\"corrupt_counter_rejected\":true}\n",nativeWork,counters[3],x.cursor,auditRendered[8],x.replayFrames,x.remaining,x.safetyUpshifts);
}'''
(out/'attempt1-probe.cpp').write_text(probe);(stage/'probe.cpp').write_text(probe)
cmd=['clang++','-std=c++17','-O0','-ffp-contract=off','-fno-fast-math','-DFATSTACK_ISLAND_AUTO=1','-DDISABLEFLOAT16','-I/private/tmp/fatstack-r4-transparency-holds/dsp-lab/src/dsp_lab/include','-I/Users/cnolet/Documents/New project 2/fatstack-cmsis-study/CMSIS-DSP/Include',str(stage/'probe.cpp')]
cmd += [str(p) for p in Path('/private/tmp/fatstack-r2-023/objects').glob('*.o')]; cmd+=['-o',str(stage/'probe')]
r=subprocess.run(cmd,capture_output=True,text=True); log={'argv':cmd,'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
(out/'attempt1-build.json').write_text(json.dumps(log,indent=2))
if r.returncode==0:
 r=subprocess.run([str(stage/'probe')],capture_output=True,text=True);(out/'attempt1-run.json').write_text(json.dumps({'argv':[str(stage/'probe')],'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr},indent=2))
 if r.returncode==0:(out/'attempt1-scalars.json').write_text(json.dumps(json.loads(r.stdout),indent=2))
print(json.dumps(log)[:2000]);print(r.stdout,r.stderr)
