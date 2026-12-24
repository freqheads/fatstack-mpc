"""Fatstack intentional nonlinear-residual topology; no timing or production edits."""
from pathlib import Path
from types import SimpleNamespace
import ctypes
import difflib
import hashlib
import json
import shutil
import subprocess
import sys
import numpy as np
from scipy.integrate import quad
from dsp_lab import signals
from dsp_lab.metrics import rms, db
from dsp_lab.provenance import sha256, write_json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
OUT=Path('/private/tmp/fatstack-r2-002');OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'))
import run_study as study
base=json.loads(Path('/private/tmp/fatstack-stable-island-final/build.json').read_text())
cmsis=json.loads(Path('/private/tmp/fatstack-1.3.0/Fatstack/cmsis-objects/native/build.json').read_text())
builds={}
for name,factor,auto in [('manual',8,False),('auto',8,True),('reference128',128,False)]:
    stage=OUT/name
    shutil.copytree(ROOT/'mpc-skin/plugins/Fatstack/src',stage,dirs_exist_ok=True)
    p=stage/'LimiterIsland.h';original=p.read_text()
    text=original.replace('hi[n*factor+phase]=fatstackDynamics::softClip(x,knee);',
        'hi[n*factor+phase]=double(fatstackDynamics::softClip(x,knee))-double(x);')
    needle='down[c].process(hi.data(),output[c].data(),std::size_t(count*factor));'
    text=text.replace(needle,needle+'\n                for(int n=0;n<count;++n)output[c][n]+=history[(start+std::uint64_t(n)-32)&127].input[c];')
    if factor==128:
        text=text.replace('std::array<double,512> hi{}','std::array<double,8192> hi{}').replace('configure(2<<i)','configure(i==2?128:(2<<i))')
    assert text!=original
    p.write_text(text)
    (HERE/(name+'.patch')).write_text(''.join(difflib.unified_diff(original.splitlines(True),text.splitlines(True),fromfile='a/mpc-skin/plugins/Fatstack/src/LimiterIsland.h',tofile='b/mpc-skin/plugins/Fatstack/src/LimiterIsland.h')))
    cmd=['clang++',*base['flags'],'-DFATSTACK_LIMITER_ISLAND=1',*(['-DFATSTACK_ISLAND_AUTO=1'] if auto else []),'-shared','-dynamiclib',str(stage/'Fatstack.cpp'),*[x['path'] for x in cmsis['objects']],'-o',str(OUT/(name+'.dylib'))]
    subprocess.run(cmd,check=True,capture_output=True)
    builds[name]={'command':cmd,'binary_sha256':sha256(OUT/(name+'.dylib')),'header_sha256':sha256(p)}

rows=[]
rate=48000;n=round(rate*.75);t=signals.time_axis(rate,n)
for name in ('quiet997','quiet20000','quiet22500','hot_bass','hot_high','hot_twotone','hot_noise','alternating'):
    controls=[0,0,-18] if name.startswith('quiet') else [70,60,0]
    if name.startswith('quiet'):v=signals.tone(t,float(name[5:]),.03)
    elif name=='hot_bass':v=signals.tone(t,127.337,.5)
    elif name=='hot_high':v=signals.tone(t,9973.117,.5)
    elif name=='hot_twotone':v=signals.tone(t,707.331,.3)+signals.tone(t,10501.331,.3)
    elif name=='hot_noise':v=signals.normal_noise(.20,n,seed=20002)*np.exp(-np.remainder(t,.137)/.03)
    else:v=.5*np.where(np.arange(n)%2,1.,-1.)
    v[t<.04]=0;v[t>.62]=0
    x=signals.stereo(v,-v*.37).astype('<f4')
    for block in (37,511):
        output={};trace={}
        for tag,plugin,policy in [('residual8',OUT/'manual.dylib','8x'),('residualAuto',OUT/'auto.dylib','8x'),('residual128',OUT/'reference128.dylib','8x'),('old8',Path('/private/tmp/fatstack-stable-island-final/island.dylib'),'8x'),('old1',Path('/private/tmp/fatstack-stable-island-final/island.dylib'),'1x'),('old128',Path('/private/tmp/fatstack-swarm-005/128.dylib'),'8x')]:
            output[tag],trace[tag]=study.render(SimpleNamespace(output=Path('/private/tmp/fatstack-stable-island-final'),plugin=plugin),x,rate,block,controls,policy)
        rows.append({'probe':name,'rate':rate,'block':block,'controls':controls,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'residual8_vs_old8':study.score(output['old8'],output['residual8'],rate),'residual8_vs_old1':study.score(output['old1'],output['residual8'],rate),'residual8_vs_residual128':study.score(output['residual128'],output['residual8'],rate),'residualAuto_vs_residual8':study.score(output['residual8'],output['residualAuto'],rate),'residual8_vs_old128':study.score(output['old128'],output['residual8'],rate),'peak_output':float(np.max(np.abs(output['residual8']))),'trace':trace['residualAuto']})

# Independent constant-knee harmonic diagnostic, with shared FIR implementations.
header=OUT/'reference128/LimiterIsland.h'
header.write_text(header.read_text().replace('class FatstackLimiterIsland {','struct FatstackLimiterIsland {'))
source=OUT/'diagnostic.cpp'
source.write_text('#include "DynamicsMath.h"\n#include "LimiterIsland.h"\nextern "C" void probe(const double* x,double* y,int n,int f){FatstackLimiterIsland::Path p;p.configure(f);std::array<FatstackLimiterIsland::Frame,128> h{};for(int k=0;k<n;k+=32){for(int j=0;j<32;++j){auto& a=h[(k+j)&127];a.input[0]=a.input[1]=x[k+j];a.knee=.7f;}p.render(h,k,32);for(int j=0;j<32;++j)y[k+j]=p.output[0][j];}}\n')
cmd=['clang++',*base['flags'],'-I'+str(OUT/'reference128'),'-shared','-dynamiclib',str(source),*[x['path'] for x in cmsis['objects']],'-o',str(OUT/'diagnostic.dylib')]
subprocess.run(cmd,check=True,capture_output=True)
libs=[ctypes.CDLL(str(OUT/'diagnostic.dylib')),ctypes.CDLL('/private/tmp/fatstack-swarm-005/diagnostic.dylib')]
ptr=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')
for dll in libs:dll.probe.argtypes=[ptr,ptr,ctypes.c_int,ctypes.c_int]
diagnostic=[];N=4096;knee=float(np.float32(.7))
law=lambda v:v if abs(v)<knee else np.copysign(knee+(1-knee)*np.tanh((abs(v)-knee)/(1-knee)),v)
a1=quad(lambda phase:law(1.5*np.sin(phase))*np.sin(phase),0,2*np.pi,epsabs=1e-11)[0]/np.pi
for bin_ in (997,1920):
    x=np.ascontiguousarray(signals.tone(signals.time_axis(rate,2*N),rate*bin_/N,1.5),dtype=np.float64)
    phase=2*np.pi*bin_*(np.arange(N,2*N)-32)/N
    ideal=a1*np.sin(phase)
    for kind,dll in zip(('residual','original'),libs):
        for factor in (2,8,128):
            y=np.empty_like(x);dll.probe(x,y,len(x),factor);z=y[N:]
            bins=np.fft.rfft(z);alias=bins.copy();alias[0]=0;alias[bin_]=0
            alias_power=(np.abs(alias[0])**2+np.abs(alias[-1])**2+2*np.sum(np.abs(alias[1:-1])**2))/N**2
            diagnostic.append({'kind':kind,'factor':factor,'frequency_bin':bin_,'frequency_hz':rate*bin_/N,'analytic_fundamental_amplitude':a1,'measured_fundamental_amplitude':float(2*abs(bins[bin_])/N),'nonfundamental_rms_dbfs':db(float(np.sqrt(alias_power))),'ideal_bandlimited_residual_rms_dbfs':db(rms(z-ideal)),'peak':float(np.max(np.abs(z)))})

result={'worker_id':'002','question':'Intentional flat-linear nonlinear-residual oversampling','kind':'experiment','status':'implemented_and_tested','method':'Private actual full Fatstack wrapper reuses shared CMSIS PolyphaseFirF64/CmsisFirF64; adds delayed raw limiter input to filtered Float softclip correction. No antiderivative and no new generic kernel. Declared target in PLAN before build.16 full stereo startup/tail records and separate steady constant-knee analytic diagnostic.','builds':builds,'commands':[cmd],'hashes':{'recipe':sha256(Path(__file__)),'plan':sha256(HERE/'PLAN.json'),'diagnostic_source':sha256(source),'diagnostic_binary':sha256(OUT/'diagnostic.dylib')},'cases':rows,'analytic_diagnostic':diagnostic,'candidate_paths':{'manual':str(OUT/'manual.dylib'),'auto':str(OUT/'auto.dylib')},'conclusions':{'old8_preservation_passes':sum(r['residual8_vs_old8']['screen_pass'] for r in rows),'linear_vs1_passes':sum(r['residual8_vs_old1']['screen_pass'] for r in rows if r['probe'].startswith('quiet')),'residual128_screen_passes':sum(r['residual8_vs_residual128']['screen_pass'] for r in rows),'total':len(rows),'peak_output':max(r['peak_output'] for r in rows)},'limits':['No CPU timings, MPC/hardware or controlled listening. Both FIR chains still run: no cost reduction established.','Intentional new flat-linear topology, not output-preserving current8x replacement; all original comparisons retained.','Residual128 shares interpolation/downsampling filtering bias; convergence against it is not independent ideal-fidelity acceptance.','Analytic constant-knee diagnostic uses a separate4096-sample steady window after4096 warmup; complete full-wrapper records above remain primary.','Product32-frame group delay retained analytically, but full latency/state/ceiling/versioned legacy integration not validated.','Full-wrapper clipper-input is generated by existing base-rate filter/compressor; upstream alias remains.']}
result['conclusions'].update({'decision':'Reject plain residual topology as general replacement with current interpolation filter; retain changed-target diagnostic only.','mechanism':'At22.5kHz/48k amplitude1.5 is attenuated below0.7 knee by U, leaving correctionzero and raw1.5 at2/8/128 versus idealfundamental1.15495786. Not oldADAA endpoint cancellation.','full_wrapper_extreme_peak_dbfs':db(result['conclusions']['peak_output']),'cpu':'No timing; U and D still execute all high-rate FIR work.'})
result['limits'].append('Analytic ideal uses stationary double-precision tanh with Float knee, not exact production Float/FMA arithmetic or a dynamic whole-plugin oracle.')
write_json(HERE/'result.json',result)
print(json.dumps(result['conclusions']))
