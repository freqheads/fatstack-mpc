from pathlib import Path
import ctypes,json,sys,subprocess,shutil,difflib,hashlib
import numpy as np
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-042');S=P/'dsp-lab';I=S/'src/dsp_lab/include/dsp_lab';I.mkdir(parents=True,exist_ok=True)
H=I/'runtime_near_mono.hpp';H.write_text(r'''#pragma once
#include <cmath>
namespace dsp_lab::runtime {
struct NearMonoDecision { double bound=0; bool share=false; };
inline NearMonoDecision nearMonoResidual(double left,double right,double knee,double downL1,double postGain,double budget,double allowance) noexcept {
 NearMonoDecision q;
 if(!(std::isfinite(left)&&std::isfinite(right)&&std::isfinite(knee)&&knee>=0&&knee<=1&&std::isfinite(downL1)&&downL1>=0&&std::isfinite(postGain)&&postGain>0&&std::isfinite(budget)&&budget>=0&&std::isfinite(allowance)&&allowance>=0)) return q;
 q.bound=std::abs(left-right)+allowance;
 q.share=q.bound*downL1*postGain<=budget; return q;
}
}
''')
shutil.copy('/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp',I)
C=A/'probe.cpp';C.write_text(r'''#include <dsp_lab/runtime_near_mono.hpp>
#include <dsp_lab/runtime_fir_f32.hpp>
#include <dsp_lab/runtime_fir.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <vector>
#include <cmath>
extern "C" void render(const float* left,const float* right,double* baseline,double* candidate,double* blind,double* bound,int frames,int factor,double gain,double budget,unsigned long long* counts){
 std::vector<float> taps(32*factor+1),it;double sum=0,pi=acos(-1.);
 for(int j=0;j<int(taps.size());++j){double t=j-16*factor,fc=.46/factor,h=(t==0?2*fc:sin(2*pi*fc*t)/(pi*t))*(.42-.5*cos(2*pi*j/(taps.size()-1))+.08*cos(4*pi*j/(taps.size()-1)));taps[j]=float(h);sum+=h;}
 for(auto&h:taps)h=float(h/sum);it=taps;for(auto&h:it)h*=factor;
 double l1=0;std::vector<double> at;for(float h:taps){l1+=std::abs(double(h));at.push_back(std::abs(double(h)));}
 dsp_lab::runtime::PolyphaseFirF32<dsp_lab::runtime::FirF32> ul,ur;ul.configure(it,factor,frames);ur.configure(it,factor,frames);
 dsp_lab::runtime::FirF32 dl,dr,dc,dn;for(auto*f:{&dl,&dr,&dc,&dn})f->configure(taps,frames*factor,factor);
 dsp_lab::runtime::FirF64 de;de.configure(at,frames*factor,factor);
 int hi=frames*factor;std::vector<float> l(hi),r(hi),cl(hi),cr(hi),cc(hi),cn(hi),ol(frames),orr(frames),oc(frames),on(frames);std::vector<double> e(hi),oe(frames);
 ul.process(left,l.data(),frames);ur.process(right,r.data(),frames);
 for(int j=0;j<hi;++j){cl[j]=dsp_lab::runtime::softClip(l[j],.7f);cr[j]=dsp_lab::runtime::softClip(r[j],.7f);
  auto q=dsp_lab::runtime::nearMonoResidual(l[j],r[j],.7,l1,gain,budget,6e-7);
  cn[j]=float(r[j]+float(cl[j]-l[j]));
  if(q.share){cc[j]=cn[j];e[j]=q.bound;++counts[0];}else{cc[j]=cr[j];++counts[1];}
  if(std::abs(double(cc[j])-cr[j])>e[j])++counts[2];
 }
 dl.process(cl.data(),ol.data(),hi);dr.process(cr.data(),orr.data(),hi);dc.process(cc.data(),oc.data(),hi);dn.process(cn.data(),on.data(),hi);de.process(e.data(),oe.data(),hi);
 double u=0x1p-24,gamma=2*taps.size()*u/(1-2*taps.size()*u);
 for(int j=0;j<frames;++j){baseline[2*j]=candidate[2*j]=blind[2*j]=gain*ol[j];baseline[2*j+1]=gain*orr[j];candidate[2*j+1]=gain*oc[j];blind[2*j+1]=gain*on[j];bound[j]=gain*(oe[j]+gamma*l1*4);}
}
''')
base=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(I.parent),'-I'+str(get_include())]
cmd=base+['-shared','-dynamiclib',str(C),'-o',str(P/'probe.dylib')];subprocess.run(cmd,check=True,capture_output=True)
lib=ctypes.CDLL(str(P/'probe.dylib'));fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');ip=np.ctypeslib.ndpointer(np.uint64,flags='C_CONTIGUOUS');lib.render.argtypes=[fp,fp,dp,dp,dp,dp,ctypes.c_int,ctypes.c_int,ctypes.c_double,ctypes.c_double,ip]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
n=8192;t=signals.time_axis(48000,n);hot=signals.tone(t,997,1.5);tiny=signals.tone(t,20003,1e-6);sparse=np.zeros(n);sparse[2047:2053]=[.01,-.02,.03,-.01,.04,-.04]
cases={'near_1e-6':(hot,hot+tiny),'near_1e-3':(hot,hot+tiny*1000),'decorrelation':(hot,hot+sparse),'cancellation':(hot,-hot+tiny),'near_zero':(tiny,-tiny),'wake_history':(hot*np.where(np.arange(n)<3000,1,0),hot*np.where(np.arange(n)<3001,1,0))}
rows=[];raw={}
for name,(l,r) in cases.items():
 l=np.array(l,np.float32);r=np.array(r,np.float32);l[:512]=r[:512]=0;l[-1024:]=r[-1024:]=0;raw[name]=np.column_stack([l,r])
 for f in [2,4,8]:
  for gain in [1.,4.]:
   for budget in [1e-5,1e-4]:
    y=np.empty((n,2));z=np.empty_like(y);v=np.empty_like(y);b=np.empty(n);c=np.zeros(3,np.uint64);lib.render(l,r,y,z,v,b,n,f,gain,budget,c)
    m=study.score(y.astype(np.float32),z.astype(np.float32),48000);neg=study.score(y.astype(np.float32),v.astype(np.float32),48000)
    rows.append({'input':name,'factor':f,'post_gain':gain,'budget':budget,'shared':int(c[0]),'direct':int(c[1]),'primitive_bound_violations':int(c[2]),'output_bound_violations':int(np.count_nonzero(np.abs(z[:,1]-y[:,1])>b)),'max_bound':float(max(b)),'max_actual':float(max(abs(z[:,1]-y[:,1]))),'metrics':m,'unchecked_control':neg,'input_sha256':hashlib.sha256(raw[name].tobytes()).hexdigest()})
np.savez(P/'inputs.npz',**raw)
T=S/'tests/cpp/near_mono.cpp';T.parent.mkdir(parents=True,exist_ok=True);T.write_text(r'''#include <dsp_lab/runtime_near_mono.hpp>
#include <cassert>
#include <limits>
int main(){using dsp_lab::runtime::nearMonoResidual;assert(nearMonoResidual(1,1.000001,.7,2,4,1e-4,6e-7).share);assert(!nearMonoResidual(1,1.01,.7,2,4,1e-4,6e-7).share);assert(!nearMonoResidual(1,1,.7,2,4,1e-6,6e-7).share);assert(!nearMonoResidual(1,std::numeric_limits<double>::infinity(),.7,2,4,1e-4,0).share);for(int i=-10000;i<10000;++i){double a=i*.001,b=a+.000013,k=.7,s=.3;auto clip=[&](double x){return std::abs(x)<k?x:std::copysign(k+s*std::tanh((std::abs(x)-k)/s),x);};assert(std::abs((clip(a)-a)-(clip(b)-b))<=std::abs(a-b)+2e-15);}}''')
commands=[cmd]
for flags,name in [([], 'contracts'),(['-fsanitize=address,undefined','-fno-omit-frame-pointer'],'contracts-san')]:
 c=base+flags+[str(T),'-o',str(P/name)];commands.append(c);subprocess.run(c,check=True,capture_output=True);subprocess.run([str(P/name)],check=True,capture_output=True)
D=S/'docs/api/near_mono.md';D.parent.mkdir(parents=True,exist_ok=True);D.write_text('''# Near-mono residual budget
`nearMonoResidual(left,right,knee,downL1,postGain,budget,allowance) noexcept` accepts finite dimensionless high-rate channel samples, common knee in[0,1], nonnegative finite absolute FIR coefficient norm, positive final gain, and nonnegative absolute output-error budget/primitive allowance. Returns absolute residual-difference bound and eligibility; invalid inputs reject. For real shifted/scaled tanh residual r(x)=clip(x)-x, r prime lies in[-1,0], including hard-clamp knee1, so abs(r(a)-r(b))<=abs(a-b). Independent decimator histories must continue to advance with the approximated right sample; no channel-state sharing is implied. If every accepted high-rate bound is <=budget/(postGain*downL1), absolute real filtered output error fits budget including history. No allocation, state, ownership transfer, latency, or hidden parameter conversion. Example: nearMonoResidual(1,1.000001,.7,2,4,1e-4,6e-7).share. Float/libm allowance must be established by caller; the experiment uses6e-7 empirically and additionally propagates errors through absolute FIR with ordered-MAC gamma. It is not a universal numerical certificate.''')
(A/'dsp-lab.patch').write_text(''.join(''.join(difflib.unified_diff([],p.read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+str(p.relative_to(S)))) for p in [H,T,D]))
summary={'records':len(rows),'screen_passes':sum(x['metrics']['screen_pass'] for x in rows),'unchecked_passes':sum(x['unchecked_control']['screen_pass'] for x in rows),'primitive_bound_violations':sum(x['primitive_bound_violations'] for x in rows),'output_bound_violations':sum(x['output_bound_violations'] for x in rows),'shared':sum(x['shared'] for x in rows),'direct':sum(x['direct'] for x in rows),'worst_peak_dbfs':max(x['metrics']['residual_peak_dbfs'] for x in rows),'unchecked_worst_peak_dbfs':max(x['unchecked_control']['residual_peak_dbfs'] for x in rows)}
write_json(A/'result.json',{'worker_id':'042','question':'Near-mono nonlinear residual sharing with explicit post-gain error budget and stereo adversaries','kind':'experiment','status':'isolated_prototype_tested','method':'Actual native AppleARM64 Float softClip and private001Float32 up/down FIR; share nonlinear residual only, preserve right linear signal and independent right FIR history. Per-high-rate Lipschitz residual bound plus empirical arithmetic allowance; propagate complete error history through absolute sharedF64 FIR and orderedFloat MAC gamma. Complete8192frame stereo records include startup, attacks and tails; no fitting.','commands':commands+['/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'scalar_results':summary,'cases':rows,'candidate_path':str(P/'probe.dylib'),'hashes':{'recipe':sha256(A/'run.py'),'source':sha256(C),'header':sha256(H),'binary':sha256(P/'probe.dylib'),'inputs':sha256(P/'inputs.npz'),'plan':sha256(A/'PLAN.md')},'conclusion':'Budgeted near-mono residual sharing is bounded in the real curve law and tested on full stereo histories. Unchecked sharing retains cancellation/decorrelation failures. No CPU or production promotion claim.','limits':['Isolated001F32 clipper path, not currentCMSIS043/041 wholeSDK integration. No CPU, actualMPC, listening or independentquality-over1x result.','Empirical6e-7Float/libm allowance and orderedMAC assumptions are not a universal certificate; actual integrated SIMD reducedtanh derivative/error needs separate qualification.','Eligibility cost and retained independent right up/down histories count toward future total CPU; sharing counts are not speed evidence.','Constant shared knee only; variable controls, drywet, AutoGain and versioned state remain untested.']})
print(json.dumps(summary))
