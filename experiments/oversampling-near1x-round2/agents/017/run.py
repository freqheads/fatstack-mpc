from pathlib import Path
import json,sys,shutil,subprocess,difflib,importlib.util
from types import SimpleNamespace
import numpy as np
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OUT=Path('/private/tmp/fatstack-r2-017');OUT.mkdir(exist_ok=True)
include=OUT/'dsp-lab/src/dsp_lab/include';include.mkdir(parents=True,exist_ok=True)
p=Path('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp');original=p.read_text()
method='''    // Finite coefficients and round-to-nearest are preconditions for exact +0.
    // Inspect complete retained history AND complete current input before elision.
    // Keeps original input bytes in history; no tail is truncated.
    bool processElideZeros(const float* input,float* output,std::size_t count) noexcept {
        if(coeffs_.empty() || count>maximum_ || count%stride_)return false;
        if(!count)return true;
        if(!input || !output)return false;
        const auto history=coeffs_.size()-1;
        bool zero=true;
        for(float b:coeffs_)if(!std::isfinite(b))zero=false;
        for(std::size_t k=0;k<history;++k)if(state_[k]!=0.f)zero=false;
        for(std::size_t k=0;k<count;++k)if(input[k]!=0.f)zero=false;
        if(!zero)return process(input,output,count);
        std::copy_n(input,count,state_.data()+history);
        std::fill_n(output,count/stride_,0.f);
        std::memmove(state_.data(),state_.data()+count,history*sizeof(float));
        return true;
    }
'''
text=original.replace('#include <cstring>','#include <cstring>\n#include <cmath>').replace('    bool process(const float* input,float* output,std::size_t count) noexcept {',method+'    bool process(const float* input,float* output,std::size_t count) noexcept {',1)
header=include/'dsp_lab/runtime_fir_f32.hpp';header.parent.mkdir(exist_ok=True);header.write_text(text)
(HERE/'dsp-lab.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),text.splitlines(True),fromfile='a/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp',tofile='b/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp')))
commands=[]
base=json.loads((ROOT/'experiments/oversampling-near1x-round2/agents/001/result.json').read_text())['commands'][1]
for name in ['baseline','zero']:
 stage=OUT/name;shutil.copytree('/private/tmp/fatstack-r2-001/src',stage,dirs_exist_ok=True)
 h=stage/'LimiterIsland.h';s=h.read_text();s=s.replace('hi[n*factor+phase]=fatstackDynamics::softClip(x,knee);','hi[n*factor+phase]=fatstackDynamics::softClip(x,knee)-x;')
 needle='down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));'
 s=s.replace(needle,('down[c].processElideZeros(hi.data(),output[c].data(),std::size_t(count*factor));' if name=='zero' else needle)+'\n                for(int n=0;n<count;++n)output[c][n]+=float(history[(start+std::uint64_t(n)-32)&127].input[c]);')
 h.write_text(s)
 (HERE/(name+'.patch')).write_text(''.join(difflib.unified_diff(Path('/private/tmp/fatstack-r2-001/src/LimiterIsland.h').read_text().splitlines(True),s.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
 cmd=[str(v).replace('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include',str(include)).replace('/private/tmp/fatstack-r2-001/src/Fatstack.cpp',str(stage/'Fatstack.cpp')).replace('/private/tmp/fatstack-r2-001/manual.dylib',str(OUT/(name+'.dylib'))) for v in base]
 subprocess.run(cmd,check=True,capture_output=True);commands.append(cmd)
# Actual shared-FIR state contracts incl negative current-only shortcut.
cpp=OUT/'contract.cpp';cpp.write_text(r'''
#include <dsp_lab/runtime_fir_f32.hpp>
#include <cassert>
#include <cstring>
#include <cstdio>
#include <vector>
int main(){int checks=0,negative=0;for(int taps:{1,2,3,33,65,257})for(int stride:{1,2,4,8}){
 std::vector<float>b(taps);for(int i=0;i<taps;i++)b[i]=float(((i*13)%17)-8)/64;dsp_lab::runtime::FirF32 a,z;a.configure(b,128,stride);z.configure(b,128,stride);
 for(int block=0;block<80;block++){int count=(block%3+1)*stride;std::vector<float>x(count),p(count/stride),q(count/stride);for(int i=0;i<count;i++){if(block%20==0)x[i]=float((i%7)-3)/4;else if(block%20==1)x[i]=-0.f;}
 assert(a.process(x.data(),p.data(),count));assert(z.processElideZeros(x.data(),q.data(),count));assert(!memcmp(p.data(),q.data(),p.size()*4));checks++;
 bool currentzero=true;for(float v:x)if(v!=0)currentzero=false;if(currentzero)for(float v:p)if(v!=0){negative++;break;}
 if(block==39){a.reserve(256);z.reserve(256);}if(block==59){a.reset();z.reset();}}
 }printf("{\"checks\":%d,\"current_only_counterexamples\":%d}\n",checks,negative);}
''')
flags=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(include),str(cpp)]
contract={}
for name,extra in [('normal',[]),('sanitized',['-fsanitize=address,undefined','-fno-omit-frame-pointer'])]:
 cmd=flags+extra+['-o',str(OUT/name)];subprocess.run(cmd,check=True,capture_output=True);commands.append(cmd);contract[name]=json.loads(subprocess.check_output([str(OUT/name)],text=True))
spec=importlib.util.spec_from_file_location('fixtures',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe);study=recipe.study
rows=[]
for workload in ['quiet_bass','busy_transients','quiet_to_hot','silence_wake']:
 x,controls=recipe.workload(workload,48000)
 for factor in ['1x','2x','4x','8x']:
  a,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'baseline.dylib'),x,48000,37,controls,factor)
  z,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'zero.dylib'),x,48000,37,controls,factor)
  rows.append(dict(workload=workload,factor=factor,input_sha256=__import__('hashlib').sha256(x.tobytes()).hexdigest(),metrics=study.score(a,z,48000),unequal_words=int(np.count_nonzero(a.view(np.uint32)!=z.view(np.uint32)))))
result=dict(worker_id='017',question='Exact-zero residual FIR elision with full history and wake',kind='experiment',status='implemented_and_tested',method='PRIVATE sharedFirF32 method scans retained history+current residual; finite coefficients and nearest rounding. FatstackF32 residual topology baseline/zero differ ONLY downsampler invocation. Whole nativeAppleARM64SDK wrapper complete stereo records.',commands=commands,scalar_results=dict(cases=len(rows),exact_cases=sum(r['unequal_words']==0 for r in rows),unequal_words=sum(r['unequal_words'] for r in rows),contracts=contract),cases=rows,candidate_paths=dict(baseline=str(OUT/'baseline.dylib'),zero=str(OUT/'zero.dylib')),hashes={str(p):sha256(p) for p in [Path(__file__),header,cpp,OUT/'baseline.dylib',OUT/'zero.dylib']},conclusion='Zero-residual FIR elision preserves this residual topology exactly in bounded whole records; current-only zero test is unsafe. Does not rehabilitate002 filter-induced missed clipping.',limits=['NOCPUtimings/hardware/listening/quality-over1x claim. Scanning history+coefficients can itself costCPU; naturalhitfrequency unmeasured.','002plainresidualmissedHFclipping retained andapplies; noteligibleproductpromotion.','Baseline residualF32 is itself changedtopology, NOTpreservation oforiginal8x; no newfixed8xqualityclaim.','NoAuto/ceilings/versionedstateintegration; nocommoncore/SDK/pin/sourcechanges.','Exactness reliesfinitecoefficients/nearestFPpolicy; NaN/Inf input takesordinaryfallback, invalidcount rejected. Signedzeros retainedhistory, output+zero equalsorderedfloatMAC underdeclaredpolicy.'])
write_json(HERE/'result.json',result);print(json.dumps(result['scalar_results']))
