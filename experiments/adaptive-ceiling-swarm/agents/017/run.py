from pathlib import Path
import shutil,sys,json,subprocess,difflib
import numpy as np
from types import SimpleNamespace
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
from dsp_lab import signals
ROOT=Path(__file__).resolve().parents[4]; OUT=Path('/private/tmp/fatstack-swarm-017'); HERE=Path(__file__).parent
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
# Endpoint crop retains delay via existing Fatstack history routing, not FIR padding.
s=s.replace('for(int c=0;c<2;++c)fused[c].configure(g,64);','g=std::vector<double>(g.begin()+4,g.end()-4);for(int c=0;c<2;++c)fused[c].configure(g,64);')
s=s.replace('if(useFused){fused[c].process', 'if(useFused){for(int n=0;n<count;++n)in[n]=history[(start+n-4)&127].input[c];fused[c].process')
p.write_text(s);(HERE/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile='a/mpc-skin/plugins/Fatstack/src/LimiterIsland.h',tofile='b/mpc-skin/plugins/Fatstack/src/LimiterIsland.h')))
cmsis=json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json').read_text())
flags=['-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(get_include()),'-I/Users/cnolet/Documents/New project 2/FATSTACK-build/mpc-plugin-builder-sdk/framework','-DFATSTACK_FIR_BACKEND=2',*cmsis['defines'],*cmsis['include_flags'],'-DFATSTACK_LIMITER_ISLAND=1','-DFATSTACK_ISLAND_AUTO=1']
cmd=['clang++',*flags,'-shared','-dynamiclib',str(stage/'Fatstack.cpp'),*[o['path'] for o in cmsis['objects']],'-o',str(OUT/'fused.dylib')];subprocess.run(cmd,check=True,capture_output=True)
shutil.copy('/private/tmp/fatstack-stable-island-final/host',OUT/'host')
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as old
rows=[]
for rate in (48000,96000):
 for name in ('quiet_bass','near_nyquist','wake','noise_automation'):
  t=signals.time_axis(rate,round(rate*.85));v=signals.tone(t,117.731 if name!='near_nyquist' else rate*.48313,.035);v[t<.031]=0;v[t>.75]=0
  if name=='wake':v[(t>.45)&(t<.6)]*=35
  if name=='noise_automation':v=signals.normal_noise(.025,len(t),seed=14017+rate);v[t<.031]=0;v[t>.75]=0
  x=signals.stereo(v,-v*.37)
  for block in (37,511):
   ys={};traces={}
   for kind,plugin in [('fused',OUT/'fused.dylib'),('unpruned',Path('/private/tmp/fatstack-swarm-014/fused.dylib')),('auto',Path('/private/tmp/fatstack-stable-island-final/auto.dylib')),('fixed',Path('/private/tmp/fatstack-stable-island-final/island.dylib'))]:ys[kind],traces[kind]=old.render(SimpleNamespace(output=OUT,plugin=plugin),x,rate,block,[30,20,-6],'8x',name=='noise_automation')
   rows.append({'rate':rate,'probe':name,'block':block,'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'selection':traces['fused'],'unpruned_metrics':old.score(ys['unpruned'],ys['fused'],rate),'fixed_metrics':old.score(ys['fixed'],ys['fused'],rate),'auto_metrics':old.score(ys['auto'],ys['fused'],rate)})
   print(rate,name,block,rows[-1]['fixed_metrics']['residual_peak_dbfs'],flush=True)
write_json(HERE/'result.json',{'worker_id':'017','question':'Symmetric endpoint pruning 65 to57 taps with4-frame history offset preserving32-frame delay','kind':'experiment','status':'implemented_and_tested','method':'Pruned4 taps at each endpoint; existing Fatstack history feeds input4 frames earlier to preserve32-frame group delay. Exact mathematical error <= input_peak times removed_coefficient_L1 before Float and output gain; full-wrapper metrics include those numerical effects. Private full wrapper CMSIS FIR candidate; existing certificate,512 fade and64-frame bounded warm replay retained. Coefficients g[n]=F sum h[k]h[nF-k],F=8,delay32; Float boundary inside resampler removed and differences retained. Mode1 counters denote fused ceiling8 not2x.','commands':[cmd],'hashes':{'original_header':sha256(src/'LimiterIsland.h'),'staged_header':sha256(p),'binary':sha256(OUT/'fused.dylib'),'auto':sha256(Path('/private/tmp/fatstack-stable-island-final/auto.dylib')),'fixed':sha256(Path('/private/tmp/fatstack-stable-island-final/island.dylib'))},'cases':rows,'conclusions':{'fixed_passes':sum(r['fixed_metrics']['screen_pass'] for r in rows),'auto_passes':sum(r['auto_metrics']['screen_pass'] for r in rows),'total':len(rows)},'limits':['No timing performed; root may time staged full binary serially.','Ceiling8 only; ceiling2/4 and state migration not integrated.','Small synthetic cohort,not hardware or listening acceptance.','Counters retain old mode1 label; report interprets mode1 as fused8x linear branch.']})
# Scalar bound for this sound-specific coefficient design (not an FIR implementation).
d=json.loads((HERE/'result.json').read_text());f=8;k=np.arange(32*f+1,dtype=float);t=k-16*f
h=np.sinc(2*.46/f*t)*(2*.46/f)*(.42-.5*np.cos(2*np.pi*k/(len(k)-1))+.08*np.cos(4*np.pi*k/(len(k)-1)));h/=sum(h)
g=np.convolve(h,h)[::f]*f;mass=float(sum(abs(g[:4]))+sum(abs(g[-4:])))
d['pruning_bound']={'removed_taps':8,'retained_taps':57,'history_offset_frames':4,'group_delay_frames':32,'removed_L1':mass,'absolute_error_for_input_peak_1':mass,'scope':'Real arithmetic only: |error| <= removed_L1*limiter_input_peak*abs(output_gain). Float-boundary and double accumulation errors are separate; unfitted wrapper scores retained.'}
d['conclusions'].update({'unpruned_passes':sum(x['unpruned_metrics']['screen_pass'] for x in d['cases']),'worst_fixed_peak_dbfs':max(x['fixed_metrics']['residual_peak_dbfs'] for x in d['cases']),'worst_fixed_rms_dbfs':max(x['fixed_metrics']['residual_rms_dbfs'] for x in d['cases'])})
d['hashes']['unpruned_binary']=sha256(Path('/private/tmp/fatstack-swarm-014/fused.dylib'))
d['limits']+=['57-tap kernel uses shared DSP Lab CmsisFirF64 unchanged; no measured CPU benefit.','A single chosen4-tap endpoint crop was tested; not an optimized search or universal quality certificate.']
write_json(HERE/'result.json',d)
