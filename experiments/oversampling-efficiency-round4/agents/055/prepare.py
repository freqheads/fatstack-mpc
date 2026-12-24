from pathlib import Path
import shutil,json,hashlib,difflib
root=Path(__file__).resolve().parent
stage=Path('/private/tmp/fatstack-r4-055')
assert not stage.exists()
stage.mkdir()
src=Path('/private/tmp/fatstack-r4-006/dsp-lab')
shutil.copytree(src,stage/'dsp-lab',ignore=shutil.ignore_patterns('.git','__pycache__','build','dist','*.egg-info'))
probe=r'''#include <dsp_lab/runtime_lived_unsafe_extrema.hpp>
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
'''
(root/'probe.cpp').write_text(probe)
(stage/'dsp-lab/examples/runtime_hot_suspension_witness.cpp').write_text(probe)
doc='''# Hot-run suspension nonrepetition witness\n\nThis private regression example uses the existing `LivedUnsafeExtrema<A,B,N>` API; it adds no replacement mechanism. With finite ordered operands, the caller supplies a monotone unsafe certificate and records every observation. A witness remains unsafe for N observations. The existing implementation defers queues, retains an independent ring, and rebuilds the N-1 preceding observations before the next sequential push. Reset clears observations and counters; there is no allocation or audio latency. The caller owns classification, finite policy and scheduling.\n\nRun `examples/runtime_hot_suspension_witness.cpp` with the private include directory. The fixed 245-observation case lowers a knee during suspended queue updates. At peak expiry, the retained low knee still prevents a safe decision once a small nonzero peak arrives. Comparing only current values loses both windows. The existing implementation must match an explicit 81-entry scan and the incorrect current-only shortcut must fail. This is a negative novelty result, not CPU or audio fidelity evidence.\n'''
p=stage/'dsp-lab/docs/proposals/hot-suspension-nonrepetition.md';p.parent.mkdir(exist_ok=True);p.write_text(doc)
api=stage/'dsp-lab/docs/RUNTIME_DSP.md';before=api.read_text();after=before+'\n\n## Private hot-run suspension regression\n\nSee [the nonrepetition witness](proposals/hot-suspension-nonrepetition.md) and `examples/runtime_hot_suspension_witness.cpp`. This exercises the existing private LivedUnsafeExtrema contract; no new production API is introduced.\n';api.write_text(after)
patch=''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/docs/RUNTIME_DSP.md',tofile='b/docs/RUNTIME_DSP.md'))
for name,content in [('docs/proposals/hot-suspension-nonrepetition.md',doc),('examples/runtime_hot_suspension_witness.cpp',probe)]:patch+=''.join(difflib.unified_diff([],content.splitlines(True),fromfile='/dev/null',tofile='b/'+name))
(root/'dsp-lab.patch').write_text(patch)
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
json.dump({'worker':'055','objective':'Falsify novelty of hot-run queue suspension against006 with adversarial knee retention; no new mechanism or CPU claim','policies':['contraction_off','compiler_default'],'frames':245,'source_tree':str(stage/'dsp-lab'),'inputs':'245 deterministic peak/knee observations defined in probe.cpp; no audio','source_sha256':{'probe.cpp':h(root/'probe.cpp'),'runtime_lived_unsafe_extrema.hpp':h(stage/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_lived_unsafe_extrema.hpp'),'runtime_monotonic_window.hpp':h(stage/'dsp-lab/src/dsp_lab/include/dsp_lab/runtime_monotonic_window.hpp')},'failure_expected':'current-only shortcut returns unsafe-window false-safe decisions'},open(root/'PLAN.json','w'),indent=2)
