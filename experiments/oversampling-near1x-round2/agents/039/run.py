from pathlib import Path
import ctypes,json,subprocess,sys,difflib,shutil
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent; R=A.parents[3]; P=Path('/private/tmp/fatstack-r2-039'); S=P/'dsp-lab'; I=S/'src/dsp_lab/include/dsp_lab'; I.mkdir(parents=True,exist_ok=True)
header='''#pragma once
#include <cmath>
#include <algorithm>
namespace dsp_lab::runtime {
struct LinearContribution {double estimate=0,bound=0; bool eligible=false;};
// Given exact real endpoint values and |f''|<=curvature between a,c,
// linearly interpolate f(b), only for b within [a,c]. Bound is in output units.
inline LinearContribution selectiveLinearContribution(double a,double b,double c,double fa,double fc,double curvature,double allowance,double budget) noexcept {
 LinearContribution r;
 if(!(std::isfinite(a)&&std::isfinite(b)&&std::isfinite(c)&&std::isfinite(fa)&&std::isfinite(fc)&&std::isfinite(curvature)&&curvature>=0&&allowance>=0&&budget>=0)||a==c||b<std::min(a,c)||b>std::max(a,c))return r;
 r.bound=.5*curvature*std::abs((b-a)*(b-c))+allowance;
 r.estimate=fa+(fc-fa)*((b-a)/(c-a)); r.eligible=r.bound<=budget; return r;
}
}
'''
(I/'runtime_selective_linear.hpp').write_text(header)
shutil.copy('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp',I)
source='''#include <dsp_lab/runtime_selective_linear.hpp>
#include <dsp_lab/runtime_fir_f32.hpp>
#include <dsp_lab/runtime_fir.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <vector>
#include <cmath>
#include <cassert>
extern "C" void render(const float* input,double* baseline,double* candidate,double* bounds,int frames,int factor,float knee,double budget,double gain,unsigned long long* counts){
 std::vector<float> taps(32*factor+1),interp; double sum=0; const double pi=std::acos(-1.);
 for(int j=0;j<int(taps.size());++j){double t=j-16*factor,fc=.46/factor; double h=(t==0?2*fc:std::sin(2*pi*fc*t)/(pi*t))*(.42-.5*std::cos(2*pi*j/(taps.size()-1))+.08*std::cos(4*pi*j/(taps.size()-1))); taps[j]=float(h);sum+=h;}
 for(auto& h:taps)h=float(h/sum);interp=taps;for(auto&h:interp)h*=factor;
 dsp_lab::runtime::PolyphaseFirF32<dsp_lab::runtime::FirF32> up;up.configure(interp,factor,frames);
 dsp_lab::runtime::FirF32 d0,d1;d0.configure(taps,frames*factor,factor);d1.configure(taps,frames*factor,factor);
 std::vector<double> absT;double l1=0;for(auto h:taps){absT.push_back(std::abs(double(h)));l1+=std::abs(double(h));}
 dsp_lab::runtime::FirF64 db;db.configure(absT,frames*factor,factor);
 std::vector<float> high(frames*factor),exact(high.size()),approx(high.size()),lo0(frames),lo1(frames);std::vector<double> errors(high.size()),lowbound(frames);
 up.process(input,high.data(),frames);
 // Endpoints are evaluated; odd samples only evaluated if interval guard fails.
 for(size_t j=0;j<high.size();j+=2){exact[j]=approx[j]=dsp_lab::runtime::softClip(high[j],knee);++counts[0];}
 for(size_t j=1;j<high.size();j+=2){
  exact[j]=dsp_lab::runtime::softClip(high[j],knee);
  bool ok=false;
  if(j+1<high.size()&&knee<1){auto q=dsp_lab::runtime::selectiveLinearContribution(high[j-1],high[j],high[j+1],exact[j-1],exact[j+1],.7698003589195011/(1-double(knee)),1e-6,budget/(gain*l1));
   if(q.eligible){approx[j]=float(q.estimate);errors[j]=q.bound;ok=true;++counts[1];}
  }
  if(!ok){approx[j]=exact[j];++counts[0];}
 }
 d0.process(exact.data(),lo0.data(),exact.size());d1.process(approx.data(),lo1.data(),approx.size());db.process(errors.data(),lowbound.data(),errors.size());
 for(int j=0;j<frames;++j){baseline[j]=gain*lo0[j];candidate[j]=gain*lo1[j];bounds[j]=gain*lowbound[j]+gain*4e-6;}
 // Negative control: unchecked neighboring-output average ignores actual middle input.
 counts[2]=0;for(size_t j=1;j+1<high.size();j+=2){float guess=.5f*(exact[j-1]+exact[j+1]);if(std::abs(guess-exact[j])>1e-3f)++counts[2];}
}
'''
(A/'probe.cpp').write_text(source)
cmd=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(I.parent),'-I'+str(get_include()),'-shared','-dynamiclib',str(A/'probe.cpp'),'-o',str(P/'probe.dylib')]
subprocess.run(cmd,check=True,capture_output=True)
dll=ctypes.CDLL(str(P/'probe.dylib'));fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');up=np.ctypeslib.ndpointer(np.uint64,flags='C_CONTIGUOUS');dll.render.argtypes=[fp,dp,dp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_float,ctypes.c_double,ctypes.c_double,up]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
n=8192;t=signals.time_axis(48000,n);data={}
for name,f,a in [('quiet',997,.2),('near_knee',997,.72),('hot_lf',997,2),('hot_hf',20000,2)]:data[name]=signals.tone(t,f,a)
data['alternating']=np.where(np.arange(n)%2,2.,-2.);data['burst']=signals.normal_noise(2,n,seed=203039)*np.exp(-np.remainder(t,.011)/.001)
rows=[]
for name,x in data.items():
 x=np.array(x,np.float32);x[:512]=0;x[-1024:]=0
 for f in (2,4,8):
  for budget in (1e-5,1e-4):
   y=np.empty(n);z=np.empty(n);b=np.empty(n);c=np.zeros(3,np.uint64);dll.render(x,y,z,b,n,f,.7,budget,4.,c)
   m=study.score(np.column_stack([y,y]).astype(np.float32),np.column_stack([z,z]).astype(np.float32),48000)
   rows.append({'input':name,'factor':f,'output_gain':4,'budget':budget,'input_sha256':__import__('hashlib').sha256(x.tobytes()).hexdigest(),'evaluated':int(c[0]),'skipped':int(c[1]),'unchecked_midpoint_errors_over_1e3':int(c[2]),'max_actual_error':float(np.max(abs(z-y))),'maximum_bound':float(np.max(b)),'observed_bound_violations':int(np.count_nonzero(abs(z-y)>b)),'metrics':m})
np.savez(P/'records.npz',**{k:v for k,v in data.items()})
D=S/'docs/api/selective_linear.md';D.parent.mkdir(parents=True,exist_ok=True);D.write_text('''# Selective linear contribution experiment
`selectiveLinearContribution(a,b,c,fa,fc,curvature,allowance,budget) noexcept` accepts finite dimensionless coordinates and endpoint function values, nonnegative second derivative supremum and additive output allowance. It returns an estimate, output-unit bound and eligibility. Repeated endpoints or b outside [a,c] reject. Formula |f(b)-L(b)| <= M/2 |(b-a)(b-c)|. No state, allocation, ownership transfer or latency. Caller must supply a valid curvature and endpoint arithmetic error allowance. The real bound does not certify a floating point implementation. For constant-knee odd softClip the real second derivative supremum is 4/(3sqrt(3)*(1-knee)); crossing knee remains C2. Endpoint Float/libm and FIR rounding allowances here are conservative experimental diagnostics, not formal certificates. Decimator propagation uses the full absolute-coefficient FIR, including startup/tails, followed by explicit output gain. Example: selectiveLinearContribution(0,.5,1,0,1,1,0,.2).eligible. Private proposal only.''')
T=S/'tests/cpp/selective.cpp';T.parent.mkdir(parents=True,exist_ok=True);T.write_text('''#include <dsp_lab/runtime_selective_linear.hpp>
#include <cassert>
int main(){using dsp_lab::runtime::selectiveLinearContribution;auto q=selectiveLinearContribution(0,.5,1,0,1,1,0,.2);assert(q.eligible&&q.bound==.125&&q.estimate==.5);assert(!selectiveLinearContribution(0,2,1,0,1,1,0,10).eligible);assert(!selectiveLinearContribution(1,1,1,0,1,1,0,10).eligible);assert(!selectiveLinearContribution(0,.5,1,0,1,1,0,.01).eligible);}''')
commands=[cmd]
for flags,name in [([], 'contracts'),(['-fsanitize=address,undefined','-fno-omit-frame-pointer'],'contracts-san')]:
 c=cmd[:cmd.index('-shared')]+flags+[str(T),'-o',str(P/name)];commands.append(c);subprocess.run(c,check=True,capture_output=True);subprocess.run([str(P/name)],check=True,capture_output=True)
(A/'dsp-lab.patch').write_text(''.join(''.join(difflib.unified_diff([],p.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(p.relative_to(S)))) for p in [I/'runtime_selective_linear.hpp',D,T]))
result={'worker_id':'039','question':'Piecewise tanh quadrature/selective high-rate evaluation with bounded weighted contribution error','kind':'experiment','status':'isolated_prototype_tested','method':'Native AppleARM64 isolated nonlinear FIR path, unchanged32 delay/constantknee. Evaluate even high samples; interpolate odd softClip in argument domain only inside endpoint interval and curvature budget. Full absolute-coefficient down-FIR propagates bounds inclhistory/startup/tails, gain4. All original8192sample records retained, no fitting. No change to intended target.','commands':commands+['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'hashes':{'source':sha256(A/'probe.cpp'),'recipe':sha256(A/'run.py'),'header':sha256(I/'runtime_selective_linear.hpp'),'library':sha256(P/'probe.dylib'),'raw_local':sha256(P/'records.npz')},'scalar_results':{'records':len(rows),'screen_passes':sum(r['metrics']['screen_pass'] for r in rows),'skipped':sum(r['skipped'] for r in rows),'evaluated':sum(r['evaluated'] for r in rows),'observed_bound_violations':sum(r['observed_bound_violations'] for r in rows),'unsafe_unchecked_midpoint_errors':sum(r['unchecked_midpoint_errors_over_1e3'] for r in rows),'worst_peak_dbfs':max(r['metrics']['residual_peak_dbfs'] for r in rows)},'cases':rows,'candidate_path':str(P/'probe.dylib'),'conclusion':'Bounded native selective nonlinear evaluations tested; no fullwrapper integration or speed claim. See counts and worst error, retain negative unchecked midpoint controls.','limits':['Isolated constant-knee mono duplicated scores, not actual fullSDK/stereo/control graph or currentCMSISintegration.','Real interpolation remainder is analytic; chosen Float/libm/FIR allowances are experimental, not a universal finite-input certificate.','Endpoint evaluation and full eligibility/bound/history processing count toward CPU; skipped calls do not imply savings. No timings run.','No quality-over1x independent reference panel, hardware/listening or promotion claim.','Offline complete-array lookahead to next highsample; production causal scheduling/latency requires validation. No production change.']}
write_json(A/'result.json',result);print(json.dumps(result['scalar_results']))
