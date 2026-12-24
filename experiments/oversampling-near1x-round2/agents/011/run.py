"""Constant high-rate clip-output FIR shortcut; correctness only."""
from pathlib import Path
import shutil,subprocess,json,sys,importlib.util,difflib,hashlib
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=Path('/private/tmp/fatstack-r2-011');OUT.mkdir(exist_ok=True)
shared=OUT/'dsp-lab';inc=shared/'src/dsp_lab/include/dsp_lab';inc.mkdir(parents=True,exist_ok=True)
base=Path('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp');old=base.read_text()
method=r'''    // Fast path only if every retained history word equals the explicit input.
    // False leaves state/output untouched; caller then uses process().
    bool processSteadyConstant(float value,float* output,std::size_t count) noexcept {
        if(coeffs_.empty() || count>maximum_ || count%stride_)return false;
        if(!count)return true;
        if(!output)return false;
        const auto history=coeffs_.size()-1;
        for(std::size_t k=0;k<history;++k)if(std::memcmp(&state_[k],&value,sizeof(float)))return false;
        float result=0;
        for(std::size_t k=0;k<coeffs_.size();++k)result+=value*coeffs_[k];
        std::fill_n(output,count/stride_,result);
        std::fill_n(state_.data(),history,value);
        return true;
    }
'''
new=old.replace('    bool process(const float* input,float* output,std::size_t count) noexcept {',method+'    bool process(const float* input,float* output,std::size_t count) noexcept {',1)
header=inc/'runtime_fir_f32.hpp';header.write_text(new)
stage=OUT/'src';shutil.copytree('/private/tmp/fatstack-r2-001/src',stage,dirs_exist_ok=True)
p=stage/'LimiterIsland.h';prior=p.read_text();updated=prior.replace('down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));', '''// Exact high-rate plateau must include the complete current block AND history.
                const auto size=std::size_t(count*factor);
                const float constant=hi[0];
                bool same=constant==1.f||constant==-1.f;
                for(std::size_t i=1;same&&i<size;++i)same=hi[i]==constant;
                if(!same || !down[c].processSteadyConstant(constant,output[c].data(),size))
                    down[c].process(hi.data(),output[c].data(),size);''');assert updated!=prior;p.write_text(updated)
(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(prior.splitlines(True),updated.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
doc=shared/'docs/api/steady_constant_fir.md';doc.parent.mkdir(parents=True,exist_ok=True);doc.write_text('''# FirF32::processSteadyConstant(value, output, count)
Private API extending001. Caller certifies all count incoming samples equal value bitwise; count/high-rate samples, output count/stride. False leaves state/output untouched. True advances complete history and produces same newest-first Float MAC as process under strict contraction-off, including signed-zero eligibility. No allocation/latency; configure/reset/reserve inherited. Require finite constant (adapter uses only exact ±1 clip endpoints); nonfinite API inputs unqualified. Example: after a constant history, try this call; false falls back to process(actualBlock,...). Checking only current block is unsafe. The wrapper still upsamples/clips, so there is no assumed interpolation plateau or skipped detector cost. API rescans history, evaluates one exact MAC, fills output and retained history. No CPU benefit claimed.
''')
test=shared/'tests/cpp/steady_constant.cpp';test.parent.mkdir(parents=True,exist_ok=True);test.write_text(r'''#include <dsp_lab/runtime_fir_f32.hpp>
#include <cstdio>
#include <cassert>
#include <cmath>
int main(){unsigned checks=0,hits=0,negative=0;for(unsigned stride:{1u,2u,4u,8u})for(int taps:{1,3,33,257}){std::vector<float> c(taps);for(int k=0;k<taps;++k)c[k]=float(std::sin(k*.79)/(k+1));dsp_lab::runtime::FirF32 a,b;a.configure(c,512,stride);b.configure(c,512,stride);std::vector<float> x(512),y(512),z(512);for(int turn=0;turn<64;++turn){float value=turn<20?1.f:turn<40?-1.f:turn<50?0.f:1.f;std::fill(x.begin(),x.end(),value);auto n=std::size_t((turn%8+1)*stride);a.process(x.data(),y.data(),n);bool hit=b.processSteadyConstant(value,z.data(),n);if(!hit)b.process(x.data(),z.data(),n);else++hits;assert(!std::memcmp(y.data(),z.data(),n/stride*sizeof(float)));++checks;if(turn==0&&taps>1){float wrong=0;for(float v:c)wrong+=value*v;if(wrong!=y[0])++negative;}if(turn==31){a.reserve(1024);b.reserve(1024);}if(turn==47){a.reset();b.reset();}}}printf("{\"cases\":%u,\"shortcut_hits\":%u,\"unsafe_no_history_negative_controls\":%u}\n",checks,hits,negative);}
''')
original=json.loads((ROOT/'experiments/oversampling-near1x-round2/agents/001/result.json').read_text());cmds=[]
basecmd=original['commands'][0];common=basecmd[:basecmd.index('/private/tmp/fatstack-r2-001/dsp-lab/tests/cpp/fir_f32.cpp')];common=[v.replace('/private/tmp/fatstack-r2-001/dsp-lab',str(shared)) for v in common];cmd=common+[str(test),'-o',str(OUT/'contracts')];cmds.append(cmd);subprocess.run(cmd,check=True,capture_output=True);contracts=json.loads(subprocess.check_output([str(OUT/'contracts')]))
for name,oldcmd in [('manual',original['commands'][1]),('auto',original['commands'][2])]:
 cmd=[v.replace('/private/tmp/fatstack-r2-001',str(OUT)) for v in oldcmd];cmds.append(cmd);subprocess.run(cmd,check=True,capture_output=True)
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
patch=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp',tofile='b/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp'))
for f in (doc,test):patch+=''.join(difflib.unified_diff([],f.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+f.relative_to(shared).as_posix()))
(HERE/'dsp-lab.patch').write_text(patch)
result=dict(worker_id='011',question='Constant saturated high-rate output FIR state advancement shortcut',kind='experiment',status='implemented_and_tested',method='Actual postclip ±1 current block AND retained FIR history certification; cache one ordered FloatMAC then filloutputs/history. NativeAppleARM64 completeSDKwrapper001 precision; nofit/crop.',commands=cmds,scalar_results=dict(contracts=contracts,cases=len(rows),screen_passes=sum(r['metrics']['screen_pass'] for r in rows),unequal_float_words=sum(r['metrics']['unequal_float_words'] for r in rows)),cases=rows,candidate_paths=dict(manual=str(OUT/'manual.dylib'),auto=str(OUT/'auto.dylib'),stage=str(stage),shared_include=str(inc.parent)),hashes={str(f):sha256(f) for f in (p,header,test,OUT/'contracts',OUT/'manual.dylib',OUT/'auto.dylib',Path(__file__))},conclusion='Bounded generic plateau-entry/exit/reset/reserve contracts and fullwrapper exactness; no CPU benefit established. Unsafe current-only shortcut negative controls retained.',limits=['NoCPUtimings/hardware/listening; rootmustmeasure totalcallback including eligibility scan.','Wrapper still renders interpolation and tanh for allsamples; only steady decimation MAC reuse, so not general saturatedpathbypass.','Fullwrapper naturalworkloads may never reach certified constantplateau; genericcontracts guarantee exercisedhits but no wrapperhitcount claimed.','No improvedindependentreference/ceilings/versionedstate qualification.','Privateproposal needs broaderAPI/package acceptance; strictFloatMACpolicy required.'])
write_json(HERE/'result.json',result);print(json.dumps(result['scalar_results']))
