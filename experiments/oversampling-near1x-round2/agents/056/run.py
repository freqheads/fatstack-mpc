from pathlib import Path
import json,shutil,subprocess,difflib,sys,importlib.util,hashlib
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[3]; OUT=Path('/private/tmp/fatstack-r2-056');OUT.mkdir(exist_ok=True)
inc=OUT/'dsp-lab/src/dsp_lab/include/dsp_lab';inc.mkdir(parents=True,exist_ok=True)
shutil.copy('/private/tmp/fatstack-r2-023/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp',inc/'runtime_fir_f32.hpp')
orig=Path('/private/tmp/fatstack-r2-023/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_cmsis_fir_f32.hpp').read_text()
s=orig.replace('    unsigned stride_=1;','    unsigned stride_=1;\n    std::size_t taps_=0,zeroRun_=0;\n    bool finite_=false;\npublic:\n    inline static std::size_t zeroHits=0;\nprivate:')
s=s.replace('maximum_=maximum;stride_=stride;','maximum_=maximum;stride_=stride;taps_=coeffs.size();zeroRun_=taps_;finite_=true;for(float b:coeffs)if(!std::isfinite(b))finite_=false;')
s=s.replace('0.);}', '0.);zeroRun_=taps_;}')
s=s.replace('    bool process(const float* input,float* output,std::size_t count) noexcept {','''    bool process(const float* input,float* output,std::size_t count) noexcept {
        if(reversed_.empty() || count>maximum_ || count%stride_)return false;
        if(!count)return true;
        if(!input || !output)return false;
        bool allzero=true;std::size_t trailing=0;
        for(std::size_t i=0;i<count;++i){if(input[i]==0.f)++trailing;else{allzero=false;trailing=0;}}
        if(finite_&&allzero&&zeroRun_>=taps_){
            reset();std::fill_n(output,count/stride_,0.f);++zeroHits;return true;
        }
        zeroRun_=allzero?std::min(taps_,zeroRun_+count):std::min(taps_,trailing);
        return processOrdinary(input,output,count);
    }
    bool processOrdinary(const float* input,float* output,std::size_t count) noexcept {''')
s=s.replace('#include "runtime_fir_f32.hpp"','#include "runtime_fir_f32.hpp"\n#include <cmath>')
header=inc/'runtime_cmsis_fir_f32.hpp';header.write_text(s)
(HERE/'dsp-lab.patch').write_text(''.join(difflib.unified_diff(orig.splitlines(True),s.splitlines(True),fromfile='a/src/dsp_lab/include/dsp_lab/runtime_cmsis_fir_f32.hpp',tofile='b/src/dsp_lab/include/dsp_lab/runtime_cmsis_fir_f32.hpp')))
stage=OUT/'src';shutil.copytree('/private/tmp/fatstack-r2-043/src',stage,dirs_exist_ok=True)
report=json.loads((ROOT/'experiments/oversampling-near1x-round2/agents/043/result.json').read_text()); cmd=report['commands'][0].copy();cmd.insert(1,'-I'+str(inc.parent));cmd=[v.replace('/private/tmp/fatstack-r2-043/src/',str(stage)+'/').replace('/private/tmp/fatstack-r2-043/auto.dylib',str(OUT/'auto.dylib')) for v in cmd]
subprocess.run(cmd,check=True,capture_output=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
sp=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(sp);sp.loader.exec_module(recipe)
rows=[]
for workload in ['silence_wake','quiet_to_hot']:
 x,controls=recipe.workload(workload,48000)
 for factor in ['1x','2x','4x','8x']:
  for block in [37,128]:
   args=dict(output=Path('/private/tmp/fatstack-stable-island-final'))
   a,_=study.render(SimpleNamespace(**args,plugin=Path('/private/tmp/fatstack-r2-043/auto.dylib')),x,48000,block,controls,factor)
   b,_=study.render(SimpleNamespace(**args,plugin=OUT/'auto.dylib'),x,48000,block,controls,factor)
   rows.append(dict(workload=workload,factor=factor,block=block,input_sha256=hashlib.sha256(x.tobytes()).hexdigest(),metrics=study.score(a,b,48000)))
result=dict(worker_id='056',question='CMSIS state-tail certificate on integrated043/041',kind='experiment',status='tested',method='Private CMSIS backend extension tracks exact consecutive zero input history; skips FIR only after full tap support drained; reset canonicalizes internal CMSIS scratch; unchanged043 topology metadata/control/history/warm/value paths. Distinct from011 constant plateau and017 residual redesign: direct existing CMSIS signal FIR including polyphase/fused paths, no residual topology.',commands=[cmd],scalar_results=dict(cases=len(rows),exact=sum(r['metrics']['unequal_float_words']==0 for r in rows),unequal_words=sum(r['metrics']['unequal_float_words'] for r in rows)),cases=rows,hashes={str(p):sha256(p) for p in [header,stage/'LimiterIsland.h',OUT/'auto.dylib',Path(__file__)]},candidate_path=str(OUT/'auto.dylib'),limits=['NativeAppleARM64 fullwrapper, no actualMPC execution orCPUtimings.','Exact tests bounded; signedzero/nonfinite/controlautomation separate certificate contracts pending.','Zero-hit count not exported through wrapper; no exercisedhit/benefit claim from naturalrecords.','No changes to production/pins/SDK/sharedsource.'],conclusion='See exact case count; noCPU orqualityover1x claim. Canonical scratch reset costs included in future serial benchmarking.')
write_json(HERE/'result.json',result);print(json.dumps(result['scalar_results']))
