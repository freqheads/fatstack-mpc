"""Private shared cubic tanh evaluator; correctness only, no clocks."""
from pathlib import Path
import shutil,subprocess,json,sys,importlib.util,difflib,hashlib
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=Path('/private/tmp/fatstack-r2-016');OUT.mkdir(exist_ok=True)
shared=OUT/'dsp-lab'; inc=shared/'src/dsp_lab/include/dsp_lab';inc.mkdir(parents=True,exist_ok=True)
header=r'''#pragma once
#include <array>
#include <cmath>
#include <algorithm>
#include <dsp_lab/runtime_dynamics.hpp>
namespace dsp_lab::runtime {
// Float normalized saturation shortcut; no allocation.
// Lower arguments and NaN retain std::tanh; caller retains softclip mapping.
class TanhPlateau {
public:
    float operator()(float input) const noexcept {
        if(input>=10.f)return 1.f;
        if(input<=-10.f)return -1.f;
        return std::tanh(input);
    }
};
template<class Tanh> inline float softClipWithTanh(float input,float knee,const Tanh& tanh) noexcept {
    input=finiteSaturate(input);knee=std::isfinite(knee)?std::clamp(knee,0.f,1.f):1.f;
    if(std::abs(input)<knee)return input;float span=1.f-knee;
    if(!(span>0.f))return std::clamp(input,-1.f,1.f);
    float above=(std::abs(input)-knee)/span;
    return std::copysign(std::fma(tanh(above),span,knee),input);
}
}
'''
(inc/'runtime_tanh_plateau.hpp').write_text(header)
shutil.copy('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp',inc/'runtime_fir_f32.hpp')
doc=shared/'docs/api/runtime_tanh_plateau.md';doc.parent.mkdir(parents=True,exist_ok=True);doc.write_text("""# TanhPlateau private proposal
Float input/output, dimensionless argument. abs(x)>=10 returns signed1; lower and NaN use std::tanh. Stateless, no allocation, zero latency/reset/ownership needs; constructor is trivial. No production floating-point flags changed. Correctly rounded mathematical tanh at abs(x)>=10 is1 since1-tanh10<2exp(-20)<half the Float spacing below1. This analytical condition does not prove arbitrary platform libm behavior. Native bounded/exhaustive-local tests quantify platform equality; no universal implementation claim. Example: TanhPlateau t; t(10.f)==1.f. softClipWithTanh retains actual finite/knee sanitization and explicit Float fma span mapping; do not substitute a hardclip law before normalized argument reaches10.
""")
stage=OUT/'src';shutil.copytree('/private/tmp/fatstack-r2-001/src',stage,dirs_exist_ok=True)
p=stage/'LimiterIsland.h';old=p.read_text();new=old.replace('#include <array>','#include <dsp_lab/runtime_tanh_plateau.hpp>\ninline const dsp_lab::runtime::TanhPlateau fatstackIslandTanhTable;\n#include <array>').replace('fatstackDynamics::softClip(x,knee)','dsp_lab::runtime::softClipWithTanh(x,knee,fatstackIslandTanhTable)');p.write_text(new)
(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
test=shared/'tests/cpp/tanh_lut.cpp';test.parent.mkdir(parents=True,exist_ok=True)
test.write_text(r'''#include <dsp_lab/runtime_tanh_plateau.hpp>
#include <cstdio>
#include <cassert>
#include <limits>
#include <cstring>
int main(){dsp_lab::runtime::TanhPlateau t;double primitive=0,clip=0;unsigned long long nonexact=0,checked=0;assert(std::tanh(8.f)!=1.f);for(unsigned bits=0x41200000;bits<=0x41800000;++bits){float x;std::memcpy(&x,&bits,4);assert(std::tanh(x)==1.f);assert(t(x)==std::tanh(x));++checked;}for(unsigned bits=0x41200000;bits<0x7f800000;bits+=997){float x;std::memcpy(&x,&bits,4);assert(std::tanh(x)==1.f);assert(t(x)==std::tanh(x));++checked;}for(int i=-1000000;i<=1000000;++i){float x=float(i)*.00002f;primitive=std::max(primitive,double(std::abs(t(x)-std::tanh(x))));for(float k:{0.f,.1f,.9f,.999f,1.f}){float a=dsp_lab::runtime::softClip(x,k),b=dsp_lab::runtime::softClipWithTanh(x,k,t);clip=std::max(clip,double(std::abs(a-b)));if(a!=b)++nonexact;assert(std::isfinite(b));}}printf("{\"primitive_max_abs_error\":%.17g,\"softclip_max_abs_error\":%.17g,\"softclip_nonexact\":%llu,\"plateau_checks\":%llu}\n",primitive,clip,nonexact,checked);}
''')
original=json.loads((ROOT/'experiments/oversampling-near1x-round2/agents/001/result.json').read_text()); cmds=[]
base=original['commands'][0];common=base[:base.index(str(Path('/private/tmp/fatstack-r2-001/dsp-lab/tests/cpp/fir_f32.cpp')))];common=[v.replace('/private/tmp/fatstack-r2-001/dsp-lab','/private/tmp/fatstack-r2-016/dsp-lab') for v in common]
cmd=common+[str(test),'-o',str(OUT/'contracts')];cmds.append(cmd);subprocess.run(cmd,check=True,capture_output=True);primitive=json.loads(subprocess.check_output([str(OUT/'contracts')]))
for name,oldcmd in [('manual',original['commands'][1]),('auto',original['commands'][2])]:
 cmd=[v.replace('/private/tmp/fatstack-r2-001','/private/tmp/fatstack-r2-016') for v in oldcmd];cmds.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for workload in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake'):
 x,controls=recipe.workload(workload,48000)
 for factor in ('1x','2x','4x','8x'):
  ref,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r2-001/manual.dylib')),x,48000,37,controls,factor)
  y,trace=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'manual.dylib'),x,48000,37,controls,factor)
  rows.append(dict(workload=workload,factor=factor,block=37,input_sha256=hashlib.sha256(x.tobytes()).hexdigest(),metrics=study.score(ref,y,48000),trace=trace))
for workload in ('busy_transients','quiet_to_hot'):
 x,controls=recipe.workload(workload,48000)
 ref,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-r2-001/auto.dylib')),x,48000,511,controls,'8x')
 y,trace=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'auto.dylib'),x,48000,511,controls,'8x')
 rows.append(dict(workload=workload,factor='Auto8',block=511,input_sha256=hashlib.sha256(x.tobytes()).hexdigest(),metrics=study.score(ref,y,48000),trace=trace))
patch=''
for f in (inc/'runtime_tanh_plateau.hpp',doc,test):patch+=''.join(difflib.unified_diff([],f.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+f.relative_to(shared).as_posix()))
(HERE/'dsp-lab.patch').write_text(patch)
result=dict(worker_id='016',question='Per-highsample Float plateau shortcut only in high-rate clipper',kind='experiment',status='implemented_and_tested',method='Normalized abs(tanh argument)>=10 returns signed1, else exact stdtanh. Preserve original softclip span/knee Float FMA. Private001Float32 fullwrapper; complete records no fit/crop; native AppleARM64.',commands=cmds,scalar_results=dict(primitive=primitive,cases=len(rows),screen_passes=sum(r['metrics']['screen_pass'] for r in rows),worst_peak_dbfs=max(r['metrics']['residual_peak_dbfs'] for r in rows),off_exact=all(r['metrics']['unequal_float_words']==0 for r in rows if r['factor']=='1x')),cases=rows,candidate_paths=dict(manual=str(OUT/'manual.dylib'),auto=str(OUT/'auto.dylib'),stage=str(stage),shared_include=str(inc.parent)),hashes={str(f):sha256(f) for f in (p,inc/'runtime_tanh_plateau.hpp',test,OUT/'contracts',OUT/'manual.dylib',OUT/'auto.dylib',Path(__file__))},conclusion='Native AppleARM64 bounded primitive and fullwrapper evaluation; zero observed Float-word change, no universal libm/CPU/quality-over1x claim.',limits=['No CPU clocks, no MPC/hardware/listening. Root must measure fullcallback serially.','Exhaustive argument Float bits10..16 and stride997 throughFLTMAX plus sampled clipper controls establish bounded platform equality, not every platform/libm/rounding mode. Mathematical tanh correctly rounds1 above10; libm correctness not assumed universal.','No independently improved reference measurement, no integrated ceilings/versionedgraph/state proof.','Current shared filter/upstream compressor alias bias unchanged. No production defaults or pins changed.'])
write_json(HERE/'result.json',result);print(json.dumps(result['scalar_results']))
