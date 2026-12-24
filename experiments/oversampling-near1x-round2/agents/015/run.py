from pathlib import Path
import ctypes,sys,subprocess,json,hashlib,difflib
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.metrics import rms,db
from dsp_lab.provenance import sha256,write_json,toolchain
A=Path(__file__).resolve().parent;ROOT=A.parents[3];P=Path('/private/tmp/fatstack-r2-015');P.mkdir(exist_ok=True)
S=P/'dsp-lab';H=S/'src/dsp_lab/include/dsp_lab/truncated_power.hpp';H.parent.mkdir(parents=True,exist_ok=True)
header='''// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
namespace dsp_lab::runtime {
// Cubic term whose third derivative jumps by jump at threshold.
// Finite scalar inputs, no state/allocation/delay. No remainder bound implied.
template<class T> inline T thirdDerivativeStep(T x,T threshold,T jump) noexcept {
 const T p=std::max(T(0),x-threshold);return (jump/T(6))*p*p*p;
}
}
'''
H.write_text(header)
cpp=P/'probe.cpp';cpp.write_text('''#include <dsp_lab/runtime_dynamics.hpp>
#include <dsp_lab/truncated_power.hpp>
#include <cmath>
extern "C" double basis(double x,double threshold,double jump){return dsp_lab::runtime::thirdDerivativeStep(x,threshold,jump);}
extern "C" void curves(const double*x,double*y,double*p,int n,float k){
 for(int i=0;i<n;++i){const float v=float(x[i]);y[i]=dsp_lab::runtime::softClip(v,k);
 const double s=1-double(k),a=std::abs(double(v));
 p[i]=std::copysign(a+dsp_lab::runtime::thirdDerivativeStep(a,double(k),-2/(s*s)),v);}}
''')
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(H.parents[1]),'-I'+str(get_include()),'-shared','-dynamiclib',str(cpp),'-o',str(P/'probe.dylib')]
subprocess.run(cmd,check=True,capture_output=True)
lib=ctypes.CDLL(str(P/'probe.dylib'));ptr=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');lib.curves.argtypes=[ptr,ptr,ptr,ctypes.c_int,ctypes.c_float]
def curves(x,k):
 x=np.ascontiguousarray(x,dtype=np.float64);y=np.empty_like(x);p=np.empty_like(x);lib.curves(x,y,p,len(x),k);return y,p
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
N=8192;F=128;fs=48000;k=np.float32(.7);rows=[]
# Intentional surrogate objective: cubic Taylor of actual normalized tanh, not a transparent redesign.
# Periodic Fourier oracle is independently ideal-lowpass truncated, not product FIR and not startup oracle.
for name,b,offset,amp in [('below_knee',1531,0,.1),('crossing',1531,0,1.5),('no_crossing_biased',1531,1,.25),('deep_crossing',1531,0,3.)]:
 t=signals.time_axis(fs,N);x=offset+signals.tone(t,fs*b/N,amp);y,p=curves(x,k)
 th=np.arange(N*F,dtype=np.float64)/(N*F);xh=offset+amp*np.sin(2*np.pi*b*th);yh,_=curves(xh,k)
 spec=np.fft.rfft(yh)/(N*F);low=spec[:N//2+1].copy();low[-1]=0;ideal=np.fft.irfft(low,n=N)*N
 events=int(np.count_nonzero((abs(x)>=k)!=np.roll(abs(x)>=k,1)))
 stereo=lambda v:np.column_stack([v,v]).astype(np.float32)
 rows.append({'name':name,'frequency_hz':fs*b/N,'offset':offset,'amplitude':amp,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'knee_crossings_periodic':events,'surrogate_vs_actual_complete':study.score(stereo(y),stereo(p),fs),'direct1x_vs_periodic_ideal_lowpass_rms_dbfs':db(rms(y-ideal)),'surrogate_vs_periodic_ideal_lowpass_rms_dbfs':db(rms(p-ideal)),'surrogate_max_abs':float(np.max(abs(p))),'scope':'Original full8192 periodic record, no alignment/gain/trim; periodic oracle does not qualify startup/tails or product latency.'})
# Native generic value contracts, including inactive half-line and scaling.
lib.basis.argtypes=[ctypes.c_double]*3;lib.basis.restype=ctypes.c_double
basis_values=[lib.basis(v,1.,6.) for v in [-5.,1.,2.,3.]]
assert basis_values==[0.,0.,1.,8.]
assert lib.basis(3.,1.,-12.)==-16.
assert lib.basis(0.,-1.,6.)==1.
# Numeric analytical third derivative at knee in normalized coordinate: 0 inside, -2/span² outside.
s=float(1-k)
contracts={'value_continuity':True,'first_derivative_inside_and_outside_at_knee':1.,'second_derivative_inside_and_outside_at_knee':0.,'third_derivative_inside':0.,'third_derivative_outside':-2/(s*s),'generic_cubic_values_measured':basis_values,'generic_contract_checks':6,'derivative_values_policy':'Analytical real-valued limits, not numerical Float derivatives','tanh_cubic_remainder_leading_term':'2*span*z^5/15; cubic is local, no global bound'}
patch=''.join(difflib.unified_diff([],header.splitlines(True),fromfile='/dev/null',tofile='b/src/dsp_lab/include/dsp_lab/truncated_power.hpp'));(A/'dsp-lab.patch').write_text(patch)
(A/'API.md').write_text('''Private DSP Lab proposal: thirdDerivativeStep<T>(x,threshold,jump) returns jump/6*max(0,x-threshold)^3. Input/output scalar units caller-defined; jump has output/input^3 units. Finite arguments required; no state, ownership, allocation or delay. Explicit ordered multiplication; no FP environment changes. This is a polynomial basis, not a bandlimited correction or guaranteed tanh approximation. Reconstruct/run with run.py; actual native probe links shared production softClip. Generic value/derivative contracts and production curve counterexamples are retained in result.json. No API is integrated or published.\n''')
result={'worker_id':'015','question':'Actual C2 knee third-derivative event surrogate and alias error','kind':'experiment','status':'bounded_counterexample_rejects_event_only_shortcut','method':'Native AppleARM64 production sharedFloat/FMAsoftClip versus local cubic third-derivative-step surrogate; actual shifted/scaledTANH knee. Full8192sample periodic numeric diagnostics; independent128x Fourier ideal-lowpass periodic oracle; no fitted gain/delay/normalization. Explicitly not fullwrapper.','commands':[cmd,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'recipe':sha256(A/'run.py'),'native_source':sha256(cpp),'binary':sha256(P/'probe.dylib'),'private_shared_header':sha256(H),'production_curve':sha256(Path(get_include())/'dsp_lab/runtime_dynamics.hpp')},'contracts':contracts,'scalar_results':rows,'conclusion':'Knee is C2 with third derivative jumps, but local cubic grows without bound and fails deep nonlinear preservation. Biased signal has zero knee events yet nonzero folded alias; correcting only knee crossings cannot represent smooth TANH-region nonlinear curvature. No complete correction algorithm is promoted.','limits':['Isolated native primitive, not full Fatstack wrapper or totalCPU; no timing/hardware/listening.','No BLEP/BLAMP correction kernel integrated: this falsifies crossing-only sufficiency and global cubic extrapolation, not all possible higher-order event algorithms.','Periodic Fourier ideal preserves only belowNyquist bins and does not validate startup/tails or32frame latency.128x quadrature convergence not independently qualified.','Synthetic complete records duplicatedmono; no realprogrammaterial; finite metrics nothearing threshold.','ActualFloatcurve has rounding discontinuities not captured by realvalued C2 derivative analysis.'] ,'candidate_path':str(P/'probe.dylib'),'toolchain':toolchain()}
write_json(A/'result.json',result)
print(json.dumps({'contracts':contracts,'rows':[{k:v for k,v in r.items() if k!='surrogate_vs_actual_complete'} for r in rows]},indent=2))
