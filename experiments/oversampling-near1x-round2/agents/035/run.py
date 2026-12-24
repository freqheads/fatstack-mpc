from pathlib import Path
import sys,ctypes,subprocess,json,difflib,hashlib
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json,toolchain
A=Path(__file__).resolve().parent;ROOT=A.parents[3];P=Path('/private/tmp/fatstack-r2-035');P.mkdir(exist_ok=True)
H=P/'dsp-lab/src/dsp_lab/include/dsp_lab/power_residual.hpp';H.parent.mkdir(parents=True,exist_ok=True)
header='''// SPDX-License-Identifier: MIT
#pragma once
namespace dsp_lab::runtime {
// Separable odd degree-five residual. Finite scalar z; no domain bound implied.
// For z=dot(h,x), coefficients multiply rank-one lag tensors h^3 and h^5.
template<class T> inline T oddPowerResidual5(T z,T cubic,T quintic) noexcept {
 const T z2=z*z; return z*z2*(cubic+quintic*z2);
}
}
''';H.write_text(header)
source='''#include <dsp_lab/runtime_fir.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <dsp_lab/power_residual.hpp>
#include <cmath>
#include <algorithm>
#include <vector>
double approx(double x,float k){double a=std::abs(x),s=1.-k;if(a<k)return x;double z=(a-k)/s;return std::copysign(a+s*dsp_lab::runtime::oddPowerResidual5(z,-1./3.,2./15.),x);}
extern "C" double residual(double z){return dsp_lab::runtime::oddPowerResidual5(z,-1./3.,2./15.);}
extern "C" void render(const double*in,double*out,int frames,int mode,double*stats){
 int f=8;float k=.9f;std::vector<double>h(32*f+1);double sum=0;constexpr double pi=3.14159265358979323846;
 for(int j=0;j<int(h.size());++j){double t=j-(h.size()-1)/2.;double fc=.46/f;h[j]=(t==0?2*fc:sin(2*pi*fc*t)/(pi*t))*(.42-.5*cos(2*pi*j/(h.size()-1))+.08*cos(4*pi*j/(h.size()-1)));sum+=h[j];}
 for(auto&v:h)v/=sum;auto ih=h;for(auto&v:ih)v*=f;stats[0]=0;stats[1]=0;stats[2]=0;for(auto v:h)stats[2]+=abs(v);
 dsp_lab::runtime::PolyphaseFirF64<dsp_lab::runtime::FirF64>up;dsp_lab::runtime::FirF64 down;up.configure(ih,f,32);down.configure(h,32*f,f);
 double base[32],hi[256],low[32];for(int start=0;start<frames;start+=32){int n=std::min(32,frames-start);for(int i=0;i<n;++i)base[i]=mode==2?approx(in[start+i],k):in[start+i];up.process(base,hi,n);
 for(int i=0;i<n*f;++i){double z=std::max(0.,(abs(hi[i])-k)/(1.-k));if(mode!=2){stats[0]=std::max(stats[0],z);stats[1]+=z>.25;}if(mode==0)hi[i]=dsp_lab::runtime::softClip(float(hi[i]),k);else if(mode==1)hi[i]=approx(hi[i],k);}
 down.process(hi,low,n*f);for(int i=0;i<n;++i)out[start+i]=float(low[i]);}}
'''
cpp=P/'probe.cpp';cpp.write_text(source)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(H.parents[1]),'-I'+str(get_include()),'-shared','-dynamiclib',str(cpp),'-o',str(P/'probe.dylib')]
subprocess.run(cmd,check=True,capture_output=True);lib=ctypes.CDLL(str(P/'probe.dylib'));ptr=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');lib.render.argtypes=[ptr,ptr,ctypes.c_int,ctypes.c_int,ptr];lib.residual.argtypes=[ctypes.c_double];lib.residual.restype=ctypes.c_double
sys.path.insert(0,str(ROOT/'experiments/adaptive-oversampling'));import run_study as study
N=8192;fs=48000;t=signals.time_axis(fs,N-2048);rows=[];raw={}
for name,body in [('quiet',signals.tone(t,997,.1)),('near_knee',.91+signals.tone(t,997,.005)),('deep',signals.tone(t,997,1.5)),('two_tone',signals.tone(t,631,1.)+signals.tone(t,11003,.4)),('impulse',np.r_[1.5,np.zeros(len(t)-1)])]:
 x=np.ascontiguousarray(np.r_[np.zeros(512),body,np.zeros(1536)],dtype=np.float64);ys=[];stats=[]
 for mode in range(3):
  y=np.empty_like(x);s=np.zeros(3);lib.render(x,y,N,mode,s);ys.append(y);stats.append(s.tolist())
 stereo=lambda y:np.column_stack([y,y]).astype(np.float32)
 rows.append({'name':name,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'rank_terms_vs_actual8':study.score(stereo(ys[0]),stereo(ys[1]),fs),'diagonal_vs_rank_terms':study.score(stereo(ys[1]),stereo(ys[2]),fs),'max_normalized_argument':stats[1][0],'outside_declared_domain_high_samples':int(stats[1][1]),'real_remainder_bound_if_domain_valid':(1.-float(np.float32(.9)))*17/315*stats[1][0]**7*stats[1][2] if stats[1][0]<=.25 else None,'candidate_max_abs':float(max(abs(ys[1]))),'down_l1':stats[1][2]});raw[name]=np.column_stack([x]+ys)
# Exact algebraic mixed-lag witness: (a+b)^3 versus a^3+b^3. Tensor powers need cross terms.
a,b=.2,.3;full=(a+b)**3;diag=a**3+b**3;cross=3*a*a*b+3*a*b*b
assert abs(full-(diag+cross))<1e-16 and abs(full-diag)>.08
checks=[abs(lib.residual(float(z))-(-z**3/3+2*z**5/15)) for z in np.linspace(-2,2,257)];assert max(checks)<1e-14
np.savez(P/'complete-records.npz',**raw)
patch=''.join(difflib.unified_diff([],header.splitlines(True),fromfile='/dev/null',tofile='b/src/dsp_lab/include/dsp_lab/power_residual.hpp'));(A/'dsp-lab.patch').write_text(patch)
(A/'API.md').write_text('Private DSP Lab oddPowerResidual5<T>(z,cubic,quintic): returns cubic*z^3+quintic*z^5 in explicit ordered products. Finite scalar arguments, no allocation/state/ownership/latency. No polynomial domain or overflow guarantee is implicit. For z=dot(h,x), terms represent separable rank-one Volterra lag tensors; moving powers before filtering omits mixed-lag products. Actual native257 scalar contracts plus mixed-lag identity are in run.py. Existing DSP Lab FIR APIs are reused. Thin Fatstack adapter supplies .9 knee, shifted/scaled piecewise law and filter recipe; it is an approximation, not shared policy.\n')
result={'worker_id':'035','question':'Low-rank Volterra polynomial residual convolution with declared error','kind':'experiment','status':'bounded_counterexample_not_promoted','method':'Native AppleARM64 isolated8x actual Float tanh/F64 FIR versus separable cubic+quintic residual at each interpolation phase and diagonal base-rate shortcut. Full8192startup/tail records; no fitted gain/delay/normalization. New residual approximation target declared PLAN before render.','commands':[cmd,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'recipe':sha256(A/'run.py'),'plan':sha256(A/'PLAN.md'),'source':sha256(cpp),'binary':sha256(P/'probe.dylib'),'shared_header':sha256(H),'production_curve':sha256(Path(get_include())/'dsp_lab/runtime_dynamics.hpp'),'raw_records':sha256(P/'complete-records.npz')},'contracts':{'native_scalar_checks':257,'max_ordering_residual':max(checks),'mixed_lag_cubic_full':full,'diagonal':diag,'omitted_cross_terms':cross,'real_tanh_remainder':'For |z|<=.25 alternating Taylor degree5 remainder <=17|z|^7/315, multiplied by span and decimatorL1; Float/libm rounding separate.'},'scalar_results':rows,'conclusion':'Separable polynomial evaluation retains mixed-lag interactions but does not eliminate the high-rate interpolated nonlinear path; moving powers to base rate loses cross terms. Only narrow-domain records qualify the declared real remainder, and deep extrapolation fails badly. No useful universal shortcut established.','limits':['Isolated native clipper only, not SDK wrapper, versioned state, totalCPU, hardware or listening.','No improved-reference/quality-over1x gate performed; actual samefilter8x preservation and approximation falsification only.','Rank-one terms per phase still require phase-specific filtered powers/decimation; no CPU saving inferred.','Real remainder excludes Float/libm rounding; production actual knee metadata/timevariation untested.','Full records duplicatedmono synthetic; no human hearing threshold.'],'candidate_path':str(P/'probe.dylib'),'toolchain':toolchain()}
write_json(A/'result.json',result)
print(json.dumps({'rows':[{'name':r['name'],'screen':r['rank_terms_vs_actual8']['screen_pass'],'peak':r['rank_terms_vs_actual8']['residual_peak_dbfs'],'diagonal_rms':r['diagonal_vs_rank_terms']['residual_rms_dbfs'],'max_z':r['max_normalized_argument'],'outside':r['outside_declared_domain_high_samples'],'max_output':r['candidate_max_abs']} for r in rows],'mixed_lag_cross':cross},indent=2))
