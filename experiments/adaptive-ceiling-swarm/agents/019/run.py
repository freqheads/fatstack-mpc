from pathlib import Path
import shutil,sys,json,subprocess,difflib
import numpy as np
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
from dsp_lab import signals
ROOT=Path(__file__).resolve().parents[4]; OUT=Path('/private/tmp/fatstack-swarm-019'); HERE=Path(__file__).parent
src=ROOT/'mpc-skin/plugins/Fatstack/src'; stage=OUT/'src';shutil.copytree(src,stage,dirs_exist_ok=True)
p=stage/'LimiterIsland.h';original=p.read_text();s=original
s=s.replace('std::array<Kernel,2> down;', 'std::array<Kernel,2> down;\n        std::array<Kernel,2> fused;')
s=s.replace('for(int c=0;c<2;++c){up[c].configure', '''std::vector<double> g(65,0.);for(int n=0;n<65;++n)for(int k=0;k<int(taps.size());++k){int j=n*f-k;if(j>=0&&j<int(taps.size()))g[n]+=f*taps[k]*taps[j];}
            for(int c=0;c<2;++c)fused[c].configure(g,64);
            for(int c=0;c<2;++c){up[c].configure''')
s=s.replace('up[c].reset();down[c].reset();','up[c].reset();down[c].reset();fused[c].reset();')
s=s.replace('up[c].process(in.data(),hi.data(),std::size_t(count));', 'if(factor==2){fused[c].process(in.data(),output[c].data(),std::size_t(count));continue;}\n                up[c].process(in.data(),hi.data(),std::size_t(count));')
# Low mode represents ceiling8 linear FIR rather than permanent2x resampler.
s=s.replace('paths[std::size_t(i)].configure(2<<i)', 'paths[std::size_t(i)].configure(i==0?8:(2<<i))')
# Path0 must be tagged independently of its8x coefficient design.
s=s.replace('if(factor==2){fused', 'if(this==nullptr){fused') # replaced below with explicit boolean
s=s.replace('int factor=2;', 'int factor=2;bool useFused=false;')
s=s.replace('if(this==nullptr){fused','if(useFused){fused')
s=s.replace('reserve(capacity);reset(0);', 'paths[0].useFused=true;reserve(capacity);reset(0);')
s=s.replace('p.up[c].storageBytes()+p.down[c].storageBytes()', 'p.up[c].storageBytes()+p.down[c].storageBytes()+p.fused[c].storageBytes()')
s='#include <dsp_lab/runtime_symmetric_fir.hpp>\n'+s
s=s.replace('std::array<Kernel,2> fused;', 'std::array<dsp_lab::runtime::SymmetricFirF64,2> fused;')
s=s.replace('for(int c=0;c<2;++c)fused[c].configure(g,64);','for(int k=0;k<32;++k)g[k]=g[64-k]=(g[k]+g[64-k])*.5;for(int c=0;c<2;++c)fused[c].configure(g,64);')

private=OUT/'dsp-lab/src/dsp_lab/include/dsp_lab';private.mkdir(parents=True,exist_ok=True)
base=Path('/private/tmp/fatstack-swarm-015/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_symmetric_fir.hpp').read_text()
f32=base.replace('#include "runtime_fir.hpp"','#include <dsp_lab/runtime_fir.hpp>').replace('class SymmetricFirF64','class SymmetricFirF32').replace('std::vector<double> coefficients_,state_','std::vector<float> coefficients_,state_').replace('coefficients_=c;','coefficients_.assign(c.begin(),c.end());').replace('sizeof(double)','sizeof(float)').replace('const double* p=state_','const float* p=state_').replace('double value=0.','float value=0.').replace('std::copy_n(input,count,state_.data()+history);','for(std::size_t n=0;n<count;++n)state_[history+n]=float(input[n]);')
(private/'runtime_symmetric_fir.hpp').write_text(f32)
(HERE/'dsp-lab.patch').write_text(''.join(difflib.unified_diff(base.splitlines(True),f32.splitlines(True),fromfile='a/src/dsp_lab/include/dsp_lab/runtime_symmetric_fir.hpp',tofile='b/src/dsp_lab/include/dsp_lab/runtime_symmetric_fir.hpp')))
s=s.replace('SymmetricFirF64','SymmetricFirF32')

p.write_text(s);(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile='a/mpc-skin/plugins/Fatstack/src/LimiterIsland.h',tofile='b/mpc-skin/plugins/Fatstack/src/LimiterIsland.h')))
cmsis=json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json').read_text())
flags=['-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I/private/tmp/fatstack-swarm-019/dsp-lab/src/dsp_lab/include','-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-DFATSTACK_FIR_BACKEND=2',*cmsis['defines'],*cmsis['include_flags'],'-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1']
cmd=['clang++',*flags,'-shared','-dynamiclib',str(stage/'Fatstack.cpp'),*[o['path'] for o in cmsis['objects']],'-o',str(OUT/'fused.dylib')];subprocess.run(cmd,check=True)
shutil.copy('/private/tmp/fatstack-stable-island-final/host',OUT/'host')
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as old
rows=[]
for rate in (48000,96000):
 for name in ('quiet_bass','near_nyquist','wake','noise_automation'):
  t=signals.time_axis(rate,round(rate*.85));v=signals.tone(t,117.731 if name!='near_nyquist' else rate*.48313,.035);v[t<.031]=0;v[t>.80]=0
  if name=='wake':v[(t>.55)&(t<.65)]*=35
  if name=='noise_automation':v=signals.normal_noise(.025,len(t),seed=14014+rate);v[t<.031]=0;v[t>.80]=0
  x=signals.stereo(v,-v*.37)
  for block in (37,511):
   ys={};traces={}
   for kind,plugin in [('fused',OUT/'fused.dylib'),('auto',Path('/private/tmp/fatstack-swarm-015/fused.dylib')),('fixed',Path('/private/tmp/fatstack-stable-island-final/island.dylib'))]:ys[kind],traces[kind]=old.render(SimpleNamespace(output=OUT,plugin=plugin),x,rate,block,[30,20,-6],'8x',name=='noise_automation')
   rows.append({'rate':rate,'probe':name,'block':block,'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'selection':traces['fused'],'fixed_metrics':old.score(ys['fixed'],ys['fused'],rate),'auto_metrics':old.score(ys['auto'],ys['fused'],rate)})
   print(rate,name,block,rows[-1]['fixed_metrics']['residual_peak_dbfs'],flush=True)
write_json(HERE/'result.json',{'worker_id':'019','question':'Float32 coefficients/state/arithmetic for symmetric65-tap certified-linear branch versus f64','kind':'experiment','status':'implemented_and_tested','method':'Float32 shared private DSP Lab symmetric kernel: double interface converts input to float, float pair sums/products/accumulation, converts output to double. Float32 state and coefficients; high-rate nonlinear paths remain f64. auto_metrics compare unmodified015 f64 symmetric binary. Private full wrapper CMSIS FIR candidate; existing certificate,512 fade and64-frame bounded warm replay retained. Coefficients g[n]=F sum h[k]h[nF-k],F=8,delay32; Float boundary inside resampler removed and differences retained. Mode1 counters denote fused ceiling8 not2x.','commands':[cmd],'hashes':{'original_header':sha256(src/'LimiterIsland.h'),'staged_header':sha256(p),'binary':sha256(OUT/'fused.dylib'),'auto':sha256(Path('/private/tmp/fatstack-swarm-015/fused.dylib')),'fixed':sha256(Path('/private/tmp/fatstack-stable-island-final/island.dylib'))},'cases':rows,'conclusions':{'fixed_passes':sum(r['fixed_metrics']['screen_pass'] for r in rows),'auto_passes':sum(r['auto_metrics']['screen_pass'] for r in rows),'total':len(rows)},'limits':['No timing performed; root may time staged full binary serially.','Ceiling8 only; ceiling2/4 and state migration not integrated.','Small synthetic cohort,not hardware or listening acceptance. Not released full-core factor preservation; fixed reference is same-topology f64 8x. Float32 exact-equivalence failures retained. Candidates014/015 remove intermediate Float boundary;017 adds endpoint pruning; this test uses015 unpruned symmetry to isolate precision.','Counters retain old mode1 label; report interprets mode1 as fused8x linear branch.']})
