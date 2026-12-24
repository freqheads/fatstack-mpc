from pathlib import Path
import ctypes,json,subprocess,sys,difflib,shutil,hashlib
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-040');S=P/'dsp-lab';I=S/'src/dsp_lab/include/dsp_lab';I.mkdir(parents=True,exist_ok=True)
header=r'''#pragma once
#include <cmath>
#include <algorithm>
namespace dsp_lab::runtime {
struct RetainedPhaseDecision { double residualBound=0; bool skip=false; };
// Real odd soft-knee tanh law: identity for |x|<=k; k+(1-k)tanh((|x|-k)/(1-k)) otherwise.
inline RetainedPhaseDecision retainedTanhPhase(double x,double knee,double phaseL1,unsigned factor,double gain,double budget,double allowance) noexcept {
 RetainedPhaseDecision q;
 if(!(std::isfinite(x)&&std::isfinite(knee)&&knee>=0&&knee<1&&std::isfinite(phaseL1)&&phaseL1>=0&&factor>0&&std::isfinite(gain)&&gain>0&&std::isfinite(budget)&&budget>=0&&std::isfinite(allowance)&&allowance>=0))return q;
 double delta=std::max(0.,std::abs(x)-knee),span=1-knee;
 q.residualBound=std::min(delta,delta*delta*delta/(3*span*span))+allowance;
 q.skip=q.residualBound*phaseL1*factor*gain<=budget;
 return q;
}
}
'''
(I/'runtime_retained_phase.hpp').write_text(header)
shutil.copy('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp',I)
source=r'''#include <dsp_lab/runtime_retained_phase.hpp>
#include <dsp_lab/runtime_fir_f32.hpp>
#include <dsp_lab/runtime_fir.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <vector>
#include <cmath>
extern "C" void render(const float* input,double* baseline,double* candidate,double* bound,double* blind,int frames,int factor,float knee,double budget,double gain,unsigned long long* counts){
 std::vector<float> taps(32*factor+1),it;double sum=0,pi=acos(-1.);
 for(int j=0;j<int(taps.size());++j){double t=j-16*factor,fc=.46/factor;double h=(t==0?2*fc:sin(2*pi*fc*t)/(pi*t))*(.42-.5*cos(2*pi*j/(taps.size()-1))+.08*cos(4*pi*j/(taps.size()-1)));taps[j]=float(h);sum+=h;}
 for(auto&h:taps)h=float(h/sum);it=taps;for(auto&h:it)h*=factor;
 std::vector<double> norms(factor),absT;double l1=0;
 for(size_t j=0;j<taps.size();++j){double a=abs(double(taps[j]));norms[j%factor]+=a;absT.push_back(a);l1+=a;}
 dsp_lab::runtime::PolyphaseFirF32<dsp_lab::runtime::FirF32> up;up.configure(it,factor,frames);
 dsp_lab::runtime::FirF32 da,db,dc;da.configure(taps,frames*factor,factor);db.configure(taps,frames*factor,factor);dc.configure(taps,frames*factor,factor);
 dsp_lab::runtime::FirF64 de;de.configure(absT,frames*factor,factor);
 std::vector<float> high(frames*factor),a(high.size()),b(high.size()),c(high.size()),oa(frames),ob(frames),oc(frames);std::vector<double> e(high.size()),oe(frames);
 up.process(input,high.data(),frames);
 double maxe=0;
 for(size_t j=0;j<high.size();++j){a[j]=dsp_lab::runtime::softClip(high[j],knee);auto q=dsp_lab::runtime::retainedTanhPhase(high[j],knee,norms[(factor-j%factor)%factor],factor,gain,budget,2e-7);
 if(q.skip){b[j]=high[j];e[j]=q.residualBound;++counts[1];}else{b[j]=a[j];++counts[0];}
 c[j]=(j%factor==0?a[j]:high[j]);
 if(std::abs(double(a[j])-b[j])>e[j])++counts[2];maxe=std::max(maxe,e[j]);}
 da.process(a.data(),oa.data(),a.size());db.process(b.data(),ob.data(),b.size());dc.process(c.data(),oc.data(),c.size());de.process(e.data(),oe.data(),e.size());
 // Bound orderedFloat MAC discrepancy to real convolution using gamma(2*taps), assuming finite clip outputs within1 and IEEE rounding, plus sample allowance.
 double u=0x1p-24,gamma=(2*taps.size()*u)/(1-2*taps.size()*u);
 for(int n=0;n<frames;++n){baseline[n]=gain*oa[n];candidate[n]=gain*ob[n];blind[n]=gain*oc[n];bound[n]=gain*(oe[n]+gamma*l1*(2+maxe));}
}
'''
(A/'probe.cpp').write_text(source)
base=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(I.parent),'-I'+str(get_include())]
cmd=base+['-shared','-dynamiclib',str(A/'probe.cpp'),'-o',str(P/'probe.dylib')];subprocess.run(cmd,check=True,capture_output=True)
dll=ctypes.CDLL(str(P/'probe.dylib'));fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');uptr=np.ctypeslib.ndpointer(np.uint64,flags='C_CONTIGUOUS');dll.render.argtypes=[fp,dp,dp,dp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_float,ctypes.c_double,ctypes.c_double,uptr]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
n=8192;t=signals.time_axis(48000,n);data={name:signals.tone(t,f,a) for name,f,a in [('quiet',997,.2),('near_knee',997,.72),('hot_lf',997,2),('hot_hf',20000,2)]};data['alternating']=np.where(np.arange(n)%2,2.,-2.);data['burst']=signals.normal_noise(2,n,seed=203040)*np.exp(-np.remainder(t,.011)/.001)
rows=[];raw={}
for name,x in data.items():
 x=np.array(x,np.float32);x[:512]=0;x[-1024:]=0;raw[name]=x
 for f in [2,4,8]:
  for budget in [1e-5,1e-4]:
   y=np.empty(n);z=np.empty(n);b=np.empty(n);v=np.empty(n);c=np.zeros(3,np.uint64);dll.render(x,y,z,b,v,n,f,.7,budget,4.,c)
   m=study.score(np.column_stack([y,y]).astype(np.float32),np.column_stack([z,z]).astype(np.float32),48000);neg=study.score(np.column_stack([y,y]).astype(np.float32),np.column_stack([v,v]).astype(np.float32),48000)
   rows.append({'input':name,'factor':f,'budget':budget,'gain':4,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'evaluated':int(c[0]),'skipped':int(c[1]),'primitive_bound_violations':int(c[2]),'output_bound_violations':int(np.count_nonzero(abs(z-y)>b)),'max_actual_error':float(max(abs(z-y))),'maximum_bound':float(max(b)),'metrics':m,'blind_phase_control':neg})
np.savez(P/'inputs.npz',**raw)
T=S/'tests/cpp/retained_phase.cpp';T.parent.mkdir(parents=True,exist_ok=True);T.write_text(r'''#include <dsp_lab/runtime_retained_phase.hpp>
#include <cassert>
#include <limits>
int main(){using dsp_lab::runtime::retainedTanhPhase;assert(retainedTanhPhase(.1,.7,.3,8,4,1e-5,2e-7).skip);assert(!retainedTanhPhase(2,.7,.3,8,4,1e-5,2e-7).skip);assert(!retainedTanhPhase(1,1,.3,8,4,1e-5,0).skip);assert(!retainedTanhPhase(std::numeric_limits<double>::infinity(),.7,.3,8,4,1e-5,0).skip);for(int j=0;j<=100000;++j){double x=j*.0001;auto q=retainedTanhPhase(x,.7,.3,8,4,1e-5,0);double y=x<=.7?x:.7+.3*tanh((x-.7)/.3);assert(abs(x-y)<=q.residualBound+2e-15);}}''')
commands=[cmd]
for flags,name in [([], 'contracts'),(['-fsanitize=address,undefined','-fno-omit-frame-pointer'],'contracts-san')]:
 c=base+flags+[str(T),'-o',str(P/name)];commands.append(c);subprocess.run(c,check=True,capture_output=True);subprocess.run([str(P/name)],check=True,capture_output=True)
D=S/'docs/api/retained_phase.md';D.parent.mkdir(parents=True,exist_ok=True);D.write_text('''# Retained tanh phase contribution gate
`retainedTanhPhase(x,knee,phaseL1,factor,gain,budget,allowance) noexcept` accepts dimensionless finite real input, knee in[0,1), nonnegative absolute decimator tap norm of the matching polyphase residue class, positive factor and final gain, nonnegative output budget and primitive error allowance. Returns an upper residual bound and skip eligibility. Invalid metadata reject. No allocation, state, ownership transfer, or latency. Caller must use the matching phase alignment and a valid arithmetic allowance. For real shifted/scaled tanh, delta-tanh residual <=min(delta,delta^3/(3*(1-k)^2)); proof follows tanh derivative and tanh(z)<=z. Each phase receives budget/factor, giving sum error<=budget after gain. Dynamic knee is locally allowed but actual interpolation/cadence remains consumer policy. Generic gate does not certify libm or Float arithmetic. Example: retainedTanhPhase(.1,.7,.3,8,4,1e-5,2e-7).skip. This bounded experiment uses full absolute FIR error propagation and conservative IEEE ordered-MAC gamma; selected allowance remains empirical. No CPU or full-wrapper claim.''')
(A/'dsp-lab.patch').write_text(''.join(''.join(difflib.unified_diff([],p.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(p.relative_to(S)))) for p in [I/'runtime_retained_phase.hpp',D,T]))
summary={'records':len(rows),'screen_passes':sum(r['metrics']['screen_pass'] for r in rows),'blind_phase_control_passes':sum(r['blind_phase_control']['screen_pass'] for r in rows),'evaluated':sum(r['evaluated'] for r in rows),'skipped':sum(r['skipped'] for r in rows),'primitive_bound_violations':sum(r['primitive_bound_violations'] for r in rows),'output_bound_violations':sum(r['output_bound_violations'] for r in rows),'worst_peak_dbfs':max(r['metrics']['residual_peak_dbfs'] for r in rows)}
result={'worker_id':'040','question':'Adaptive retained high-rate nonlinear phase contributions with output-error budget','kind':'experiment','status':'isolated_prototype_tested','method':'Native AppleARM64 isolated original32delay Float32 up/down FIR with actual production softClip. Phase-specific absolute tap norms allocate epsilon/F output budgets. Skip nonlinear residual only if real tanh residual envelope plus primitive allowance fits; use high-rate linear input in its place. Full original8192frame startup/attacks/tails, no fitting. Distinct039: no lookahead or neighboring nonlinear endpoint evaluations. Full abs FIR propagation retains previous skipped errors. OrderedFloat MAC gamma allowance included.','commands':commands+['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'scalar_results':summary,'cases':rows,'hashes':{'source':sha256(A/'probe.cpp'),'recipe':sha256(A/'run.py'),'header':sha256(I/'runtime_retained_phase.hpp'),'library':sha256(P/'probe.dylib'),'inputs':sha256(P/'inputs.npz'),'plan':sha256(A/'PLAN.md')},'candidate_path':str(P/'probe.dylib'),'conclusion':'Real phase-contribution bound is analytic; see retained engineering screens and blind phase-drop negative controls. No production or CPU claim.','limits':['Isolated native constantknee mono duplicated for metric ABI, not fullSDK/currentCMSIS integration or independent quality-over1x reference.','Analytic real bound does not prove arbitrary Float/libm behavior;2e-7 primitive allowance is an experimental assumption checked only on cohort. IEEE ordered-MAC gamma assumes finite outputs and normal rounding; no universal finite-input/denormal theorem.','Eligibility/history/error propagation costs are not timed; skip counts are not CPU savings.','No wrapper automation/versionedgraph/hardware/listening proof; production unchanged.']}
write_json(A/'result.json',result);print(json.dumps(summary))
