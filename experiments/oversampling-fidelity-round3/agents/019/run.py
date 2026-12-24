from pathlib import Path
import sys,os,ctypes,subprocess,difflib
import numpy as np
from scipy.signal import freqz,lfilter
from scipy.optimize import minimize_scalar
ROOT=Path(__file__).resolve().parent; TMP=Path('/private/tmp/fatstack-r3-019')
sys.path.insert(0,str(TMP/'dsp-lab/src'));sys.path.insert(1,'/private/tmp/fatstack-r3-008/dsp-lab/src')
from dsp_lab.provenance import sha256,write_json
# Existing package __path__ doesn't include proposal if installed package won import.
import importlib.util
spec=importlib.util.spec_from_file_location('coefficient_audit',TMP/'dsp-lab/src/dsp_lab/coefficient_audit.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
coeff=Path('/private/tmp/fatstack-r3-008/pair.npz');z=np.load(coeff);target=z['double']; q=z['down'].astype(np.float32)
header=Path('/private/tmp/fatstack-r3-guardband/src/GuardbandCoefficients.h')
import re
parsed=np.array([float.fromhex(s) for s in re.findall(r'([-]?0x[0-9a-f.]+p[-+][0-9]+)f',header.read_text())],dtype=np.float32)
assert np.array_equal(parsed.view('u4'),q.view('u4'))
commands=[];libs={}
for mode,flag in [('off','off'),('fast','fast')]:
 lib=TMP/(mode+'.dylib');cmd=['clang++','-std=c++17','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-O2','-shared','-fPIC','-ffp-contract='+flag,str(ROOT/'probe.cpp'),'-o',str(lib)];subprocess.run(cmd,check=True);commands.append(cmd);p=ctypes.CDLL(str(lib)).process;p.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_void_p];libs[mode]=p
metrics=[];records={};fails=[];rng=np.random.default_rng(190019)
for factor in [2,4,8]:
 stride=8//factor;h=(q[::stride]*stride).astype(np.float32);d=target[::stride]*stride
 m,adv=mod.coefficient_audit(d,h,factor);m['factor']=factor;m['headroom_db_arbitrary_highrate_input']=float(20*np.log10(m['l1']));m['interpolation_max_phase_l1']=float(max(abs(h[r::factor].astype(float)*factor).sum() for r in range(factor)))
 hz,H=freqz(h.astype(float),worN=131073,fs=48000*factor);_,D=freqz(d,worN=131073,fs=48000*factor)
 m.update(passband_max_abs_db=float(max(abs(20*np.log10(abs(H[hz<=20000]))))),stopband_peak_db=float(max(20*np.log10(np.maximum(abs(H[hz>=28000]),1e-300)))),sampled_response_difference_peak=float(max(abs(H-D))))
 # Refine a fresh quantization-error spectral extremum; numerical local search only.
 idx=int(np.argmax(abs(H-D)));lo=hz[max(0,idx-1)];hi=hz[min(len(hz)-1,idx+1)]
 e=h.astype(float)-d
 fit=minimize_scalar(lambda f:-abs(np.exp(-2j*np.pi*f/(48000*factor)*np.arange(len(h)))@e),bounds=(lo,hi),method='bounded');freq=float(fit.x);m['adversarial_frequency_hz']=freq
 n=4096;t=np.arange(n);cases={'coefficient_error_sign':np.r_[adv[::-1],np.zeros(n-len(h))].astype('f4'),'peak_l1_sign':np.r_[np.sign(h)[::-1],np.zeros(n-len(h))].astype('f4'),'frequency_burst':(np.cos(2*np.pi*freq*t/(48000*factor))*(t<2048)).astype('f4'),'state_events':np.r_[np.zeros(129),rng.uniform(-1,1,1900),np.zeros(n-2029)].astype('f4')}
 m['cases']=[]
 for name,x in cases.items():
  ref=lfilter(d,[1.],x.astype(float));quant=lfilter(h.astype(float),[1.],x.astype(float));item={'case':name,'coefficient_only_peak_error':float(max(abs(quant-ref))),'double_quantized_peak':float(max(abs(quant)))}
  for mode,p in libs.items():
   ys=[]
   for block in [1,37,128,511]:
    y=np.zeros(n,dtype='f4');p(h.ctypes.data,len(h),x.ctypes.data,n,block,y.ctypes.data);ys.append(y)
   item[mode]={'actual_float_peak_error_vs_double_target':float(max(abs(ys[0].astype(float)-ref))),'actual_mac_peak_error_vs_double_quantized':float(max(abs(ys[0].astype(float)-quant))),'output_peak':float(max(abs(ys[0]))),'all_blocks_bit_identical':all(np.array_equal(y.view('u4'),ys[0].view('u4')) for y in ys),'finite':bool(np.isfinite(ys[0]).all())}
   records[f'{factor}_{name}_{mode}']=ys[0]
  records[f'{factor}_{name}_input']=x;item['observed_mac_error_exceeds_coefficient_only_l1']=max(item[k]['actual_float_peak_error_vs_double_target'] for k in libs)>m['quantization_l1'];m['cases'].append(item)
 for key,ok in [('bit_symmetry',m['bit_symmetric']),('phase_dc_1e-6',m['phase_dc_error']<=1e-6),('passband_0.05db',m['passband_max_abs_db']<=.05),('stopband_minus75db',m['stopband_peak_db']<=-75)]:
  if not ok:fails.append({'factor':factor,'gate':key,'metrics':{k:v for k,v in m.items() if k!='cases'}})
 for c in m['cases']:
  if c['observed_mac_error_exceeds_coefficient_only_l1']:
   fails.append({'factor':factor,'case':c['case'],'rejected_claim':'coefficient_quantization_L1_alone_bounds_actual_Float32_output_error','coefficient_only_L1':m['quantization_l1'],'observed_actual_peak_error':max(c[k]['actual_float_peak_error_vs_double_target'] for k in libs),'classification':'counterexample_to_incomplete_bound_not_filter_response_gate'})
 metrics.append(m)
np.savez(TMP/'records.npz',**records)
paths=[ROOT/'run.py',ROOT/'probe.cpp',coeff,header,Path('/private/tmp/fatstack-r3-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp'),TMP/'off.dylib',TMP/'fast.dylib',TMP/'records.npz',TMP/'dsp-lab/src/dsp_lab/coefficient_audit.py',TMP/'dsp-lab/docs/COEFFICIENT_AUDIT_019.md']
patch=''
for p in paths[-2:]:patch+=''.join(difflib.unified_diff([],p.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(p.relative_to(TMP/'dsp-lab'))))
(ROOT/'shared-proposal.patch').write_text(patch)
write_json(ROOT/'result.json',dict(worker_id='019',question='Actual guardband Float32 coefficient and MAC adversary versus double design',kind='numeric_falsification_and_contract',status='complete_isolated_numeric_probe',method='Exact actual hexadecimal prototype checked against008 down taps; power-of-two factor decimation. Existing private DSP Lab FirF32 compiled with contraction off/fast; zero startup, complete4096sample events and tails, no fitted alignment. Signed histories attain coefficient-error and output L1 in real arithmetic. Fresh quantization-error frequency refined numerically. Four block partitions compare bits.',commands=commands+[{'run':'OPENBLAS_NUM_THREADS=1 /private/tmp/fatstack-1.3-release-venv/bin/python '+str(ROOT/'run.py')}],hashes={str(p):sha256(p) for p in paths},scalar_metrics=metrics,full_failures=fails,conclusion='See per-factor response gates. Bit symmetry and phase-DC are measured separately from MAC rounding. Actual Float32 MAC errors are not bounded by coefficient quantization L1 alone. No speed, listening, hardware or complete-plugin claim.',limitations=['Dense-grid response plus local frequency optimization is not a formal continuum bound.','Only existing scalar FirF32 backend executed; CMSIS/NEON summation orders not certified.','Prototype inputs and scalar finite arithmetic, not full nonlinear plugin.','Headroom L1 is per filter for arbitrary bounded high-rate history; interpolation-reachable histories impose additional constraints.','No approved audibility threshold; exact-equality differences remain diagnostics.','Double design target is008, not independent ideal fidelity oracle.'],artifacts={'runnable':str(ROOT/'run.py'),'records':str(TMP/'records.npz'),'private_shared':str(TMP/'dsp-lab'),'patch':str(ROOT/'shared-proposal.patch')}))
print([(m['factor'],m['bit_symmetric'],m['phase_dc_error'],m['l1'],m['quantization_l1'],max(c[k]['actual_float_peak_error_vs_double_target'] for c in m['cases'] for k in libs)) for m in metrics]);print('all retained counterexamples/failures',len(fails))
