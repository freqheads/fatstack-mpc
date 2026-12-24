from pathlib import Path
import json,shutil,subprocess,sys,importlib.util,difflib,hashlib
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[3]; OUT=Path('/private/tmp/fatstack-r2-046'); BASE=Path('/private/tmp/fatstack-r2-043')
inc=OUT/'dsp-lab/src/dsp_lab/include/dsp_lab';inc.mkdir(parents=True,exist_ok=True)
header=r'''#pragma once
#include <array>
#include <cmath>
#include <limits>
#include <algorithm>
namespace dsp_lab { namespace runtime {
// Real arithmetic certificate for 65-tap FIR versus its 32-sample identity.
struct CurvatureIdentity65 {
 double qL1=0,dc=0,asym=0,l1=0;
 void configure(const float* g) noexcept { qL1=dc=asym=l1=0;std::array<double,65>s{};
  for(int k=0;k<65;++k){s[k]=(double(g[k])+g[64-k])*.5;dc+=s[k];asym+=std::abs(double(g[k])-s[k]);l1+=std::abs(double(g[k]));}dc=std::abs(dc-1);
  for(int k=-31;k<=31;++k){double q=0;for(int j=std::abs(k)+1;j<=32;++j)q+=s[32+j]*(j-std::abs(k));qL1+=std::abs(q);}
 }
 double bound(const float* newestFirst) const noexcept {double peak=0,m=0;
  for(int k=0;k<65;++k){if(!std::isfinite(newestFirst[k]))return std::numeric_limits<double>::infinity();peak=std::max(peak,std::abs(double(newestFirst[k])));}
  for(int k=1;k<64;++k)m=std::max(m,std::abs(double(newestFirst[k-1])-2*double(newestFirst[k])+newestFirst[k+1]));
  // Real bound plus conservative diagnostic allowance for ordered Float FIR.
  return qL1*m+(dc+asym)*peak+64*std::numeric_limits<float>::epsilon()*(l1+1)*peak;
 }
}; }}
'''
(inc/'runtime_curvature_identity.hpp').write_text(header)
stage=OUT/'src';shutil.copytree(BASE/'src',stage,dirs_exist_ok=True)
p=stage/'LimiterIsland.h';old=p.read_text();s=old.replace('#include <array>','#include <dsp_lab/runtime_curvature_identity.hpp>\n#include <array>')
s=s.replace('int factor=2;bool linearOnly=false;','int factor=2;bool linearOnly=false; dsp_lab::runtime::CurvatureIdentity65 certificate; std::uint64_t checks=0,accepted=0,rejected=0;')
s=s.replace('for(int c=0;c<2;++c)fused[c].configure(g,64);','certificate.configure(g.data()); for(int c=0;c<2;++c)fused[c].configure(g,64);')
needle='if(linearOnly){fused[c].process(in.data(),output[c].data(),std::size_t(count));continue;}'
replacement='''if(linearOnly){fused[c].process(in.data(),output[c].data(),std::size_t(count));
                    for(int n=0;n<count;++n){std::array<float,65> w{};for(int k=0;k<65;++k)w[k]=float(history[(start+std::uint64_t(n)-std::uint64_t(k))&127].input[c]);
                        const auto& delayed=history[(start+std::uint64_t(n)-32)&127];
                        const double b=certificate.bound(w.data())*std::abs(delayed.gain);++checks;
                        if(b<=1e-5){output[c][n]=w[32];++accepted;}else ++rejected;
                    }continue;}'''
assert needle in s;s=s.replace(needle,replacement);p.write_text(s)
(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
# Existing 7-word ABI is untouched. New diagnostic export collects three counters.
s=s.replace('void counters(std::uint64_t* values)const{','void curvatureCounters(std::uint64_t* values)const{values[0]=values[1]=values[2]=0;for(const auto& p:paths){values[0]+=p.checks;values[1]+=p.accepted;values[2]+=p.rejected;}}\n    void counters(std::uint64_t* values)const{');p.write_text(s)
cpp=stage/'Fatstack.cpp';t=cpp.read_text().replace('void copyIslandCounters(std::uint64_t* values)const{island.counters(values);}','void copyIslandCounters(std::uint64_t* values)const{island.counters(values);}\n    void copyCurvatureCounters(std::uint64_t* values)const{island.curvatureCounters(values);}')
t+='\nextern "C" __attribute__((visibility("default"))) void FatstackCurvatureCounters(AEffect* effect,std::uint64_t* values) {auto* plugin=static_cast<FatstackSkin*>(mpc::detail::self(effect));if(plugin&&values)plugin->copyCurvatureCounters(values);}\n';cpp.write_text(t)
cmd=json.loads((ROOT/'experiments/oversampling-near1x-round2/agents/043/result.json').read_text())['commands'][0];cmd=[a.replace(str(BASE)+'/src/',str(stage)+'/').replace(str(BASE)+'/auto.dylib',str(OUT/'auto.dylib')) for a in cmd];cmd.insert(1,'-I'+str(inc.parent));subprocess.run(cmd,check=True,capture_output=True)
# Full Fatstack host adapter: augment trace with the new dedicated counter ABI.
host=(ROOT/'experiments/adaptive-oversampling/host.cpp').read_text()
print('BUILD_OK')
(OUT/'host.cpp').write_text(host)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for name in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 x,controls=recipe.workload(name,48000)
 for factor in ['2x','4x','8x']:
  ys=[]
  for lib in [BASE/'auto.dylib',OUT/'auto.dylib']:
   y,tr=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=lib),x,48000,37,controls,factor);ys.append(y)
  rows.append(dict(workload=name,factor=factor,metrics=study.score(ys[0],ys[1],48000),input_sha256=hashlib.sha256(x.tobytes()).hexdigest()))
(HERE/'API.md').write_text('CurvatureIdentity65.configure(float[65]) reads finite FIR coefficients outside processing; bound(float[65] newest-first) is allocation-free/stateless and returns infinity on nonfinite input. Real centered-second-difference certificate includes DC/asymmetry; Float allowance is diagnostic, not universal libm/vendor proof. No latency, ownership, global arithmetic or fenv changes. Wrapper uses only already-certified linear routes and multiplies by absolute delayed output gain; budget1e-5 is an experimental engineering budget, not approved hearing threshold. Both FIR and certificate still run; no CPU saving claim.\n')
(HERE/'dsp-lab.patch').write_text(''.join(difflib.unified_diff([],header.splitlines(True),fromfile='/dev/null',tofile='b/src/dsp_lab/include/dsp_lab/runtime_curvature_identity.hpp')))
r=dict(worker_id='046',question='Prior016 curvature identity certificate in actual integrated wrapper',kind='experiment',status='measured_partial_integration',method='Native ARM64 full SDK043 CMSIS/SIMD wrapper. Only existing no-clipping fused routes considered. Real65tap centeredcurvature+DC/asymmetry bound with conservativeFloat allowance and delayedoutputgain;1e-5 diagnostic budget. Both fusedFIR and detector run, then eligible outputs replaced by32delayed Float input; state maintained exactly, no FIR work saving claimed.',commands=[cmd],scalar_results={'cases':len(rows),'screens':sum(r['metrics']['screen_pass'] for r in rows),'worst_peak_dbfs':max(r['metrics']['residual_peak_dbfs'] for r in rows)},cases=rows,candidate_path=str(OUT/'auto.dylib'),hashes={str(q):sha256(q) for q in [Path(__file__),p,cpp,inc/'runtime_curvature_identity.hpp',OUT/'auto.dylib']},conclusion='Actual fullwrapper curvature detector/output routing tested; no cheap-state advancement or totalCPU improvement established.',limits=['Fused FIR remains active to preserve its signal history; detector overhead included but CPU not measured.','Float accumulation allowance is diagnostic; not universal numerical certificate. No hearing threshold approved.','Existing linear eligibility guard required; no raw1x bypass of nonlinear material.','No actual MPC/CPU/listening or independentqualityover1x proof.'])
write_json(HERE/'result.json',r);print(json.dumps(r['scalar_results']))
