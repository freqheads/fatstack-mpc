from pathlib import Path
import ctypes,json,subprocess,sys,shutil
import numpy as np
import hashlib
def sha256_bytes(x): return hashlib.sha256(x.tobytes()).hexdigest()
from dsp_lab import signals
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json
A=Path(__file__).resolve().parent;R=A.parents[3];P=Path('/private/tmp/fatstack-r2-045');I=P/'dsp-lab/src/dsp_lab/include/dsp_lab';I.mkdir(parents=True,exist_ok=True)
for n,src in [('runtime_fir_f32.hpp','/private/tmp/fatstack-r2-001/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_fir_f32.hpp'),('runtime_retained_phase.hpp','/private/tmp/fatstack-r2-040/dsp-lab/src/dsp_lab/include/dsp_lab/runtime_retained_phase.hpp')]:shutil.copy(src,I/n)
source=r'''#include <dsp_lab/runtime_fir_f32.hpp>
#include <dsp_lab/runtime_fir.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <dsp_lab/runtime_retained_phase.hpp>
#include <vector>
#include <cmath>
#include <algorithm>
struct Result{std::vector<float> y,linear;std::vector<double> residual,rounding;};
Result path(const float*x,int n,int f,float knee){
 std::vector<float> taps(32*f+1),it;double sum=0,pi=acos(-1.);
 for(int j=0;j<int(taps.size());++j){double t=j-16*f,fc=.46/f;double h=(t==0?2*fc:sin(2*pi*fc*t)/(pi*t))*(.42-.5*cos(2*pi*j/(taps.size()-1))+.08*cos(4*pi*j/(taps.size()-1)));taps[j]=float(h);sum+=h;}
 for(auto&h:taps)h=float(h/sum);it=taps;for(auto&h:it)h*=f;
 dsp_lab::runtime::PolyphaseFirF32<dsp_lab::runtime::FirF32> up;up.configure(it,f,n);
 dsp_lab::runtime::FirF32 down,linear;down.configure(taps,n*f,f);linear.configure(taps,n*f,f);
 std::vector<double>absT;double l1=0;for(float h:taps){absT.push_back(abs(double(h)));l1+=abs(double(h));}
 dsp_lab::runtime::FirF64 bound;bound.configure(absT,n*f,f);
 std::vector<float>hi(n*f),clipped(n*f);std::vector<double>envelope(n*f);up.process(x,hi.data(),n);
 std::vector<double> prefix(n);double maxhi=0,maxclip=0;for(int j=0;j<n*f;++j){clipped[j]=dsp_lab::runtime::softClip(hi[j],knee);auto q=dsp_lab::runtime::retainedTanhPhase(hi[j],knee,1,1,1,1,2e-7);envelope[j]=q.residualBound;maxhi=std::max(maxhi,abs(double(hi[j])));maxclip=std::max(maxclip,abs(double(clipped[j])));if(j%f==0)prefix[j/f]=maxhi+maxclip;}
 Result r;r.y.resize(n);r.linear.resize(n);r.residual.resize(n);down.process(clipped.data(),r.y.data(),clipped.size());linear.process(hi.data(),r.linear.data(),hi.size());bound.process(envelope.data(),r.residual.data(),envelope.size());
 double u=0x1p-24,gamma=(2*taps.size()*u)/(1-2*taps.size()*u);r.rounding.resize(n);for(int i=0;i<n;++i)r.rounding[i]=gamma*l1*prefix[i];return r;}
extern "C" void render(const float*x,double*o4,double*o2,double*selected,double*bound,double*negative,int n,float knee,double gain,double budget,unsigned long long*c){auto a=path(x,n,2,knee),b=path(x,n,4,knee);for(int i=0;i<n;++i){double e=gain*(abs(double(a.linear[i])-b.linear[i])+a.residual[i]+b.residual[i]+a.rounding[i]+b.rounding[i]);o4[i]=gain*b.y[i];o2[i]=gain*a.y[i];bound[i]=e;bool eligible=e<=budget;selected[i]=eligible?o2[i]:o4[i];if(eligible)++c[0];if(abs(o2[i]-o4[i])>e)++c[1];bool wrong=abs(x[i])<knee;negative[i]=wrong?o2[i]:o4[i];if(wrong&&abs(o2[i]-o4[i])>budget)++c[2];if(wrong&&!eligible)++c[3];}}
'''
(A/'probe.cpp').write_text(source)
base=['clang++','-std=c++17','-O2','-ffp-contract=off','-fno-fast-math','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1','-I'+str(I.parent),'-I'+str(get_include())]
cmd=base+['-shared','-dynamiclib',str(A/'probe.cpp'),'-o',str(P/'probe.dylib')];subprocess.run(cmd,check=True,capture_output=True)
lib=ctypes.CDLL(str(P/'probe.dylib'));fp=np.ctypeslib.ndpointer(np.float32,flags='C_CONTIGUOUS');dp=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS');up=np.ctypeslib.ndpointer(np.uint64,flags='C_CONTIGUOUS');lib.render.argtypes=[fp]+[dp]*5+[ctypes.c_int,ctypes.c_float,ctypes.c_double,ctypes.c_double,up]
sys.path.insert(0,str(R/'experiments/adaptive-oversampling'));import run_study as study
n=9216;t=signals.time_axis(48000,n);idx=np.arange(n)
data={
'heldout_quiet_chirp': .12*np.sin(2*np.pi*(501*t+1900*t*t)),
'heldout_biased_hf': .59+signals.tone(t,18117.13,.61),
'heldout_crest_two_tone': signals.tone(t,6901.37,1.31)+signals.tone(t,15711.17,.87),
'heldout_alternating': np.where(idx%2,1.,-1.)*(.69+.7*(idx%181)/181),
'heldout_hot_impulse_tail': np.where(idx<2803,signals.tone(t,21513.17,3.3), signals.tone(t,213.17,.005)),
'heldout_near_knee_dc_steps': np.where((idx//83)%2,.7001,.6999),
'heldout_positive_negative_pulses': np.zeros(n),
'heldout_seeded_bursts': np.random.default_rng(450021).uniform(-2.2,2.2,n)*((idx//317)%3==0)}
data['heldout_positive_negative_pulses'][[901,902,2307,4103]]=[8,-8,3,-3]
rows=[];raw={}
for name,v in data.items():
 x=np.array(v,np.float32);x[:512]=0;x[-1024:]=0;raw[name+'_input']=x
 y4,y2,sel,b,neg=[np.empty(n) for _ in range(5)];c=np.zeros(4,np.uint64);lib.render(x,y4,y2,sel,b,neg,n,.7,4.,.001,c)
 def score(y):return study.score(np.column_stack([y4,y4]).astype(np.float32),np.column_stack([y,y]).astype(np.float32),48000)
 rows.append({'name':name,'input_sha256':sha256_bytes(x),'frames':n,'factor2_eligible':int(c[0]),'triangle_bound_violations':int(c[1]),'current_only_false_safe_budget':int(c[2]),'current_only_rejected_by_history':int(c[3]),'selected_metrics':score(sel),'always2_metrics':score(y2),'current_only_metrics':score(neg),'maximum_bound':float(max(b)),'max_actual_2vs4':float(max(abs(y2-y4))),'max_selected_error':float(max(abs(sel-y4)))});raw.update({name+'_4':y4,name+'_2':y2,name+'_selected':sel,name+'_bound':b})
np.savez(P/'records.npz',**raw)
summary={'records':len(rows),'selected_screen_passes':sum(r['selected_metrics']['screen_pass'] for r in rows),'always2_screen_passes':sum(r['always2_metrics']['screen_pass'] for r in rows),'current_only_screen_passes':sum(r['current_only_metrics']['screen_pass'] for r in rows),'eligible_frames':sum(r['factor2_eligible'] for r in rows),'total_frames':n*len(rows),'bound_violations':sum(r['triangle_bound_violations'] for r in rows),'negative_false_safe_budget':sum(r['current_only_false_safe_budget'] for r in rows),'history_rejections':sum(r['current_only_rejected_by_history'] for r in rows)}
write_json(A/'result.json',{'worker_id':'045','question':'History-aware2x versus4x nonlinear residual certificate on prospectively frozen independent inputs','kind':'experiment','status':'isolated_bound_audit_tested','method':'Native AppleARM64 actual001 Float32 paths/current32delay filter and production Float/FMA softClip; complete9216frame original startup/attacks/tails. Triangle bound uses both causal residual histories and linear-filter mismatch; existing040 analytic envelope plus2e-7 empirical primitive allowance and IEEE orderedMAC discrepancy. Output gain4, diagnostic peak budget.001; this budget is an experiment choice, not a hearing threshold. Both2x/4x render in audit, NOT cheap integrated controller.','commands':[cmd,'/private/tmp/fatstack-1.3-release-venv/bin/python '+str(A/'run.py')],'scalar_results':summary,'cases':rows,'hashes':{'source':sha256(A/'probe.cpp'),'recipe':sha256(A/'run.py'),'plan':sha256(A/'PLAN.md'),'library':sha256(P/'probe.dylib'),'records':sha256(P/'records.npz'),'shared_fir':sha256(I/'runtime_fir_f32.hpp'),'shared_envelope':sha256(I/'runtime_retained_phase.hpp')},'candidate_path':str(P/'probe.dylib'),'conclusion':'Bounded causal residual audit, not a useful lower-cost controller proof; see actual screens and heldout current-input negative controls.','limits':['No fullSDK/currentCMSIS integration, state handover, detector totalCPU, hardware or listening proof.','Both2x/4x interpolation and envelope convolutions execute; no savedwork/near1x inference.','Real envelope analytic;2e-7 libm/Float allowance empirical, IEEE finite/normal rounding assumed, no universal Float certificate.','Diagnostic.001peak budget is not userapproved hearing threshold and doesnot imply all RMS/SNR/10ms screens.','No independent reference quality-over1x test; only same-topology4x preservation. Generic040/001 APIs reused unchanged; no new generic component or patch.']})
print(json.dumps(summary))
