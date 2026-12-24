from pathlib import Path
import json,shutil,subprocess,sys,importlib.util,difflib,hashlib
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=Path('/private/tmp/fatstack-r2-041');BASE=Path('/private/tmp/fatstack-r2-043')
OUT.mkdir(exist_ok=True);shared=OUT/'dsp-lab';inc=shared/'src/dsp_lab/include/dsp_lab';inc.mkdir(parents=True,exist_ok=True)
original={}
for name in ['runtime_cmsis_fir_f32.hpp','runtime_fir_f32.hpp']:
 s=Path('/private/tmp/fatstack-r2-023/dsp-lab/src/dsp_lab/include/dsp_lab')/name;original[name]=s.read_text();(inc/name).write_text(original[name])
p=inc/'runtime_cmsis_fir_f32.hpp';s=p.read_text().replace('#include <dsp/filtering_functions.h>','#include <dsp/filtering_functions.h>\n#include <cstring>');needle='    void reset() noexcept';method='''    bool copySignalStateFrom(const CmsisFirF32& other) noexcept {
        if(maximum_!=other.maximum_ || stride_!=other.stride_ || reversed_.size()!=other.reversed_.size() || std::memcmp(reversed_.data(),other.reversed_.data(),reversed_.size()*sizeof(float))!=0 || state_.size()!=other.state_.size())return false;
        std::copy(other.state_.begin(),other.state_.end(),state_.begin());return true;
    }
''';s=s.replace(needle,method+needle);p.write_text(s)
p=inc/'runtime_fir_f32.hpp';s=p.read_text();needle='    void reset() noexcept {for(auto& phase:phases_)';method='''    bool copySignalStateFrom(const PolyphaseFirF32& other) noexcept {
        if(maximum_!=other.maximum_ || phases_.size()!=other.phases_.size())return false;
        for(std::size_t i=0;i<phases_.size();++i)if(!phases_[i].copySignalStateFrom(other.phases_[i]))return false;
        return true;
    }
''';assert needle in s;s=s.replace(needle,method+needle);p.write_text(s)
stage=OUT/'src';shutil.copytree(BASE/'src',stage,dirs_exist_ok=True);p=stage/'LimiterIsland.h';old=p.read_text();new=old.replace('#include <array>','#include <cstring>\n#include <array>')
new=new.replace('int factor=2;bool linearOnly=false;','int factor=2;bool linearOnly=false;bool equalSinceReset=true;std::uint64_t sharedFrames=0;')
new=new.replace('void reset(){for(int c=0;c<2;++c)','void reset(){equalSinceReset=true;sharedFrames=0;for(int c=0;c<2;++c)')
needle='            for(int c=0;c<2;++c){\n                std::array<float,64> in{};'
replacement='''            // Equality is tracked from reset across EVERY render, including warm/replay.
            // Float conversion is precisely the FIR input contract; signed zeros differ.
            if(equalSinceReset)for(int n=0;n<count;++n){float l=float(history[(start+n)&127].input[0]),r=float(history[(start+n)&127].input[1]);
                if(std::memcmp(&l,&r,sizeof(float))!=0){equalSinceReset=false;break;}}
            for(int c=0;c<2;++c){
                if(c==1 && equalSinceReset){
                    bool copied=linearOnly?fused[1].copySignalStateFrom(fused[0]):
                        (up[1].copySignalStateFrom(up[0])&&down[1].copySignalStateFrom(down[0]));
                    if(copied){sharedFrames+=count;std::copy(output[0].begin(),output[0].begin()+count,output[1].begin());continue;}
                    equalSinceReset=false;
                }
                std::array<float,64> in{};'''
assert needle in new;new=new.replace(needle,replacement);new=new.replace('    void counters(std::uint64_t* values)const','    std::uint64_t monoSharedFrames() const {std::uint64_t sum=0;for(const auto& p:paths)sum+=p.sharedFrames;return sum;}\n    void counters(std::uint64_t* values)const');p.write_text(new)
q=stage/'Fatstack.cpp';q.write_text(q.read_text().replace('    void copyIslandCounters(', '    std::uint64_t monoSharedFrames() const{return island.monoSharedFrames();}\n    void copyIslandCounters('))
(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
r=json.loads((ROOT/'experiments/oversampling-near1x-round2/agents/043/result.json').read_text());cmd=[v.replace(str(BASE)+'/src',str(stage)).replace(str(BASE)+'/auto.dylib',str(OUT/'auto.dylib')) for v in r['commands'][0]];cmd.insert(1,'-I'+str(inc.parent));subprocess.run(cmd,check=True,capture_output=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for name in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake','mono_hot','decorrelate','signed_zero','antiphase']:
 x,controls=recipe.workload('busy_transients' if name in ['mono_hot','decorrelate','signed_zero','antiphase'] else name,48000)
 if name in ['mono_hot','decorrelate','signed_zero','antiphase']:
  x[:,1]=x[:,0]
  if name=='decorrelate': x[len(x)//3:2*len(x)//3,1]=-x[len(x)//3:2*len(x)//3,1]
  if name=='signed_zero':x[:128,0]=0.;x[:128,1]=-0.
  if name=='antiphase':x[:,1]=-x[:,0]
 for factor in ['1x','2x','4x','8x']:
  y,t=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'auto.dylib'),x,48000,37,controls,factor,True)
  b,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=BASE/'auto.dylib'),x,48000,37,controls,factor,True)
  rows.append({'workload':name,'factor':factor,'metrics':study.score(b,y,48000),'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'trace':t})
doc=shared/'docs/api/runtime_signal_state_copy.md';doc.parent.mkdir(parents=True,exist_ok=True);doc.write_text('''# Private signal-state copy proposal
`bool CmsisFirF32::copySignalStateFrom(const CmsisFirF32&) noexcept` requires identical coefficients, maximum capacity, stride and state dimensions, returning false without copying if incompatible. Copies owned state bytes into existing owned storage; never replaces CMSIS pState/pCoeffs pointers, allocates, or copies ownership. Explicit same configurations required; self-copy allowed. No coefficient or latency change. `PolyphaseFirF32<Kernel>::copySignalStateFrom` requires matching phase count/capacity and compatible kernels. It copies phases in order; a later failure may leave an earlier phase changed, so caller must guarantee identical configuration. Scratch is temporary, overwritten before use and not signal state. No concurrency allowed. Example: configure two identical kernels; process left; right.copySignalStateFrom(left); process divergent future input independently. DSP Lab full suite/package acceptance pending.
''')
patch=''
for name in original:patch+=''.join(difflib.unified_diff(original[name].splitlines(True),(inc/name).read_text().splitlines(True),fromfile='a/src/dsp_lab/include/dsp_lab/'+name,tofile='b/src/dsp_lab/include/dsp_lab/'+name))
patch+=''.join(difflib.unified_diff([],doc.read_text().splitlines(True),fromfile='/dev/null',tofile='b/docs/api/runtime_signal_state_copy.md'));(HERE/'dsp-lab.patch').write_text(patch)
result={'worker_id':'041','question':'Exact mono shared nonlinear rendering with full signal-state handover','kind':'experiment','status':'implemented_and_tested','method':'Whole current CMSIS/SIMD043 SDK wrapper. Eligibility is Float-input WORD equality from path reset over every render including replay; once divergence occurs path conservatively remains stereo until reset. Shared mono render copies owned signal-state into right kernels allocation-free; no shallow CMSIS pointer copy. Antiphase optimization deliberately absent. Full original stereo records, no fitting or deletion.','commands':[cmd], 'scalar_results':{'cases':len(rows),'screens':sum(v['metrics']['screen_pass'] for v in rows),'unequal_float_words':sum(v['metrics']['unequal_float_words'] for v in rows)},'cases':rows,'candidate_path':str(OUT/'auto.dylib'),'hashes':{'source':sha256(p),'binary':sha256(OUT/'auto.dylib'),'wrapper_source':sha256(stage/'Fatstack.cpp'),'recipe':sha256(Path(__file__)),'cmsis_header':sha256(inc/'runtime_cmsis_fir_f32.hpp'),'fir_header':sha256(inc/'runtime_fir_f32.hpp')},'limits':['No CPU timing, natural eligibility frequency or performance benefit claim. State copying/eligibility checks count toward future whole-callback CPU.','Native AppleARM64 only; no MPC/ARM32 execution/listening proof.','Conservative once-diverged path does not re-enter mono until reset; antiphase remains ordinary stereo including signed-zero concerns.','No independent quality-over1x result; exact comparison preserves043 approximation/filter/upstream alias limitations.','Signal-state copy generic contracts/full SDK legacy followup pending in this bounded package.']};write_json(HERE/'result.json',result);print(result['scalar_results'])
