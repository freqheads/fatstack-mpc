"""Private SIMD block composition; correctness only, no CPU clocks."""
from pathlib import Path
import json,shutil,subprocess,sys,importlib.util,difflib,hashlib
from types import SimpleNamespace
from dsp_lab.provenance import sha256,write_json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
OUT=Path('/private/tmp/fatstack-r2-043');BASE=Path('/private/tmp/fatstack-r2-knee-hoist')
OUT.mkdir(exist_ok=True);shared=OUT/'dsp-lab';inc=shared/'src/dsp_lab/include/dsp_lab';inc.mkdir(parents=True,exist_ok=True)
shutil.copy(HERE/'block.hpp',inc/'runtime_softclip_block.hpp')
shutil.copy('/private/tmp/fatstack-r2-037/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_tanh_reduced.hpp',inc)
stage=OUT/'src';shutil.copytree(BASE/'src',stage,dirs_exist_ok=True)
p=stage/'LimiterIsland.h';old=p.read_text();new=old.replace('#include <array>','#include <dsp_lab/runtime_softclip_block.hpp>\n#include <array>')
needle='''                    for(int p=0;p<count*factor;++p)
                        hi[p]=dsp_lab::runtime::softClipWithTanh(hi[p],firstKnee,fatstackIslandTanhTable);'''
assert needle in new;new=new.replace(needle,'                    dsp_lab::runtime::softClipReducedBlock(hi.data(),std::size_t(count*factor),firstKnee);');p.write_text(new)
(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/LimiterIsland.h',tofile='b/LimiterIsland.h')))
report=json.loads((ROOT/'experiments/oversampling-near1x-round2/coordinator/results/knee-hoist-quality.json').read_text())
commands=[]
for original in report['commands']:
 cmd=[v.replace(str(BASE)+'/',str(OUT)+'/') for v in original];cmd.insert(1,'-I'+str(inc.parent));commands.append(cmd)
 if any('sdk-test.cpp' in v for v in cmd):
  (OUT/'sdk-test.cpp').write_text((BASE/'sdk-test.cpp').read_text().replace(str(BASE)+'/src',str(stage)))
 subprocess.run(cmd,check=True,capture_output=True)
sdk=subprocess.check_output([str(OUT/'test')],text=True)
test=shared/'tests/cpp/block.cpp';test.parent.mkdir(parents=True,exist_ok=True)
test.write_text(r'''#include <dsp_lab/runtime_softclip_block.hpp>
#include <cassert>
#include <cstring>
#include <cstdio>
#include <vector>
unsigned bits(float x){unsigned b;std::memcpy(&b,&x,4);return b;}
int main(){unsigned rng=43,checks=0,neq=0;float maxe=0;for(float knee:{0.f,.7f,.9f,1.f,-1.f,2.f,std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN()})for(int count:{0,1,2,3,4,5,7,16,511,512}){
std::vector<float>x(count+2,123.f),r(count);for(int i=0;i<count;++i){rng=rng*1664525u+1013904223u;std::memcpy(&x[i+1],&rng,4);r[i]=dsp_lab::runtime::softClipWithTanh(x[i+1],knee,dsp_lab::runtime::tanhReducedFloat);}dsp_lab::runtime::softClipReducedBlock(x.data()+1,count,knee);assert(x[0]==123.f&&x.back()==123.f);for(int i=0;i<count;++i){assert(std::isfinite(x[i+1]));neq+=bits(x[i+1])!=bits(r[i]);maxe=std::max(maxe,std::abs(x[i+1]-r[i]));++checks;}}
for(float knee:{0.f,.7f,.9f,1.f}){float x[]={0.f,-0.f,0x1p-149f,-0x1p-149f,0x1p-126f,-0x1p-126f,INFINITY,-INFINITY,NAN,1.f,-1.f};float r[11];for(int i=0;i<11;++i)r[i]=dsp_lab::runtime::softClipWithTanh(x[i],knee,dsp_lab::runtime::tanhReducedFloat);dsp_lab::runtime::softClipReducedBlock(x,11,knee);for(int i=0;i<11;++i){assert(bits(x[i])==bits(r[i]));++checks;}}
printf("%u %u %.12g\n",checks,neq,maxe);assert(maxe==0);}
''')
common=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(inc.parent),'-I/private/tmp/fatstack-r2-composed/dsp-lab/src/dsp_lab/include','-I/private/tmp/fatstack-1.3-release-venv/lib/python3.13/site-packages/dsp_lab/include']
contracts=[]
for tag,flags in [('normal',[]),('sanitized',['-fsanitize=address,undefined'])]:
 cmd=common+flags+[str(test),'-o',str(OUT/tag)];commands.append(cmd);subprocess.run(cmd,check=True,capture_output=True);contracts.append(subprocess.check_output([str(OUT/tag)],text=True).strip())
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
spec=importlib.util.spec_from_file_location('recipe',ROOT/'experiments/adaptive-ceiling-swarm/agents/002/benchmark.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
rows=[]
for workload in ('quiet_bass','busy_transients','quiet_to_hot','silence_wake'):
 x,controls=recipe.workload(workload,48000)
 for factor in ('1x','2x','4x','8x'):
  y,t=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=OUT/'auto.dylib'),x,48000,128,controls,factor)
  r,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=Path('/private/tmp/fatstack-stable-island-final/island.dylib')),x,48000,128,controls,factor)
  b,_=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=BASE/'auto.dylib'),x,48000,128,controls,factor)
  rows.append({'workload':workload,'factor':factor,'metrics':study.score(r,y,48000),'vs_lut_parent':study.score(b,y,48000),'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'trace':t})
doc=shared/'docs/api/runtime_softclip_block.md';doc.parent.mkdir(parents=True,exist_ok=True);doc.write_text('# Experimental constant-knee block\n`softClipReducedBlock(float* values,size_t count,float knee) noexcept` transforms exactly count in-place Float samples; valid contiguous memory required for count>0, count0 accesses none. Scalar knee is dimensionless, clamped0..1, nonfinite selects1. InputNaN becomes0, infinity becomes signedFLTMAX. ARM64 four-lane NEON explicitFMA/division evaluates037quarter-rangePade plus two double-angle steps, Floatplateau>=10 and tiny passthrough; scalar tail/nonARM use identical scalar primitive. No state, allocation, latency, global flags or fenv changes. No overlap issue because in-place. Example float x[1]={0}; softClipReducedBlock(x,1,.9f). Approximation intentionally differs from current LUT; ramp metadata remains LUT in Fatstack adapter. Measured native error not universal/formal bound. No vendor code copied; runtime extension requires broader API/package acceptance.\n')
(HERE/'dsp-lab.patch').write_text(''.join(''.join(difflib.unified_diff([],f.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(f.relative_to(shared)))) for f in [inc/'runtime_softclip_block.hpp',inc/'runtime_tanh_reduced.hpp',doc,test]))
result={'worker_id':'043','question':'Amended prospective shared SIMD constant-knee clipping block','kind':'experiment','status':'implemented_and_tested','method':'Intentional primitive approximation change from LUT to037reducedPade only constant-knee branches. FullcurrentCMSIS/kneehoist/049SDKstate+ceilings wrapper nativeARM64; scalarcurrentLUT for ramps, legacycoreunchanged. No globalfastmath/fenv change. Completeoriginalrecords unfitted, no sampledeletion.','commands':commands,'contracts':contracts,'sdk':json.loads(sdk),'scalar_results':{'cases':len(rows),'screens':sum(r['metrics']['screen_pass'] for r in rows),'off_exact':sum(r['metrics']['unequal_float_words']==0 for r in rows if r['factor']=='1x'),'worst_peak_dbfs':max(r['metrics']['residual_peak_dbfs'] for r in rows),'vs_lut_worst_peak_dbfs':max(r['vs_lut_parent']['residual_peak_dbfs'] for r in rows)},'cases':rows,'hashes':{'source':sha256(p),'binary':sha256(OUT/'auto.dylib'),'shared_header':sha256(inc/'runtime_softclip_block.hpp'),'recipe':sha256(Path(__file__)),'core_unchanged':sha256(stage/'FatstackCore.h')==sha256(BASE/'src/FatstackCore.h')},'candidate_path':str(OUT/'auto.dylib'),'shared_include':str(inc.parent),'limits':['NoCPUtiming or speed/hardware/listening claims. NativeARM64only noARM32execution.','Approximation observedengineering screens not formal/allplatform proof.','Capdecreasehandoverquality remains049gap.','Independentreference qualityover1x not established here; existingfilter/upstreamaliaslimits remain.']}
write_json(HERE/'result.json',result);print(json.dumps(result['scalar_results']),contracts)
