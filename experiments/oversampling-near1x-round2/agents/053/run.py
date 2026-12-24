from pathlib import Path
import ctypes,json,sys,subprocess,difflib
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json,toolchain
from dsp_lab.metrics import rms,db
A=Path(__file__).resolve().parent;ROOT=A.parents[3];P=Path('/private/tmp/fatstack-r2-053');P.mkdir(exist_ok=True)
D=P/'dsp-lab';H=D/'src/dsp_lab/include/dsp_lab/power_residual_taylor.hpp';H.parent.mkdir(parents=True,exist_ok=True)
header='''// SPDX-License-Identifier: MIT
#pragma once
namespace dsp_lab::runtime {
// Fourth-order binomial residual (1+x)^p-1. Preconditions finite x,p; x>-1.
// Polynomial only: caller owns range/error policy. No state, allocation or latency.
template<class T> inline T powerResidualTaylor4(T x,T p) noexcept {
 const T c2=p*(p-T(1))/T(2),c3=c2*(p-T(2))/T(3),c4=c3*(p-T(3))/T(4);
 return x*(p+x*(c2+x*(c3+x*c4)));
}
}
''';H.write_text(header)
(D/'docs').mkdir(exist_ok=True);(D/'docs/API.md').write_text('powerResidualTaylor4<T>(x,p) returns degree4 binomial residual in dimensionless units. Finite x,p, x>-1. No range guard, hidden state, allocation, errors, IO or latency. Explicit separate operations; compile contraction off. Caller owns numerical error policy and composition. For p=-.9 and0<=x<=.125, real Taylor fifth derivative magnitude decreases with x; remainder <=abs(p(p-1)(p-2)(p-3)(p-4))*x^5/120. Float and production-fastapprox mismatch remain separate. Test: contracts.cpp; example powerResidualTaylor4(.05f,-.9f).\n')
cpp=P/'probe.cpp';cpp.write_text('''#include "DynamicsMath.h"
#include <dsp_lab/power_residual_taylor.hpp>
#include <cassert>
extern "C" void curve(const float*x,float*y,float*z,int n,float th){for(int i=0;i<n;i++){float l=std::abs(x[i]);float g=fatstackDynamics::reduction(l,th);float e=l/th-1.f;float a=(e>=0.f&&e<=.125f)?1.f+dsp_lab::runtime::powerResidualTaylor4(e,-.9f):g;y[i]=x[i]*g;z[i]=x[i]*a;}}
extern "C" void compressor(const float*x,float*y,float*z,int n,float th){double env=0;for(int i=0;i<n;i++){float l=std::max(std::abs(x[2*i]),std::abs(x[2*i+1]));env=fatstackDynamics::envelope(env,l);float level=float(env),g=fatstackDynamics::reduction(level,th),e=level/th-1.f;float a=(e>=0.f&&e<=.125f)?1.f+dsp_lab::runtime::powerResidualTaylor4(e,-.9f):g;for(int c=0;c<2;c++){y[2*i+c]=x[2*i+c]*g;z[2*i+c]=x[2*i+c]*a;}}}
extern "C" void gains(const float*x,float*y,float*z,int n){for(int i=0;i<n;i++){y[i]=fatstackDynamics::reduction(x[i],1.f);z[i]=1.f+dsp_lab::runtime::powerResidualTaylor4(x[i]-1.f,-.9f);}}
''')
flags=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(H.parents[1]),'-I'+str(get_include()),'-I'+str(ROOT/'plugins/Fatstack/src')]
cmd=flags+['-shared','-dynamiclib',str(cpp),'-o',str(P/'probe.dylib')];subprocess.run(cmd,check=True,capture_output=True)
lib=ctypes.CDLL(str(P/'probe.dylib'));ptr=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');lib.curve.argtypes=[ptr,ptr,ptr,ctypes.c_int,ctypes.c_float];lib.compressor.argtypes=lib.curve.argtypes;lib.gains.argtypes=[ptr,ptr,ptr,ctypes.c_int]
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
raw={};rows=[];N=16384;fs=44100;t=signals.time_axis(fs,N)
for name,amp,freq in [('near_threshold',.24,997.),('hot_modulated',1.5,7997.),('high_frequency',.3,17003.)]:
 env=np.ones(N);env[:512]=0;env[512:1024]=np.linspace(0,1,512);env[-2048:]=0
 l=signals.tone(t,freq,amp)*(1+.3*np.sin(2*np.pi*73*t))*env;r=signals.tone(t,freq*1.173,amp*.85)*env
 x=np.ascontiguousarray(signals.stereo(l,r),dtype=np.float32);y=np.empty_like(x);z=np.empty_like(x);lib.compressor(x,y,z,N,.2)
 m=study.score(y,z,fs);rows.append({'name':name,'metrics':m,'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest()});raw[name+'_input']=x;raw[name+'_production']=y;raw[name+'_residual']=z
levels=np.linspace(1,1.125,1000001,dtype=np.float32);g=np.empty_like(levels);a=np.empty_like(levels);lib.gains(levels,g,a,len(g));ideal=levels.astype(float)**(-.9)
primitive={'points':len(g),'max_error_vs_production':float(np.max(np.abs(a-g))),'max_error_vs_ideal_power':float(np.max(np.abs(a-ideal))),'production_vs_ideal_max':float(np.max(np.abs(g-ideal))),'real_remainder_bound_at_endpoint':float(abs(np.prod([-.9-i for i in range(5)]))*.125**5/120),'gain_at_threshold_production':float(g[0]),'gain_at_threshold_surrogate':float(a[0])}
deep=np.array([5.0],np.float32);dg=np.empty_like(deep);da=np.empty_like(deep);lib.gains(deep,dg,da,1)
primitive['unguarded_ratio5_gain_production']=float(dg[0]);primitive['unguarded_ratio5_gain_surrogate']=float(da[0]);primitive['max_error_ratio']=float(levels[np.argmax(np.abs(a-g))])
# Secondary stationary, instantaneous-level transfer: separates gain-curve alias potential from slow actual envelope.
M=8192;bin=1365;amp=.24;refs=[];periodic={}
for factor in [1,64,128]:
 tt=signals.time_axis(48000*factor,M*factor);xx=np.ascontiguousarray(signals.tone(tt,48000*bin/M,amp),dtype=np.float32);yy=np.empty_like(xx);zz=np.empty_like(xx);lib.curve(xx,yy,zz,len(xx),.2)
 if factor==1:direct=yy;surrogate=zz
 else:
  sp=np.fft.rfft(yy)/(M*factor);lo=sp[:M//2+1].copy();lo[-1]=0;refs.append(np.fft.irfft(lo,n=M)*M)
 raw['periodic_'+str(factor)]=yy
alias={'diagnostic':'Instantaneous rectified level; NOT actual Fatstack envelope/control topology','direct1x_vs_periodic_ideal128_rms_dbfs':float(db(rms(direct-refs[1]))),'surrogate1x_vs_periodic_ideal128_rms_dbfs':float(db(rms(surrogate-refs[1]))),'reference64_vs128_rms_dbfs':float(db(rms(refs[0]-refs[1]))),'frequency_hz':48000*bin/M,'amplitude':amp,'threshold':.2}
np.savez(P/'raw-records.npz',**raw)
contracts=P/'contracts.cpp';contracts.write_text('''#include <dsp_lab/power_residual_taylor.hpp>
#include <cmath>
#include <cassert>
int main(){assert(dsp_lab::runtime::powerResidualTaylor4(0.f,-.9f)==0);for(int i=0;i<=10000;i++){double x=.125*i/10000.;double p=dsp_lab::runtime::powerResidualTaylor4(x,-.9);double b=std::abs((-.9)*(-1.9)*(-2.9)*(-3.9)*(-4.9))*std::pow(x,5)/120.;assert(std::abs(p-(std::pow(1+x,-.9)-1))<=b+2e-15);}}
''');testcmd=flags+[str(contracts),'-o',str(P/'contracts')];subprocess.run(testcmd,check=True,capture_output=True);subprocess.run([str(P/'contracts')],check=True)
san=flags+['-fsanitize=address,undefined',str(contracts),'-o',str(P/'contracts-san')];subprocess.run(san,check=True,capture_output=True);subprocess.run([str(P/'contracts-san')],check=True)
testcopy=D/'tests/cpp/power_residual_taylor.cpp';testcopy.parent.mkdir(parents=True,exist_ok=True);testcopy.write_text(contracts.read_text())
patch=''
for f in [H,D/'docs/API.md',testcopy]:
 patch+=''.join(difflib.unified_diff([],f.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(f.relative_to(D))))
(A/'dsp-lab.patch').write_text(patch)
(A/'API.md').write_text((D/'docs/API.md').read_text())
result={'worker_id':'053','question':'Compressor gain residual approximation and upstream alias diagnostic','kind':'experiment','status':'bounded_isolated_experiment','method':'Native AppleARM64 production Float fastapprox reduction/envelope, guarded degree4 real-power residual over ratio1..1.125. Complete stereo startup/attacks/tails; no clipping stage. Independent periodic Fourier64/128 instantaneous-level transfer diagnostic is explicitly secondary and not actual slow-envelope plugin alias.','commands':[cmd,testcmd,san,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'source':sha256(cpp),'binary':sha256(P/'probe.dylib'),'recipe':sha256(A/'run.py'),'plan':sha256(A/'PLAN.md'),'shared_header':sha256(H),'production_dynamics':sha256(ROOT/'plugins/Fatstack/src/DynamicsMath.h'),'fastapprox':sha256(ROOT/'plugins/Fatstack/src/FastApproxMath.h'),'raw_records':sha256(P/'raw-records.npz')},'scalar_results':{'primary_records':rows,'primitive':primitive,'secondary_alias':alias,'generic_contracts':10002,'contracts_sanitized':True},'conclusion':'Local real-power residual is not a transparent replacement for the production approximate log/exp gain law. Upstream nonlinear gain can generate aliasing before the final clipper, which final clipper oversampling cannot undo. This diagnostic does not quantify complete-plugin alias reduction or cost.','limits':['Isolated compressor topology, not SDK wrapper, adaptive ceilings,32frame delay,state or full-core integration.','Primary envelope uses existing44100 decay policy, fixedthreshold=.2 and supplied stereo linked peak; actual plugin threshold/makeup/filter/control composition not included.','Secondary periodic reference uses instantaneous level, not actual slow envelope; it establishes gain-curve alias potential only. No continuous-time or full-plugin oracle.','Fourth-order real-power remainder excludes Float arithmetic and production fastapprox mismatch. Guard boundaries can introduce discontinuity.','No CPU clocks, hardware, listening or universal quality claim.'],'candidate_path':str(P/'probe.dylib'),'toolchain':toolchain()}
write_json(A/'result.json',result);print(json.dumps({'primary_screens':[r['metrics']['screen_pass'] for r in rows],'primitive':primitive,'alias':alias},indent=2))
