from pathlib import Path
import shutil,sys,json,subprocess,difflib
import numpy as np
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
from dsp_lab import signals
ROOT=Path(__file__).resolve().parents[4]; OUT=Path('/private/tmp/fatstack-swarm-031'); HERE=Path(__file__).parent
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
# Worker022 conservative history-extrema cache, always covering current inputs.
s=s.replace('std::array<std::uint64_t,4> selectedFrames{};', 'std::array<std::uint64_t,4> selectedFrames{}; unsigned certificateCalls=0;double certificatePeak=0;float certificateKnee=1;')
s=s.replace('double peak=0;float knee=1;', 'const bool rescan=(certificateCalls++%8)==0;double peak=rescan?0:certificatePeak;float knee=rescan?1:certificateKnee;')
s=s.replace('for(std::uint64_t back=1;back<=', 'if(rescan) for(std::uint64_t back=1;back<=')
s=s.replace('const bool linear=peak*interpolationBound', 'certificatePeak=peak;certificateKnee=knee;const bool linear=peak*interpolationBound')
s=s.replace('remaining=writeOffset=0;safeFrames=', 'certificateCalls=0;certificatePeak=0;certificateKnee=1;remaining=writeOffset=0;safeFrames=')
p.write_text(s);(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile='a/mpc-skin/plugins/Fatstack/src/LimiterIsland.h',tofile='b/mpc-skin/plugins/Fatstack/src/LimiterIsland.h')))
cmsis=json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json').read_text())
flags=['-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-DFATSTACK_FIR_BACKEND=2',*cmsis['defines'],*cmsis['include_flags'],'-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1']
cmd=['clang++',*flags,'-shared','-dynamiclib',str(stage/'Fatstack.cpp'),*[o['path'] for o in cmsis['objects']],'-o',str(OUT/'fused.dylib')];subprocess.run(cmd,check=True,capture_output=True)
shutil.copy('/private/tmp/fatstack-stable-island-final/host',OUT/'host')
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as old
rows=[]
for rate in (48000,):
 for name in ('quiet_bass','near_nyquist','wake','noise_automation'):
  t=signals.time_axis(rate,round(rate*1.4));v=signals.tone(t,313.337 if name!='near_nyquist' else rate*.47397,.041);v[t<.031]=0;v[t>1.2]=0
  if name=='wake':v[(t>.6)&(t<.9)]*=35
  if name=='noise_automation':v=signals.normal_noise(.025,len(t),seed=31031+rate);v[t<.031]=0;v[t>1.2]=0
  x=signals.stereo(v,-v*.37)
  for block in (37,511):
   ys={};traces={}
   for kind,plugin in [('fused',OUT/'fused.dylib'),('auto',Path('/private/tmp/fatstack-stable-island-final/auto.dylib')),('fixed',Path('/private/tmp/fatstack-stable-island-final/island.dylib'))]:ys[kind],traces[kind]=old.render(SimpleNamespace(output=OUT,plugin=plugin),x,rate,block,[30,20,-6],'8x',name=='noise_automation')
   rows.append({'rate':rate,'probe':name,'block':block,'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'selection':traces['fused'],'fixed_metrics':old.score(ys['fixed'],ys['fused'],rate),'auto_metrics':old.score(ys['auto'],ys['fused'],rate)})
   print(rate,name,block,rows[-1]['fixed_metrics']['residual_peak_dbfs'],flush=True)
write_json(HERE/'result.json',{'worker_id':'031','question':'Bound-based filtered1x branch with conservative cached history versus permanent2x minimum','kind':'experiment','status':'implemented_and_tested','method':'Private full wrapper CMSIS FIR candidate; existing amplitude certificate (curvature bypass intentionally unused because fused FIR preserves filter),worker022 conservative8-capture cached history,512 fade and64-frame bounded warm replay retained. Coefficients g[n]=F sum h[k]h[nF-k],F=8,delay32; Float boundary inside resampler removed and differences retained. Mode1 counters denote fused ceiling8 not2x.','commands':[cmd],'hashes':{'original_header':sha256(src/'LimiterIsland.h'),'staged_header':sha256(p),'binary':sha256(OUT/'fused.dylib'),'auto':sha256(Path('/private/tmp/fatstack-stable-island-final/auto.dylib')),'fixed':sha256(Path('/private/tmp/fatstack-stable-island-final/island.dylib'))},'cases':rows,'conclusions':{'fixed_passes':sum(r['fixed_metrics']['screen_pass'] for r in rows),'auto_passes':sum(r['auto_metrics']['screen_pass'] for r in rows),'total':len(rows)},'limits':['No timing performed; root may time staged full binary serially. No generic block added: existing DSP Lab CMSIS FIR reused; curvature identity shortcut from016 intentionally not enabled.','Ceiling8 only; ceiling2/4 and state migration not integrated.','Small synthetic cohort,not hardware or listening acceptance.','Counters retain old mode1 label; report interprets mode1 as fused8x linear branch.']})
# Scalar integration summary; dense arrays remain private.
r=json.loads((HERE/'result.json').read_text())
r['hashes']['runner']=sha256(Path(__file__))
r['hashes']['patch']=sha256(HERE/'candidate.patch')
r['scalar_results']={'cases':len(rows),'fixed8_screen_passes':sum(x['fixed_metrics']['screen_pass'] for x in rows),'permanent2_min_auto_screen_passes':sum(x['auto_metrics']['screen_pass'] for x in rows),'worst_fixed8_peak_dbfs':max(x['fixed_metrics']['residual_peak_dbfs'] for x in rows),'filtered1x_frames':sum(x['selection']['actual_mode_frames'][1] for x in rows),'safety_upshifts':sum(x['selection']['safety_upshifts'] for x in rows)}
r['conclusions']['interpretation']='Fused ceiling8 linear FIR plus conservative cached certificate preserves ceiling filtering without a permanent2x resampler in the cheap branch; this is a partial integration replication014+022 on new313.337Hz/0.47397Fs and seed31031+rate diagnostics, not a new generic algorithm.'
r['limits']+=['Filtered1x means one base-rate65-tap fused FIR, not raw1x bypass. Detector/history/fade CPU cost unmeasured.','8x ceiling only; existing counters mode1 mean filtered1x, not2x. No assertion that fixed1x CPU objective is met.','016 curvature bound informs rejecting raw1x bypass, not used for decision: preserving the filter avoids that separate approximation budget.','No newly added generic mechanism; existing DSP Lab CMSIS FIR owns convolution. This patch changes plugin-specific coefficient composition/controller policy only.']
write_json(HERE/'result.json',r)
